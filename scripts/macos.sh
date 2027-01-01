#!/bin/sh
# Reproduce the native CI job with BLOOD=/path/to/blood, or fetch the pinned compiler.
set -eu
cd "$(dirname "$0")/.."
test "$(uname -s)-$(uname -m)" = Darwin-arm64
version=$(cat VERSION)
mkdir -p build/dist
# Blood scans the package recursively. Keep the compiler's .blood migration
# files outside the source tree, including on a fully clean machine.
temp=$(mktemp -d /tmp/bloodcode.XXXXXX)
trap 'rm -rf "$temp"' EXIT
if [ -z "${BLOOD:-}" ]; then
    tool="$temp/compiler"
    mkdir "$tool"
    archive="$temp/blood.tar.gz"
    curl -fLsS --retry 3 -o "$archive" \
        https://github.com/anomalyco/blood/releases/download/v0.0.28/blood-0.0.28-macos-arm64.tar.gz
    echo "67037f4b13d6e8eacfd9f320dac2a02f9f6fe393263bed06d02ba281db2d9ee1  $archive" | shasum -a 256 -c -
    tar -xzf "$archive" -C "$tool"
    BLOOD="$tool/blood"
fi
export BLOOD BLOOD_OFFLINE=1
"$BLOOD" lint
"$BLOOD" test --release --engine native --guard
./build.sh
python3 -B scripts/security.py --profile macos
out="$PWD/build/dist/BloodCode-$version-macos-arm64.zip"
stage="$temp/package"
mkdir -p "$stage/licenses/blood"
cp LICENSE THIRD_PARTY_NOTICES.md "$stage/"
for skill in triage timeline remediation; do
    directory="cyber/skills/mrgreen-cyber-$skill"
    mkdir -p "$stage/$directory"
    cp "desktop/$directory/SKILL.md" "$stage/$directory/"
done
for file in LICENSE THIRD-PARTY-NOTICES.md UNICODE-LICENSE.txt; do
    cp "$(dirname "$BLOOD")/$file" "$stage/licenses/blood/"
done
ditto --norsrc --noextattr build/BloodCode.app "$stage/BloodCode.app"
codesign --verify --strict "$stage/BloodCode.app"
ditto -c -k --norsrc --noextattr "$stage" "$out"
unzip -tq "$out"
