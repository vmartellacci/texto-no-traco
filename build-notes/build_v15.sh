#!/bin/bash
# v1.5: regenera index.html e gerador-ui.js a partir de build-notes/index.v1.4.html e gerador-ui.v1.4.js (cópias do v1.4) + patches
set -e
cd /workspace/texto-no-traco
cp build-notes/index.v1.4.html index.html
python3 build-notes/patch_v15.py
python3 build-notes/patch_v15_ui.py
python3 build-notes/patch_v15_ui2.py
node --check gerador-ui.js && node --check gerador.js && node --check spec.js && echo built
