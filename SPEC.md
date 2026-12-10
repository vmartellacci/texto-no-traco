# SPEC · links diretos do WebDiet posts (v1.6)

Contrato para quem gera posts de fora (integração MCP, scripts, outros apps). A validação roda em `spec.js` (mesmo código no navegador e no Node: `require('./spec.js')`).

Base: `https://vmartellacci.github.io/texto-no-traco/`

## Formas do link

| Link | O que abre |
|---|---|
| `#carrossel?spec=<base64url(JSON)>` | Carrossel científico |
| `#cartao?spec=<base64url(JSON)>` | Post com cartão |
| `#texto?text=<frase>&theme=nanquim` | Texto no Traço |
| `#carrossel?specUrl=<https URL>` (ou `#cartao?…`) | baixa o JSON dessa URL |
| `?spec=…#carrossel` | igual (parâmetros antes do `#` também valem) |

- `spec` = JSON em UTF-8 codificado em **base64url** (`+`→`-`, `/`→`_`, sem `=`). JSON puro (começando em `{`, com URL-encode) também é aceito.
- Se o link não traz o tipo (`#?spec=…`), vale o campo `tipo` do JSON (`texto`, `cartao`, `carrossel`). Apelidos: `card`, `cartão`, `carousel`, `text`.
- `specUrl`: só **https**, sem endereços locais, resposta JSON de até 200 KB, 12 s de limite e **CORS liberado** (`Access-Control-Allow-Origin: *`). O corpo pode ser o spec ou `{"tipo":"carrossel","spec":{…}}`.
- Depois de aberto, a URL é limpa (`#carrossel`): recarregar não importa de novo.

### Rotas especiais (v1.6)
- `#conectar`: tela “Conectar com minha IA”.
- `#convite=<chave>`: guarda a chave de acesso ao servidor MCP neste aparelho, tira a chave da URL e abre `#conectar`. Não mexe em nenhum post.

### Nunca sobrescreve em silêncio
O link cria um **projeto novo** do tipo pedido. Se já havia trabalho nesse tipo, ele vira a **versão anterior** (backup no aparelho). O app mostra "Aberto de um link. Seu projeto anterior ficou guardado" com o botão **Restaurar o anterior**, e a tela inicial ganha "Versão anterior guardada… Restaurar". Existe 1 versão anterior por tipo (o Restaurar troca atual ↔ anterior). Projetos ainda em branco não geram backup.

### Erros e ajustes (validação graciosa)
- **Erro** (nada é alterado; aparece "O link não abriu: … Nada foi alterado."): JSON/base64 inválido, spec grande demais (> 200 KB), falta `capa` (cartão/carrossel) ou `text` (texto), tipo desconhecido, `specUrl` fora do ar/sem CORS/não-JSON/não-https.
- **Ajuste automático** (abre mesmo assim; avisos resumidos no cartão amarelo): texto acima do limite é cortado, valor fora da lista de opções cai no padrão, campo desconhecido é ignorado, slide de tipo inexistente é descartado, mais de 9 slides são cortados.

## Post com cartão e Carrossel: campos

Campos desconhecidos geram aviso e são ignorados. Texto aceita `*palavra*` (destaque na cor da marca) e `|` (quebra de linha) nos títulos/manchetes.

