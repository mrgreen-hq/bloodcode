#!/bin/sh
set -eu
cd "$(dirname "$0")"
BLOOD=${BLOOD:-blood}
case "$("$BLOOD" version)" in
    "blood 0.0.28 "*) ;;
    *) echo 'Usa Blood 0.0.28 para reproducir esta compilación.' >&2; exit 1 ;;
esac
if [ "$(uname -m)" != arm64 ] || [ "$(uname -s)" != Darwin ]; then
    echo 'Se requiere macOS en Apple Silicon.' >&2
    exit 1
fi
export BLOOD_OFFLINE=1
app=build/BloodCode.app
mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources"
"$BLOOD" check
"$BLOOD" build --release bloodcode.main -o "$app/Contents/MacOS/BloodCode"
cp resources/Info.plist "$app/Contents/Info.plist"
cp resources/BloodCode.icns "$app/Contents/Resources/BloodCode.icns"
plutil -lint "$app/Contents/Info.plist"
codesign --force --sign - "$app"
codesign --verify --strict --verbose "$app"
printf '%s\n' "$PWD/$app"

