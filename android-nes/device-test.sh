#!/usr/bin/env bash
# Installs/re-signs a copy of the ROM-free preview. Target data is removed first.
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd)"
apk="$(realpath "${1:?Usage: device-test.sh ROM_FREE_PREVIEW_APK}")"
sdk="${ANDROID_HOME:?Android SDK required}"
bt="$sdk/build-tools/35.0.0"
jar="$sdk/platforms/android-35/android.jar"
adb="$sdk/platform-tools/adb"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
# Refuse private cartridges; both ARM64 and local x86 host builds are allowed.
python3 - "$apk" <<'PY'
import sys, zipfile
with zipfile.ZipFile(sys.argv[1]) as archive:
    assert not any(n.startswith('assets/private-game/') or n.lower().endswith(('.nes','.ips')) for n in archive.namelist()), 'Only ROM-free preview allowed'
PY
mkdir -p "$work/classes" "$work/dex"
javac --release 8 -encoding UTF-8 -classpath "$jar" -d "$work/classes" "$root"/device-tests/org/rescuerangers/expansion/*.java
"$bt/d8" --min-api 23 --lib "$jar" --output "$work/dex" $(find "$work/classes" -name '*.class')
"$bt/aapt2" link -I "$jar" --manifest "$root/device-tests/AndroidManifest.xml" -o "$work/tests.apk"
(cd "$work/dex" && zip -q "$work/tests.apk" classes.dex)
keytool -genkeypair -keystore "$work/test.keystore" -storepass android -alias test -keypass android -keyalg RSA -keysize 2048 -validity 2 -dname 'CN=Local shell test' >/dev/null 2>&1
"$bt/zipalign" -f 4 "$work/tests.apk" "$work/aligned.apk"
"$bt/apksigner" sign --ks "$work/test.keystore" --ks-pass pass:android --out "$work/target.apk" "$apk"
"$bt/apksigner" sign --ks "$work/test.keystore" --ks-pass pass:android --out "$work/runner.apk" "$work/aligned.apk"
# Refuse to replace an existing personal install unless reset is explicit.
if "$adb" shell pm list packages | tr -d '\r' | grep -Fxq 'package:org.rescuerangers.expansion'; then
  if [[ "${2:-}" != --reset-preview-data ]]; then
    echo 'Existing install found. Use a disposable device, or explicitly pass --reset-preview-data (deletes app data).' >&2
    exit 2
  fi
  "$adb" uninstall org.rescuerangers.expansion
fi
"$adb" uninstall org.rescuerangers.expansion.tests >/dev/null 2>&1 || true
"$adb" install "$work/target.apk"
"$adb" install "$work/runner.apk"
"$adb" shell am instrument -w org.rescuerangers.expansion.tests/org.rescuerangers.expansion.ShellDeviceTest | tee "$work/result.txt"
grep -q 'PASS: Android MotionEvent' "$work/result.txt"
grep -q 'INSTRUMENTATION_CODE: -1' "$work/result.txt"
