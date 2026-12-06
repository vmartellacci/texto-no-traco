#!/bin/bash
# v1.6: v1.5 + tela "Conectar com minha IA" (#conectar) e convite (#convite=<chave>)
set -e
cd /workspace/texto-no-traco
bash build-notes/build_v15.sh
python3 build-notes/patch_v16_conectar.py
node --check gerador-ui.js && echo built v1.6
