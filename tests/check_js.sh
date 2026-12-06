#!/bin/bash
# node --check no <script> do index.html
python3 - <<'PY'
s=open('/workspace/texto-no-traco/index.html',encoding='utf8').read()
open('/tmp/tnt.js','w').write(s.split('<script>')[1].split('</script>')[0])
PY
node --check /tmp/tnt.js && echo "node --check OK"
