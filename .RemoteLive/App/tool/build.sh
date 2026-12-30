#!/usr/bin/env bash
set -euo pipefail
[[ ${BUILD_NUMBER:?} =~ ^[1-9][0-9]*$ ]]
flutter build apk --release --no-pub --build-number="$BUILD_NUMBER"
