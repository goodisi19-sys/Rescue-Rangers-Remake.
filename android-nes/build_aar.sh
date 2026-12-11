#!/usr/bin/env bash
# Build the embedded classic mode library for the Godot Gradle export.
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
core="$(realpath "$1")"
out="$(realpath -m "$2")"
sdk="${ANDROID_HOME:?Android SDK required}"
ndk="$sdk/ndk/27.2.12479018"
revision=42058b8d0dd3f1cad84dce3ada9cc42724b57e69
test "$(git -C "$core" rev-parse HEAD)" = "$revision"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
mkdir -p "$work/classes" "$work/aar/jni/arm64-v8a" "$work/aar/assets/licenses"
"$ndk/ndk-build" -C "$core/libretro" CORE_DIR="$core" APP_ABI=arm64-v8a APP_PLATFORM=android-23 APP_SUPPORT_FLEXIBLE_PAGE_SIZES=true -j2
cp "$core/libretro/libs/arm64-v8a/libretro.so" "$work/aar/jni/arm64-v8a/"
"$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/aarch64-linux-android23-clang++" -std=c++11 -O2 -fPIC -shared -static-libstdc++ -Wl,--no-undefined -Wl,-z,max-page-size=16384 \
  -I"$core/libretro/libretro-common/include" "$root/android-nes/native/bridge.cpp" \
  -L"$work/aar/jni/arm64-v8a" -lretro -o "$work/aar/jni/arm64-v8a/libnesbridge.so"
javac --release 8 -encoding UTF-8 -classpath "$sdk/platforms/android-35/android.jar" -d "$work/classes" $(find "$root/android-nes/src" -name '*.java' -print)
jar cf "$work/aar/classes.jar" -C "$work/classes" .
cp "$root/android-nes/AndroidManifest.xml" "$work/aar/"
touch "$work/aar/R.txt"
cp "$core/COPYING" "$work/aar/assets/licenses/Nestopia-COPYING.txt"
cp "$root/android-nes/LICENSE-NOTICE.txt" "$work/aar/assets/licenses/classic-frontend.txt"
# Optional local, private build input; never publish the ROM in the repository.
if [[ -n "${PRIVATE_PAL_ROM:-}" ]]; then
  printf '%s  %s\n' 317343b30d1795355f87cd630baf798c9d32f2635d1ceac4fb6b951b00df62da "$PRIVATE_PAL_ROM" | sha256sum -c -
  cp "$PRIVATE_PAL_ROM" "$work/aar/assets/original-europe.nes"
fi
mkdir -p "$(dirname "$out")"
(cd "$work/aar" && zip -q -r "$out" .)
unzip -tq "$out"
