#!/usr/bin/env bash
# Build the offline prototype and matching source. No commercial ROM is bundled.
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
core="$(realpath "$1")"
out="$(realpath -m "$2")"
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
cp "$core/libretro/libs/arm64-v8a/libretro.so" "$work/apk/lib/arm64-v8a/"
"$clang" -std=c++11 -O2 -fPIC -shared -static-libstdc++ -Wl,--no-undefined -Wl,-z,max-page-size=16384 \
  -I"$core/libretro/libretro-common/include" "$root/android-nes/native/bridge.cpp" \
  -L"$work/apk/lib/arm64-v8a" -lretro -o "$work/apk/lib/arm64-v8a/libnesbridge.so"
javac --release 8 -encoding UTF-8 -classpath "$jar" -d "$work/classes" $(find "$root/android-nes/src" -name '*.java' -print)
"$bt/d8" --min-api 23 --lib "$jar" --output "$work/dex" $(find "$work/classes" -name '*.class' -print)
cp "$work/dex/classes.dex" "$work/apk/"
cp "$core/COPYING" "$work/apk/assets/licenses/Nestopia-COPYING.txt"
cp "$root/android-nes/LICENSE-NOTICE.txt" "$work/apk/assets/licenses/frontend.txt"
"$bt/aapt2" link -I "$jar" --manifest "$root/android-nes/AndroidManifest.xml" -o "$work/base.apk"
(cd "$work/apk" && zip -0 -q -r "$work/base.apk" classes.dex lib assets)
"$bt/zipalign" -P 16 -f 4 "$work/base.apk" "$work/aligned.apk"
keytool -genkeypair -keystore "$work/debug.keystore" -storepass android -alias androiddebugkey -keypass android -keyalg RSA -keysize 2048 -validity 3650 -dname "CN=Android Debug,O=Android,C=US"
"$bt/apksigner" sign --ks "$work/debug.keystore" --ks-pass pass:android --key-pass pass:android --out "$out/rescue-nes-preview.apk" "$work/aligned.apk"
"$bt/apksigner" verify --verbose "$out/rescue-nes-preview.apk"
unzip -Z1 "$out/rescue-nes-preview.apk" > "$work/files.txt"
for name in classes.dex lib/arm64-v8a/libretro.so lib/arm64-v8a/libnesbridge.so assets/licenses/Nestopia-COPYING.txt; do grep -Fxq "$name" "$work/files.txt"; done
if grep -Ei '\.(nes|ips)$' "$work/files.txt"; then echo "Unexpected game data";exit 1;fi
for lib in "$work/apk/lib/arm64-v8a/"*.so;do readelf -h "$lib" | grep AArch64; done
git -C "$core" archive --format=tar.gz --prefix=nestopia/ HEAD > "$out/nestopia-source.tar.gz"
git -C "$root" archive --format=tar.gz --prefix=rescue-frontend/ HEAD android-nes .github/workflows/rom-tools.yml > "$out/frontend-source.tar.gz"
cp "$core/COPYING" "$out/COPYING"
printf '%s\n' "$revision" > "$out/core-revision.txt"
(cd "$out" && sha256sum rescue-nes-preview.apk nestopia-source.tar.gz frontend-source.tar.gz > SHA256SUMS)
