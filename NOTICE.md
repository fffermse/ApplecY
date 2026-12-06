# Third-party components in `engine/`

All of this is open-source code. **No Valve game assets are included**: the player imports `valve/` and `cstrike/` from their own copy of the game.

| Path | What | Source |
|---|---|---|
| `engine/xash3d-fwgs/` | Xash3D FWGS WebAssembly port (npm `xash3d-fwgs` 1.2.2, engine commit `7c58854`); only the import paths in `*.js` were rewritten by `scripts/fix-imports.mjs` | https://github.com/FWGS/xash3d-fwgs |
| `engine/cs16-client/cl_dll/client_emscripten_wasm32.wasm` | CS 1.6 client | https://github.com/FWGS/cs16-client @ `6f7ceed` |
| `engine/cs16-client/cl_dll/menu_emscripten_wasm32.wasm` | Main menu | https://github.com/FWGS/mainui_cpp @ `024efda` |
| `engine/cs16-client/dlls/cs_emscripten_wasm32.so` | Game server logic (it is a wasm file) | ReGameDLL_CS @ `cefbb03` |
| `engine/cs16-client/extras.pk3` | Open replacements for HUD/menu resources | `cs16-client/3rdparty/cs16client-extras` |

The wasm files were built with Emscripten 4.0.9 by `scripts/build-cs16.sh`. See each upstream repository for its license and source.
