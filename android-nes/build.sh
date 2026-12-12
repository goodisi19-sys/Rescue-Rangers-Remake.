#!/usr/bin/env bash
# Default build is ROM-free. Optional cartridge arguments are for private local builds.
set -euo pipefail
if [[ $# != 2 && $# != 4 ]]; then
  echo "Usage: $0 CORE OUT [LOCAL_ORIGINAL_ROM LOCAL_EXPANSION_ROM]" >&2
  exit 2
fi
root="$(cd "$(dirname "$0")/.." && pwd)"
bash "$root/android-nes/test.sh"
core="$(realpath "$1")"
out="$(realpath -m "$2")"
apk_name=rescue-nes-preview.apk
if [[ $# == 4 ]]; then
  signing_key="$(realpath "${RESCUE_SIGNING_KEYSTORE:?Set RESCUE_SIGNING_KEYSTORE to your persistent private keystore}")"
  test -f "$signing_key"
  : "${RESCUE_SIGNING_ALIAS:?Set RESCUE_SIGNING_ALIAS}"
  : "${RESCUE_SIGNING_STORE_PASSWORD:?Set RESCUE_SIGNING_STORE_PASSWORD}"
  export RESCUE_SIGNING_KEY_PASSWORD="${RESCUE_SIGNING_KEY_PASSWORD:-$RESCUE_SIGNING_STORE_PASSWORD}"
fi
sdk="${ANDROID_HOME:?Android SDK required}"
ndk="$sdk/ndk/27.2.12479018"
bt="$sdk/build-tools/35.0.0"
jar="$sdk/platforms/android-35/android.jar"
clang="$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/aarch64-linux-android23-clang++"
revision=42058b8d0dd3f1cad84dce3ada9cc42724b57e69
test "$(git -C "$core" rev-parse HEAD)" = "$revision"
test -f "$core/libretro/libs/arm64-v8a/libretro.so"
mkdir -p "$out"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
mkdir -p "$work/classes" "$work/dex" "$work/apk/lib/arm64-v8a" "$work/apk/assets/licenses"
if [[ $# == 4 ]]; then
  apk_name=rescue-nes-personal-local.apk
  PYTHONPATH="$root/tools" python3 - "$3" "$4" "$work/apk/assets/private-game" <<'PY'
from pathlib import Path
import sys

from expand_prg import EXPANDED_SIZE
from rom_patch import digest, validate_rom

original, expansion, target = map(Path, sys.argv[1:])
classic = original.read_bytes()
extra = expansion.read_bytes()
validate_rom(classic)
if len(extra) != EXPANDED_SIZE or extra[:8] != b"NES\x1a\x10\x10\x10\x08":
    raise SystemExit("Expected a private expanded Europe PAL cartridge")
target.mkdir()
(target / "original.nes").write_bytes(classic)
(target / "expansion.nes").write_bytes(extra)
(target / "expansion.sha256").write_text(digest(extra), encoding="ascii")
PY
fi
cp "$core/libretro/libs/arm64-v8a/libretro.so" "$work/apk/lib/arm64-v8a/"
"$clang" -std=c++11 -O2 -fPIC -shared -static-libstdc++ -Wl,--no-undefined -Wl,-z,max-page-size=16384 \
  -I"$core/libretro/libretro-common/include" "$root/android-nes/native/bridge.cpp" \
  -L"$work/apk/lib/arm64-v8a" -lretro -o "$work/apk/lib/arm64-v8a/libnesbridge.so"
javac --release 8 -encoding UTF-8 -classpath "$jar" -d "$work/classes" $(find "$root/android-nes/src" -name '*.java' -print)
mkdir -p "$work/device-test-classes"
javac --release 8 -encoding UTF-8 -classpath "$jar" -d "$work/device-test-classes" $(find "$root/android-nes/device-tests" -name '*.java' -print)
"$bt/d8" --min-api 23 --lib "$jar" --output "$work/dex" $(find "$work/classes" -name '*.class' -print)
cp "$work/dex/classes.dex" "$work/apk/"
cp "$core/COPYING" "$work/apk/assets/licenses/Nestopia-COPYING.txt"
cp "$root/android-nes/LICENSE-NOTICE.txt" "$work/apk/assets/licenses/frontend.txt"
"$bt/aapt2" compile --dir "$root/android-nes/res" -o "$work/resources.zip"
"$bt/aapt2" link "$work/resources.zip" -I "$jar" --manifest "$root/android-nes/AndroidManifest.xml" -o "$work/base.apk"
(cd "$work/apk" && zip -0 -q -r "$work/base.apk" classes.dex lib assets)
"$bt/zipalign" -P 16 -f 4 "$work/base.apk" "$work/aligned.apk"
if [[ $# == 4 ]]; then
  signing_args=(--ks "$signing_key" --ks-key-alias "$RESCUE_SIGNING_ALIAS"
    --ks-pass env:RESCUE_SIGNING_STORE_PASSWORD --key-pass env:RESCUE_SIGNING_KEY_PASSWORD)
else
  keytool -genkeypair -keystore "$work/debug.keystore" -storepass android -alias androiddebugkey -keypass android -keyalg RSA -keysize 2048 -validity 3650 -dname "CN=Android Debug,O=Android,C=US"
  signing_args=(--ks "$work/debug.keystore" --ks-pass pass:android --key-pass pass:android)
fi
"$bt/apksigner" sign "${signing_args[@]}" --out "$work/$apk_name" "$work/aligned.apk"
"$bt/apksigner" verify --verbose "$work/$apk_name"
if [[ $# == 4 ]]; then
  python3 "$root/android-nes/verify_apk.py" "$work/$apk_name" --private-assets "$work/apk/assets/private-game"
else
  python3 "$root/android-nes/verify_apk.py" "$work/$apk_name"
fi
for lib in "$work/apk/lib/arm64-v8a/"*.so;do readelf -h "$lib" | grep AArch64; done
git -C "$core" archive --format=tar.gz --prefix=nestopia/ HEAD > "$out/nestopia-source.tar.gz"
git -C "$root" archive --format=tar.gz --prefix=rescue-frontend/ HEAD android-nes .github/workflows/rom-tools.yml > "$out/frontend-source.tar.gz"
cp "$core/COPYING" "$out/COPYING"
cp "$work/$apk_name" "$out/$apk_name"
printf '%s\n' "$revision" > "$out/core-revision.txt"
(cd "$out" && sha256sum "$apk_name" nestopia-source.tar.gz frontend-source.tar.gz > SHA256SUMS)
