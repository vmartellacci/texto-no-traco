#!/bin/bash
# node --check em todos os <script> do index.html (extraídos) e em todos os tests/*.js
python3 - <<'PY'
import re
s=open('/workspace/texto-no-traco/index.html',encoding='utf8').read()
blocks=re.findall(r'<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>',s,re.S)
for i,b in enumerate(blocks): open(f'/tmp/tnt-block{i}.js','w').write(b)
print(len(blocks),'bloco(s) <script>')
PY
for f in /tmp/tnt-block*.js /workspace/texto-no-traco/tests/*.js /workspace/texto-no-traco/*.js; do node --check "$f" || exit 1; done
echo "node --check OK"
