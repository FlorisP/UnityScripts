#!/usr/bin/env bash
set -euo pipefail
umask 077
apk=build/app/outputs/flutter-apk/app-release.apk
tools="${ANDROID_HOME:?}/build-tools/35.0.0"
[[ -s $apk ]]
if "$tools/apksigner" verify "$apk" >/dev/null 2>&1; then
  echo "Unexpected signed input" >&2
  exit 1
fi
: "${KEYSTORE_BASE64:?Missing REMOTELIVE_KEYSTORE_BASE64}"
: "${KEYSTORE_PASSWORD:?Missing REMOTELIVE_KEYSTORE_PASSWORD}"
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
printf %s "$KEYSTORE_BASE64" | base64 --decode > "$tmp/key.p12"
unset KEYSTORE_BASE64
"$tools/apksigner" sign --ks "$tmp/key.p12" --ks-key-alias remotelive \
  --ks-pass env:KEYSTORE_PASSWORD --key-pass env:KEYSTORE_PASSWORD \
  --out "$tmp/RemoteLive.apk" "$apk"
unset KEYSTORE_PASSWORD
"$tools/apksigner" verify --verbose --print-certs "$tmp/RemoteLive.apk" > "$tmp/cert"
grep -Fx "Signer #1 certificate SHA-256 digest: ${EXPECTED_CERT:?}" "$tmp/cert"
"$tools/aapt" dump badging "$tmp/RemoteLive.apk" > "$tmp/manifest"
grep -F "package: name='nl.florisp.remotelive' versionCode='${BUILD_NUMBER:?}' " "$tmp/manifest"
mkdir -p dist
cp "$tmp/RemoteLive.apk" dist/RemoteLive.apk