### Raiz
| Campo | Tipo | Padrão | Limite / valores |
|---|---|---|---|
| `tipo` | string | do link | `cartao` \| `carrossel` (opcional se o link já diz) |
| `capa` | objeto | — | **obrigatório** |
| `slides` | lista | `[]` | só no carrossel; **máx. 9** (capa + 9 = 10 imagens). Ignorado no cartão |
| `tema` | string | `webdiet` | `webdiet` \| `viviomed`. O `viviomed` é protegido por senha: o link pede a senha primeiro; se não for liberada, abre no WebDiet |
| `layout` | string | `cartao` (cartão) / `sobre` (carrossel) | `cartao` \| `sobre` \| `faixa` \| `tipografico` (alias `limpo`); `blocos` só no tema protegido |
| `swatch` | string | `grafite` | `grafite` \| `lima` \| `verde` \| `claro` |
| `miolo` | string | `claro` | `claro` \| `escuro` (fundo dos slides internos) |
| `formato` | string | `post` | `post` (1080×1350) \| `story` (1080×1920) |
| `textoModo` | string | `auto` | `auto` \| `claro` \| `escuro` (cor do texto na capa) |
| `posicao` | string | automática | `base` \| `topo` |
| `ajusteY` | número | 0 | −15 a 15 (% da altura) |
| `handle` | string | `@webdiet.com.br` | ≤ 40 |
| `credito` | string | `""` | ≤ 200 (ex.: `Foto: Nome / Fonte, CC BY 2.0`) |
| `creditoNaArte` | boolean | false | escreve o crédito na capa |
| `fundo` | texto \| objeto | — | **v1.10 · só no motor local de imagens.** Fundo de textura gerado por IA (só abstrato: grafite, papel, material; nunca pessoas, rostos ou corpos) atrás do conteúdo do tema VivioMed. `"auto"` (o fundo do tema da lâmina), `"grafite-abstrato"`, `"papel-claro"`, `"material/madeira-escura"`, `"geometrico-lima/arco"`, um id ou um arquivo da biblioteca, ou `{ preset, variante, acento, indice, arquivo, id }`. O motor escolhe na biblioteca pré-gerada, calcula o véu que garante a leitura do texto (contraste ≥ 4,5:1) e confere o Lima (< 10%). No navegador comum o campo é ignorado (a arte sai lisa). Veja `motor/ARQUITETURA.md` (webdiet-mcp). |
| `foto` | string | sem foto | URL **https** (≤ 2000, o site da foto precisa liberar CORS) ou `data:image/(png\|jpeg\|webp);base64,…` (≤ 1,5 MB). Se falhar, abre sem foto e avisa |

Sem foto a capa vira só tipografia.

### `capa`
| Campo | Limite |
|---|---|
| `tag` (selo no topo) | ≤ 60 |
| `headline` (manchete) | ≤ 220. **Recomendado ≤ 110**: acima disso a fonte encolhe sozinha. Vazio = o app pede para escrever antes de exportar |
| `sub` | ≤ 200 |
| `rodape` | ≤ 60 |

### `slides[]` (carrossel). `tipo` é obrigatório
Todos aceitam `tag` (≤ 60) e `rodape` (≤ 60, opcional).

| `tipo` | Campos |
|---|---|
| `texto` | `titulo` ≤ 160 · `corpo` ≤ 900 (linha em branco = novo parágrafo) · `foto` boolean (padrão true: mostra a foto num cartão) |
| `dado` | `numero` ≤ 24 (ex. `"1,09 kg"`) · `rotulo` ≤ 160 · `barras` ≤ 6 de `{rotulo ≤60, valor número, texto ≤24, destaque boolean}` · `tabela` `{cols: ≤3 textos, linhas: ≤8 listas [rótulo, v1, v2]}` (células ≤ 40) · `corpo` ≤ 900 |
| `lista` | `titulo` ≤ 160 · `itens` ≤ 8 textos de ≤ 220 |
| `fonte` | `titulo` ≤ 160 (padrão "De onde vem *isso*") · `citacao` ≤ 600 · `limites` ≤ 6 de ≤ 160 · `cta` ≤ 80 (padrão "Salve e envie pra um colega") |

`barras[].valor` pode ser número ou texto com número (`"−4,67 kg"`); usa-se o valor absoluto para o comprimento da barra.

### Exemplo mínimo (cartão), pronto para colar
```json
{"capa":{"tag":"Estudo · Nature Medicine 2026","headline":"Treino de força *protege* o músculo na tirzepatida","sub":"Ensaio clínico, 120 adultos"},"layout":"cartao","swatch":"grafite"}
```
Link:
```
https://vmartellacci.github.io/texto-no-traco/#cartao?spec=eyJjYXBhIjp7InRhZyI6IkVzdHVkbyDCtyBOYXR1cmUgTWVkaWNpbmUgMjAyNiIsImhlYWRsaW5lIjoiVHJlaW5vIGRlIGZvcsOnYSAqcHJvdGVnZSogbyBtw7pzY3VsbyBuYSB0aXJ6ZXBhdGlkYSIsInN1YiI6IkVuc2FpbyBjbMOtbmljbywgMTIwIGFkdWx0b3MifSwibGF5b3V0IjoiY2FydGFvIiwic3dhdGNoIjoiZ3JhZml0ZSJ9
```
Carrossel completo de exemplo: `build-notes/exemplo-spec.json` (GLP-1 e massa magra; 5 slides) ou o botão "Ver exemplo pronto" no app.

