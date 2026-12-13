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
en=en/en_US/amy/low
download "$ru/ru_RU-denis-medium.onnx" ru_RU-denis-medium.onnx 879bc365cb14d1380e3f5ed6044162ccf54c99f6161871569b7f830aec3ce841
download "$ru/ru_RU-denis-medium.onnx.json" ru_RU-denis-medium.onnx.json 5891b94580ae739a8cdc5d17591db6800333f85164d13599aca893883d99b9eb
download "$ru/MODEL_CARD" ru_RU-denis-medium.MODEL_CARD 917110d5056810771fd3daea2644bbadf1341816b7631f2043b33be245903432
download "$en/en_US-amy-low.onnx" en_US-amy-low.onnx a5a91abb7de0f104358a25aded480ddacf1ff0762886325886ec406a2e86aab3
download "$en/en_US-amy-low.onnx.json" en_US-amy-low.onnx.json 2250a9a605b8dc35a116717fadc5056695dd809e34a15d02f72a0f52d53d3ebb
download "$en/MODEL_CARD" en_US-amy-low.MODEL_CARD 71b07ded301a96346096a71d8f0d64cbb5f49d5d51004dce28bbb7504e3f65f0
cat > "$target/SOURCES" <<SOURCES
Piper 1.9.1 (GPL-3.0). Corresponding source: https://github.com/OHF-Voice/piper1-gpl/tree/v1.9.1
Voice model source and dataset attribution are in the model cards in models/.
Model snapshot: https://huggingface.co/rhasspy/piper-voices/tree/$revision
SOURCES

# The wheel's console entrypoint is not needed. Keep its bundled libraries and notices.
rm -rf "$target/python/bin"
