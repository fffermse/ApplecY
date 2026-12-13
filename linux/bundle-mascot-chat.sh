#!/usr/bin/env bash
# Build the baseline x86-64 CPU runtime and include the multilingual local model.
set -euo pipefail

target=$1
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
source_revision=c0a97b762e5ec767dc414f0dc4979befd4c09a52
model_revision=9217f5db79a29953eb74d5343926648285ec7e67
model_root="https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/$model_revision"
mkdir -p "$target" "$scratch/src"

download() {
  curl --proto '=https' --tlsv1.2 --fail --silent --show-error --location \
    --retry 3 --connect-timeout 15 --max-time 300 --output "$2" "$1"
}

download "https://codeload.github.com/ggml-org/llama.cpp/tar.gz/$source_revision" "$scratch/llama.tar.gz"
printf '%s  %s\n' 38edfa323edeea33de6dbeb6ab23adf81296588bcbff1080c9d9176250cfa1d7 "$scratch/llama.tar.gz" | sha256sum --check
tar -xzf "$scratch/llama.tar.gz" --strip-components=1 -C "$scratch/src"
cmake -S "$scratch/src" -B "$scratch/build" -DCMAKE_BUILD_TYPE=Release \
  -DBUILD_SHARED_LIBS=OFF -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_SERVER=OFF -DLLAMA_CURL=OFF \
  -DGGML_NATIVE=OFF -DGGML_SSE42=OFF -DGGML_AVX=OFF -DGGML_AVX2=OFF \
  -DGGML_BMI2=OFF -DGGML_FMA=OFF -DGGML_F16C=OFF -DGGML_OPENMP=OFF -DGGML_LLAMAFILE=OFF
cmake --build "$scratch/build" --parallel 2 --target llama-cli
install -m 0755 "$scratch/build/bin/llama-cli" "$target/llama-cli"
install -m 0644 "$scratch/src/LICENSE" "$target/LICENSE.llama.cpp"
download "$model_root/qwen2.5-0.5b-instruct-q4_0.gguf" "$target/model.gguf"
printf '%s  %s\n' 7671c0c304e6ce5a7fc577bcb12aba01e2c155cc2efd29b2213c95b18edaf6ed "$target/model.gguf" | sha256sum --check
download "$model_root/LICENSE" "$target/LICENSE.Qwen"
download "$model_root/README.md" "$target/MODEL_CARD.Qwen.md"
printf 'Runtime: https://github.com/ggml-org/llama.cpp/tree/%s\nModel: %s\n' "$source_revision" "$model_root" > "$target/SOURCES"
"$target/llama-cli" --version