## Texto no Traço (`#texto?…`)
Parâmetros de URL (ou as mesmas chaves num JSON via `spec=`):

| Parâmetro | Padrão | Valores |
|---|---|---|
| `text` | — (**obrigatório**) | frase, ≤ 280 |
| `theme` | `webdiet` | `webdiet` \| `nanquim` \| `viviomed` (protegido por senha: o link pede a senha antes de abrir) |
| `mode` | `block` | `block` (linhas à esquerda) \| `curve` (traço; com `foto` + `auto=1` o contorno é automático) |
| `format` | `story` | `story` (1080×1920) \| `post` (1080×1350) \| `square` (1080×1080) |
| `variant` | `grafite` | `grafite` \| `lima` \| `verde` \| `claro` (só tema WebDiet) |
| `layout` | `sobre` | `sobre` \| `cartao` \| `faixa` \| `limpo` (só tema WebDiet) |
| `upper` | 0 | `1` = MAIÚSCULAS |
| `handle` | padrão da marca | ≤ 40 (vazio = sem arroba) |
| `foto` | sem foto | URL https com CORS ou data:image |
| `auto` | 0 | `1` = contorno automático da foto (modo `curve`) |

Exemplo: `#texto?text=a%20gente%20escreve%20o%20que%20o%20sil%C3%AAncio%20n%C3%A3o%20d%C3%A1%20conta&theme=nanquim&format=post`

Se o link só traz parâmetros sem `text`, dá erro e nada muda. O projeto anterior vira backup em `localStorage` (`tnt.project.v1.bak`).

## Gerar o link
```js
const S = require('./spec.js');          // ou window.WDSpec no navegador
const link = BASE + '#carrossel?spec=' + S.encodeSpec(meuSpec);
const { ok, spec, warnings, errors } = S.normalizeSpec('carrossel', meuSpec); // testa antes de enviar
```
Tamanho: um carrossel de 5 slides vira ~3,3 mil caracteres (cabe em URL de navegador; para specs maiores, hospede o JSON e use `specUrl`).

## Armazenamento no aparelho (para quem integra)
`tnt.gen.v1` (cartão/carrossel), `tnt.gen.v1.img.<tipo>` (foto), `tnt.gen.v1.bak` (versão anterior), `tnt.project.v1` (Texto no Traço). Nada sai do aparelho, exceto a busca de fotos livres (Openverse e Wikimedia Commons).

## Profundidade (v1.11, opcional)

Campo `profundidade` na `capa` e nos slides `texto`. O efeito é montado dentro da foto, por isso vale para qualquer tema (WebDiet e VivioMed) sem mexer no pack.

```json
"profundidade": { "estilo": "fundo", "palavra": "NUTRIÇÃO", "recorte_url": "/midia/sujeito-1.png", "escurecer": 0.38, "y": 0.1 }
```

- `estilo`: `fundo` (palavra atrás do sujeito), `contorno` (palavra vazada atrás), `hud` (cartões de dashboard, sem palavra).
- `palavra`: até 12 caracteres (obrigatória em fundo e contorno).
- `recorte_url`: PNG do sujeito com transparência, da mesma foto. Gerado por `POST /api/midia/editorial` (`{cena, preset, formato, seed}` com preset retrato|objeto|flatlay|ambiente), que devolve `foto` e `recorte`.
- `escurecer` 0..0.7 e `y` 0..0.5 são opcionais.
- Estilo inválido, sem recorte ou sem palavra: o campo é descartado com aviso e a tela fica normal.
