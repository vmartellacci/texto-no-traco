# texto no traço · v1.3

App ao vivo: https://vmartellacci.github.io/texto-no-traco/

App de arquivo único (`index.html`, sem build, sem servidor) para criar posts do @vicmartellacci com o efeito de **texto em pincel**: você escolhe a imagem, desenha uma curva com o dedo e a frase se repete ao longo do traço.

## Como usar no iPhone (Safari)

1. Abra o app no **Safari** (de preferência pela URL do GitHub Pages, não pelo app Arquivos, para as fontes e o ícone carregarem). Toque em **Compartilhar → Adicionar à Tela de Início**. O atalho usa o ícone creme com o laço “o” e o ponto vermelho, e abre em tela cheia.
2. **Fundo**: toque em *Escolher da galeria* ou use um fundo liso (creme `#F4EFE6` por padrão). Escolha o formato: Reel/Story, Post ou Quadrado.
3. **Texto**: escreva a frase, escolha a fonte e se ela repete ao longo do traço.
4. **Desenhe** com o dedo sobre a imagem. A página não rola enquanto você desenha. Cada traço novo é uma linha de texto. *Desfazer* remove o último, *Inverter* troca o sentido do último traço (útil se o texto saiu de cabeça para baixo), *Limpar* apaga tudo (toque duas vezes).
5. **Estilo**: tamanho, espaçamento, subir/descer o texto, cor, sombra, mostrar a linha, assinatura “o” com ponto vermelho.
6. **Exportar PNG** → *Compartilhar / salvar* → *Salvar imagem* (vai para o Fotos).
7. **Animar**: escolha *Escrever* (letra por letra) ou *Fluir* (texto correndo pela curva), duração de 4 a 10 s, *Pré-visualizar* e *Gravar vídeo*. No Safari o resultado sai em **MP4**; depois toque em *Compartilhar / salvar* → *Salvar vídeo*.

O projeto (frase, ajustes e traços) é salvo sozinho neste aparelho. A foto também é guardada, se não for pesada demais.

Easter egg: digite `martela` na frase. Ou toque 5 vezes no nome lá em cima.

## Limitações conhecidas
- A gravação de vídeo precisa de Safari com iOS 14.3 ou mais novo, aberto direto no Safari (não dentro de navegadores embutidos como os do Instagram e do WhatsApp). Se não houver suporte, o app avisa e o PNG continua funcionando.
- Em iPhones mais antigos, 1080p pode travar ou sair vazio: use a qualidade **720p**.
- A gravação roda em tempo real: mantenha a tela acesa e o Safari na frente durante os segundos de gravação.
- O vídeo não tem áudio. Para pôr música, use o Instagram na hora de postar.
- As fontes vêm do Google Fonts (precisa de internet na primeira abertura). Sem rede, entram fontes substitutas.
- O texto é medido letra por letra, sem kerning entre pares. Em fontes serifadas muito apertadas, ajuste o espaçamento.
- Ao trocar de formato, os traços ficam centralizados e sem esticar.


## Publicação
O endereço previsto é https://vmartellacci.github.io/texto-no-traco/

Na primeira vez, ligue o GitHub Pages neste repositório: **Settings → Pages → Source: GitHub Actions**, e depois rode de novo o workflow `pages` (aba Actions). Sem esse passo, a URL responde 404. O conector usado para publicar não consegue ligar o Pages sozinho (não tem ferramenta de Pages nem chamada REST genérica), e o `GITHUB_TOKEN` do Actions também não tem permissão para criar o site na primeira vez.

Como alternativa mais simples: **Settings → Pages → Deploy from a branch → main → / (root)**. O app abre, mas o ícone PNG de 180×180 da Tela de Início não entra nesse modo (o conector só envia arquivos de texto; os PNGs são gerados no workflow).

## Testes
- `node --check` no script do `index.html`.
- `node tests/geometry.test.js`: testa suavização, reamostragem e posicionamento das letras.
- `python3 tests/headless_test.py`: roda o app no Chrome headless (Playwright), desenha traços, exporta os PNGs de `samples/` e grava dois vídeos MP4 de teste.

## v1.1

