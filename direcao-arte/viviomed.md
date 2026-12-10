# Bíblia de direção de arte · VivioMed (@vivio.med)

> Proposta de direção criativa para aprovação do marketing. Não é manual oficial da marca.
> Pessoas nas fotos são geradas por IA: o jurídico confirma a sinalização antes de publicar.

## Essência
Ciência de saúde em tom de jornalismo: fato primeiro, sem clickbait. A imagem tem de parecer
feita por fotógrafo editorial de revista, num consultório ou casa moderna, e nunca um banco de
imagens. Premium, sóbrio, tecnológico sem ser frio.

## Look
- **Cor:** fundo grafite-preto (#121418), pele e tecidos neutros, UM acento lima (#C6F432) por cena, em objeto ou reflexo (tapete, manga, faixa, luz de apoio). Nunca lima espalhado.
- **Luz:** luz suave de janela lateral com contraluz discreto (rim light) separando o sujeito do fundo escuro. Sombras profundas, mas com detalhe.
- **Câmera:** Canon EOS R5. 85 mm f/1.8 para pessoas, 50 mm f/2 para objetos, 35 mm para ambientes.
- **Grade:** contraste médio-alto, preto denso, cores levemente dessaturadas, grão fino de filme.

## Planos
| Plano | Quando usar | Exemplo |
|---|---|---|
| `retrato` | Capa e abertura: relação médico-paciente, conversa real | Médica explica um exame a um paciente, olhar para o papel |
| `objeto` | Tela de dado ou achado: o objeto do tema em close | Caneta de aplicação, haltere, sensor de glicose, tênis |
| `flatlay` | Rotina, "na prática": objetos vistos de cima | Marmita, shaker, relógio, tênis, caderno |
| `ambiente` | Respiro entre telas: espaço do cuidado | Consultório com janela ao amanhecer |
| `tech` | Tecnologia no cuidado: dispositivos, **sempre com tela apagada** | Tablet apagado sobre a mesa, mão de médica ao lado |

## Realismo (obrigatório)
Pele com poros e fios de cabelo soltos, leve assimetria, mãos com cinco dedos e pose simples
(segurando algo ou apoiadas), roupas com vincos, objetos levemente fora de esquadro.
Expressão calma ou concentrada, **sem sorriso de banco de imagem**.

## Composição para o texto
Sujeito nos dois terços superiores e terço inferior limpo e escuro para a manchete.
Para o efeito "texto atrás da pessoa": sujeito único, recortável, centralizado, fundo sem
elementos colados na silhueta.

## Nunca
Texto, letras, logotipos, marcas, telas acesas com interface inventada, rótulos clínicos
sobre a pessoa, prometer resultado, mãos deformadas, pele de plástico, cena poluída,
a mesma foto repetida em duas telas.

## Variações (para nunca repetir)
Troca-se, entre telas: roupa, ângulo, distância, hora da luz, ambiente. O plano e a lente mudam
junto, para o carrossel ter ritmo (pessoa, objeto, mesa, ambiente, tecnologia).

## Configuração lida pelo motor
```json
{
  "marca": "viviomed",
  "nome": "VivioMed",
  "handle": "@vivio.med",
  "paleta": {"base": "#121418", "acento": "#C6F432"},
  "abertura": "unretouched candid editorial photograph from a real magazine shoot, shot on a Canon EOS R5",
  "look": "dark charcoal background, soft side window light with a subtle rim light, deep detailed shadows, medium-high contrast, slightly desaturated neutral colors, a single small lime green (#C6F432) accent object, faint film grain",
  "realismo": "natural skin texture with visible pores and loose hair strands, natural asymmetry, anatomically correct hands with five fingers in a simple pose, slightly wrinkled clothing, calm focused expression, no stock-photo smile",
  "fecho": "photorealistic, true-to-life, no text, no letters, no logos, no writing, any screen is turned off",
  "negativo": "text, letters, words, logo, watermark, airbrushed, plastic skin, waxy, deformed face, extra fingers, distorted hands, cartoon, 3d render, CGI, oversaturated, stock photo smile, cluttered, lit screen with interface",
  "planos": {
    "retrato": {"lente": "85mm f/1.8 lens", "w": 1280, "h": 1600,
      "composicao": "subject in the upper two thirds of the frame, dark empty space in the lower third",
      "variacoes": {"roupa": ["white lab coat over a dark shirt", "navy scrubs", "charcoal blazer and white shirt", "gray knit sweater"], "luz": ["early morning window light", "late afternoon window light", "overcast soft daylight"], "angulo": ["eye level, slightly off-center", "three-quarter view from the side", "over-the-shoulder"]}},
    "objeto": {"lente": "50mm f/2 lens", "w": 1280, "h": 1600,
      "composicao": "close-up, shallow depth of field, object in the upper center, empty dark surface in the lower third",
      "variacoes": {"luz": ["soft window light from the left", "low raking light", "top light with a faint rim"], "angulo": ["slightly from above", "eye level macro", "low angle"], "superficie": ["dark stone", "matte black table", "brushed dark metal"]}},
    "flatlay": {"lente": "50mm lens", "w": 1280, "h": 1600,
      "composicao": "top-down flat lay, objects arranged naturally and slightly imperfect, soft shadows, empty dark space in the lower third",
      "variacoes": {"superficie": ["dark oak table", "black linen", "charcoal concrete"], "luz": ["soft window light", "gentle top light"]}},
    "ambiente": {"lente": "35mm lens", "w": 1280, "h": 1600,
      "composicao": "wide interior with leading lines, soft window light, empty dark lower third",
      "variacoes": {"luz": ["dawn", "late afternoon", "overcast"], "ambiente": ["modern medical office", "quiet waiting room", "home office desk by a window"]}},
    "tech": {"lente": "50mm f/2 lens", "w": 1280, "h": 1600,
      "composicao": "device in the upper center with a turned-off black screen, hands resting naturally beside it, empty dark lower third",
      "variacoes": {"dispositivo": ["tablet", "laptop closed", "smartwatch"], "luz": ["soft window light", "cool dim light with a faint rim"]}}
  }
}
```
