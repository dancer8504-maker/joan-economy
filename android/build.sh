#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
SDK="${ANDROID_SDK_ROOT:-${ANDROID_HOME:?Android SDK required}}"
BT="$(find "$SDK/build-tools" -mindepth 1 -maxdepth 1 -type d | sort -V | tail -1)"
PLATFORM="$SDK/platforms/android-35/android.jar"
test -f "$PLATFORM"
for x in aapt2 d8 zipalign apksigner; do test -x "$BT/$x"; done
mkdir -p out/classes out/dex
"$BT/aapt2" compile --dir res -o out/res.zip
"$BT/aapt2" link -I "$PLATFORM" --manifest AndroidManifest.xml -o out/resources.apk out/res.zip
javac -encoding UTF-8 --release 8 -classpath "$PLATFORM" -d out/classes $(find src -name '*.java')
"$BT/d8" --min-api 26 --lib "$PLATFORM" --output out/dex $(find out/classes -name '*.class')
cp out/resources.apk out/unsigned.apk
(cd out/dex && zip -q ../unsigned.apk classes.dex)
"$BT/zipalign" -f 4 out/unsigned.apk out/aligned.apk
# Ephemeral test certificate; never publish the private key.
keytool -genkeypair -keystore out/test-signing.jks -storepass android -keypass android -alias joan-test -dname "CN=JOAN ECONOMY Test" -keyalg RSA -keysize 2048 -validity 3650 -noprompt
"$BT/apksigner" sign --ks out/test-signing.jks --ks-key-alias joan-test --ks-pass pass:android --key-pass pass:android --out out/JOAN_ECONOMY_ALERTS_v1.2_beta.apk out/aligned.apk
"$BT/apksigner" verify --verbose --print-certs out/JOAN_ECONOMY_ALERTS_v1.2_beta.apk
"$BT/aapt2" dump badging out/JOAN_ECONOMY_ALERTS_v1.2_beta.apk
sha256sum out/JOAN_ECONOMY_ALERTS_v1.2_beta.apk
rm -f out/test-signing.jks
