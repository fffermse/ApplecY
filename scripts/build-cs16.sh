#!/usr/bin/env bash
# Rebuilds the Counter-Strike 1.6 client/menu/server as WebAssembly side modules for Xash3D FWGS.
# Requires: emcc 4.0.9 (emsdk), cmake, ninja, git, python3.   Output: engine/cs16-client/
# The npm package "cs16-client" was unpublished (2026-09-08), so we build from source.
set -euo pipefail
OUT="$(cd "$(dirname "$0")/.." && pwd)/engine/cs16-client"
W="${WORK:-$(mktemp -d)}"; cd "$W"
git clone https://github.com/FWGS/cs16-client.git && cd cs16-client
git checkout 6f7ceed96426de9aabcca004ce2e9cf4b30f724c        # matches engine xash3d-fwgs@7c58854 (Jan 2026)
git submodule update --init --recursive

# ReGameDLL has no Emscripten platform branch: treat it like Linux
R=3rdparty/ReGameDLL_CS/regamedll
sed -i 's/#elif defined __linux__ || defined __APPLE__/#elif defined __linux__ || defined __APPLE__ || defined __EMSCRIPTEN__/' $R/public/tier0/platform.h
sed -i 's/#ifdef __APPLE__\r$/#if defined __APPLE__ || defined __EMSCRIPTEN__\r/' $R/game_shared/counter.h

# Emscripten's CMake platform can't make SHARED libs by default: build them as SIDE_MODULEs named *.wasm
cat > "$W/inc.cmake" <<'EOF'
set_property(GLOBAL PROPERTY TARGET_SUPPORTS_SHARED_LIBS TRUE)
set(CMAKE_SHARED_LIBRARY_SUFFIX ".wasm")
set(CMAKE_SHARED_LIBRARY_PREFIX "")
set(CMAKE_SHARED_LIBRARY_CREATE_C_FLAGS "-sSIDE_MODULE=1")
set(CMAKE_SHARED_LIBRARY_CREATE_CXX_FLAGS "-sSIDE_MODULE=1")
EOF
F="-fPIC -include dlfcn.h -include unistd.h"
mkdir build && cd build
emcmake cmake .. -G Ninja -DCMAKE_BUILD_TYPE=Release -DBUILD_SERVER=ON -DENABLE_YY_THUNKS=OFF -DMAINUI_USE_STB=TRUE \
  -DCMAKE_PROJECT_INCLUDE="$W/inc.cmake" -DCMAKE_C_FLAGS="$F" -DCMAKE_CXX_FLAGS="$F"
ninja client menu regamedll                                   # skips YaPB bots

mkdir -p "$OUT/cl_dll" "$OUT/dlls"
cp cl_dll/client_emscripten_wasm32.wasm "$OUT/cl_dll/"
cp 3rdparty/mainui_cpp/menu_emscripten_wasm32.wasm "$OUT/cl_dll/"
cp 3rdparty/ReGameDLL_CS/regamedll/cs_emscripten_wasm32.wasm "$OUT/dlls/cs_emscripten_wasm32.so"
python3 - "$OUT/extras.pk3" ../3rdparty/cs16client-extras <<'EOF'
import zipfile,os,sys
out,src=sys.argv[1:3]; z=zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=9)
for d,_,fs in os.walk(src):
    for f in fs: p=os.path.join(d,f); z.write(p,os.path.relpath(p,src))
EOF
echo "done -> $OUT"
