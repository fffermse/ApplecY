#!/usr/bin/env bash
# Install the pinned offline neural voice distribution into the ISO staging tree.
set -euo pipefail

target=$1
root=$(cd "$(dirname "$0")" && pwd)
revision=787e2bde51f316fdd6727dbe37b765f37c766413
upstream="https://huggingface.co/rhasspy/piper-voices/resolve/$revision"
mkdir -p "$target/models"
python3 -m pip --isolated --disable-pip-version-check install --index-url https://pypi.org/simple \
  --no-cache-dir --no-compile --only-binary=:all: --require-hashes \
  --target "$target/python" -r "$root/mascot-voice-requirements.txt"

download() {
  local asset=$1 filename=$2 sha256=$3
  curl --proto '=https' --tlsv1.2 --fail --silent --show-error --location \
    --retry 3 --connect-timeout 15 --max-time 300 --output "$target/models/$filename" "$upstream/$asset"
  printf '%s  %s\n' "$sha256" "$target/models/$filename" | sha256sum --check
}

ru=ru/ru_RU/denis/medium
en=en/en_US/john/medium
download "$ru/ru_RU-denis-medium.onnx" ru_RU-denis-medium.onnx 879bc365cb14d1380e3f5ed6044162ccf54c99f6161871569b7f830aec3ce841
download "$ru/ru_RU-denis-medium.onnx.json" ru_RU-denis-medium.onnx.json 5891b94580ae739a8cdc5d17591db6800333f85164d13599aca893883d99b9eb
download "$ru/MODEL_CARD" ru_RU-denis-medium.MODEL_CARD 917110d5056810771fd3daea2644bbadf1341816b7631f2043b33be245903432
download "$en/en_US-john-medium.onnx" en_US-john-medium.onnx 789c6c875726e627ddee93d51d8727859abe9c091c3d141591f4b83c2072e988
download "$en/en_US-john-medium.onnx.json" en_US-john-medium.onnx.json af60f177b6b550f3d7a302720c0fb89e7f94a82b5dca464775ef63b1c69ba09a
download "$en/MODEL_CARD" en_US-john-medium.MODEL_CARD a056da65cd70dcbda96fc3420fe8d3442dbf3c8b75f49cdf800a715b42e299d1
cat > "$target/SOURCES" <<SOURCES
Piper 1.9.1 (GPL-3.0). Corresponding source: https://github.com/OHF-Voice/piper1-gpl/tree/v1.9.1
Voice model source and dataset attribution are in the model cards in models/.
Model snapshot: https://huggingface.co/rhasspy/piper-voices/tree/$revision
SOURCES

# The wheel's console entrypoint is not needed. Keep its bundled libraries and notices.
rm -rf "$target/python/bin"
