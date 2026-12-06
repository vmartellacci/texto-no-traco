#!/bin/bash
# regenera index.html e gerador-ui.js a partir de build-notes (index.v1.3.html + patch + gabaritos)
set -e
cd /workspace/texto-no-traco
python3 build-notes/patch_v14.py
python3 - <<'PY'
import json
ex=json.load(open('/workspace/webdiet-gerador/specs/exemplo-spec.json')); ex.pop('credito',None)
t=open('/workspace/texto-no-traco/build-notes/gerador-ui.tpl.js',encoding='utf8').read()
open('/workspace/texto-no-traco/gerador-ui.js','w',encoding='utf8').write(t.replace('/*EXAMPLE*/null',json.dumps(ex,ensure_ascii=False)))
PY
node --check gerador-ui.js && node --check gerador.js && echo built