- **Temas**: *Nanquim (Victor)* — fundo creme, tinta, assinatura com ponto vermelho — e *WebDiet* — identidade da marca (variantes Grafite, Lima, Verde e Claro; fonte Fraunces; símbolo da marca; arroba no topo). Trocar de tema troca a identidade inteira.
- **Modo Bloco**: texto em linhas, alinhado à esquerda, com quebra automática. `*palavra*` vira negrito (opcionalmente na cor de destaque) e `|` quebra a linha. O modo Curva continua funcionando em qualquer tema.
- **Logo do tema**: o símbolo da WebDiet vem embutido (Victor é sócio e autorizou). Dá para trocar por outro PNG/SVG/JPG; a troca fica só no aparelho (localStorage).
- **Auto-contorno**: com uma foto, o botão ✦ acha o objeto principal (cor Lab contra os cantos + branco de prato, morfologia, contorno + casco convexo/elipse, tudo em JS no navegador, sem API) e propõe a frase correndo por fora dele (contorno completo/visível, arco superior, arco inferior). O resultado é um traço comum: dá para desfazer, animar, exportar ou desenhar por cima.
- Testes: `node tests/geometry.test.js`, `node tests/autocontour.test.js`, `tests/check_js.sh`, `python3 tests/headless_test.py`, `python3 tests/theme_auto_test.py`.


## v1.2

- O tema WebDiet passou a ser só a **identidade** (paleta, Fraunces, logo, @handle, ênfase de `*palavra*`, famílias de layout). Não impõe mais a cena da placa na praia nem o painel com grão.
- O fundo é a foto do usuário (com véu, cartão ou faixa de cor, como no feed) ou uma cor lisa da marca.
- As variantes Grafite, Lima, Verde e Claro são swatches: um toque acerta fundo, texto, acento e o tint do logo.
- Quatro layouts opcionais, todos pensados para funcionar por cima da foto: *Sobre a foto*, *Cartão*, *Faixa* e *Tipográfico*.
- Curva e auto-contorno herdam fonte e, quando o contraste deixa, a cor do tema.
- Nanquim (Victor) segue separado e igual: creme, tinta, Caveat, assinatura.
- Estudo do feed em `/workspace/referencias/webdiet/estilo.md` e imagens em `referencias/webdiet/feed/`.

## v1.3

**Auto-contorno liso e ajustável.**

- **O que estava torto na v1.2:** o caminho padrão era o contorno do *casco poligonal* de uma máscara irregular: topo quase reto com cantos apertados (curvatura de 0,3 a 6,7 mil-ésimos por px), texto centrado sobre a linha (cruzava o aro do prato), tamanho único e espaçamento fixo.
- **Agora:** o app ajusta uma **elipse** (mínimos quadrados aparados nas bordas do objeto, inflada até a borda externa) ou uma **forma suave** (casco passa-baixa). A curva final é uma spline cúbica periódica por 8 nós, reamostrada por comprimento de arco; a linha do texto fica deslocada `distância + 0,37 × tamanho`, então a **folga até o objeto é constante**.
- **Texto ajustado ao arco:** tamanho e espaçamento automáticos preenchem ~96% do arco centrado; em laço fechado o número de repetições é inteiro e o espaçamento fecha a emenda; o arco inferior sempre lê da esquerda para a direita (nunca de cabeça para baixo).
- **Ajuste à mão (toque):** bolinhas brancas nos nós da curva (concentradas no trecho visível), bolinha vermelha move tudo; controles **Posição**, **Tamanho**, **Espaçamento** e **Distância**; botão **↻ Reajustar automático**; **Alças** liga/desliga. Tudo entra no **Desfazer** (um passo por gesto). PNG e MP4 usam o caminho ajustado; as alças só aparecem na tela. O modelo é gravado no projeto (localStorage).
- **Tolerância do traço** (`validateTrace`, contribuição do Victor): traço desenhado à mão que vira texto ilegível (virada brusca, curva fechada demais para a fonte, cruzamento, espiral) é recusado com o motivo. O mesmo teste vale para o auto-contorno e para o arrasto das alças: um ajuste que deformaria o texto é recusado e a curva fica onde estava.
- Testes: `bash tests/check_js.sh`, `node tests/geometry.test.js`, `node tests/autocontour.test.js`, `node tests/smoothness.test.js`, `node tests/trace-tolerance.test.js`, `python3 tests/v13_adjust_test.py` (alças, sliders, desfazer, reajustar, persistência, vídeo, laço fechado, tolerância), `python3 tests/headless_test.py`, `python3 tests/theme_auto_test.py`.
