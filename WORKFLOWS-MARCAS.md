# Workflows dedicados por marca — VivioMed · WebDiet · Rabisco

Decisão do Victor, 2026-12-09: cada marca tem um workflow próprio, local,
de um toque no app da mesa (127.0.0.1:8765, cartão "Workflows das marcas"
no chat do Ême). O motor é `workflows_marcas.py`, ao lado do app; o
ajudante expõe `GET /api/workflow/catalogo` e
`POST /api/workflow/rabisco|viviomed|webdiet` (job com progresso visível:
desliga o Qwen, liga o Draw Things, gera, passa no gate, monta).

Regras dos três: Draw Things local (FLUX.2 klein, Cloud Compute OFF, API
127.0.0.1:7860), difusão nunca escreve texto nem assinatura, montagem com
fonte real, gate antes de mostrar (reprovou, gera outra base), um modelo
grande por vez, publicar só com o sim do Victor.

## Rabisco — poesia visual (@vicmartellacci)

O que funcionou em 2026-12-09 (post da vela): **objeto mínimo num traço
simples + consequência gigante em rabisco denso + muito respiro**. Papel
off-white texturizado, traço preto solto, frase cursiva abaixo, assinatura
dele como asset transparente (`assets/assinatura-victor.png`): V fundo,
lacinho fechado no alto, curva horizontal curta, ponto vermelho separado.
Nunca desenhar a assinatura por código (ele chamou de "péssima") nem pedir
pra difusão inventar.

Rejeições que viraram regra do gate: sol pequeno limpo + rabisco genérico
é fraco e não expressa nada; preto derretendo tomando tudo é horror e não
é ele. O ponto certo é o meio: mínimo, forte, com vazio ao redor.

Biblioteca de conceitos (objeto → consequência): vela→sombra gigante,
semente→árvore enorme, linha→caminho, círculo que abre→estrada,
chave→porta de luz, gota→rio, fio→constelação, janela pequena→céu
inteiro, passarinho→voo enorme, copo→mar. A frase é sempre a dele, exata.

## VivioMed — ciência editorial (@vivio.med, padrão sempre)

Preto #121418 + lima #C6F432, Fraunces. Storytelling jornalístico:
manchete direta, fato primeiro. Foto editorial distinta por tela, gerada
local: close do objeto do tema, profundidade rasa, fundo limpo desfocado,
luz premium, respiro pro texto. Nunca gente sorrindo genérica, nunca cena
poluída, nunca imagem repetida. Sem entusiasmo excessivo nem clickbait;
manchete nunca promete mais que o estudo; pessoa primeiro na copy.
Formato sempre perguntado se ele não disser; intercalar carrossel, cartão,
texto e Reels, nunca o mesmo tipo duas vezes seguidas. O workflow cobre
carrossel científico, cartão e Reels no mesmo padrão visual (foto e gate
são os mesmos; a montagem de cada formato segue o app).

## WebDiet — ciência editorial (@webdiet.com.br, só quando ele pedir)

Grafite/cinza + coral. Mesmo rigor de foto editorial distinta por tela e
gate. Pauta científica com fonte e número na peça, sem prometer além do
estudo. WebDiet nunca é o padrão: só entra quando o Victor pede
explicitamente.

## Referências de 2026-12-09 à tarde (VivioMed e WebDiet)

Sim: as peças de hoje à tarde são referência de estilo dos dois workflows.
Layouts nomeados, escolhíveis por peça e variando entre peças:
**texto-atras** (camada tipográfica gigante atrás do sujeito/objeto
recortado, profundidade), **retrato-editorial** (close do objeto, fundo
limpo desfocado, luz premium), **cartao**, **carrossel** (imagem distinta
por tela) e **cena-video** (Reels no mesmo padrão).

Peças concretas citadas no motor (`REFERENCIAS_2026_12_09`): Cena1–Cena5
do vídeo de visão VivioMed, cartão TEAMS de força publicado, Reels
GLP-1/exercício, e o carrossel WebDiet Low-FODMAP/SII com 6 imagens
distintas aguardando aprovação. Gate confere foto distinta por tela
(hash) e texto que não estoura a moldura (`gate_texto`).
