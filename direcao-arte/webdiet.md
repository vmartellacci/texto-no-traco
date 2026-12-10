# Bíblia de direção de arte · WebDiet (@webdiet.com.br)

> Proposta de direção criativa para aprovação do marketing. Não é manual oficial da marca.
> Pessoas nas fotos são geradas por IA: o jurídico confirma a sinalização antes de publicar.

## Essência
Nutrição com ciência, humana e acessível. Mais calor que a VivioMed: comida de verdade,
consultório acolhedor, tecnologia a serviço do cuidado. A imagem parece de revista de bem-estar
bem fotografada, nunca de banco de imagens.

## Look
- **Cor:** base clara e quente (creme, linho, madeira clara) com grafite nos contrastes e UM acento por cena: coral (#E4482B) ou lima (#DBE826), em objeto (xícara, tapete, bloco, pimenta, frutas). Confirmar com o marketing qual acento é o principal.
- **Luz:** luz natural de janela, macia e brilhante, sombras suaves, sensação de manhã.
- **Câmera:** Canon EOS R5. 85 mm f/1.8 para pessoas, 50 mm f/2 para comida e objetos, 35 mm para ambientes.
- **Grade:** cores fiéis e vivas sem saturar, brancos limpos, grão fino.

## Planos
| Plano | Quando usar | Exemplo |
|---|---|---|
| `retrato` | Capa e abertura: nutricionista e paciente em conversa real | Nutricionista de jaleco e paciente olhando o plano alimentar |
| `comida` | Tela de achado e prática: comida de verdade em close | Bowl colorido, azeite sobre peixe, café da manhã com fibras |
| `flatlay` | Rotina: mesa vista de cima | Marmita, shaker, tênis, fones, bloco |
| `ambiente` | Respiro: consultório e cozinha | Cozinha clara com janela, consultório acolhedor |
| `tech` | Tecnologia a favor da pessoa, **sempre com tela apagada** | Tablet apagado ao lado do café |

## Realismo (obrigatório)
Pele com poros, cabelo com fios soltos, leve assimetria, mãos com cinco dedos e pose simples,
comida com imperfeições reais (migalhas, brilho de óleo, folhas irregulares). Sorriso permitido
só se for discreto e espontâneo, nunca posado de banco de imagem.

## Composição para o texto
Sujeito nos dois terços superiores e terço inferior limpo e claro. Para "texto atrás da
pessoa": sujeito único, recortável, bem separado do fundo.

## Nunca
Texto, letras, logotipos, marcas, embalagens com rótulo legível, telas acesas com interface
inventada, comida plastificada ou artificial, promessa de resultado, mãos deformadas, pele de
plástico, a mesma foto repetida em duas telas.

## Variações (para nunca repetir)
Troca-se, entre telas: pessoa, roupa, prato, ângulo, hora da luz, ambiente. O ritmo do carrossel
alterna pessoa, comida, mesa, ambiente, tecnologia.

## Configuração lida pelo motor
```json
{
  "marca": "webdiet",
  "nome": "WebDiet",
  "handle": "@webdiet.com.br",
  "paleta": {"base": "#F3EFE6", "acento": "#E4482B", "acento2": "#DBE826", "grafite": "#26292A"},
  "abertura": "unretouched candid editorial photograph from a real wellness magazine shoot, shot on a Canon EOS R5",
  "look": "bright warm cream and light wood tones with graphite contrasts, soft natural window light, gentle soft shadows, true-to-life vivid but not oversaturated colors, clean whites, a single small coral accent object, faint film grain",
  "realismo": "natural skin texture with visible pores and loose hair strands, natural asymmetry, anatomically correct hands with five fingers in a simple pose, real food with small imperfections like crumbs and oil sheen, subtle spontaneous expression",
  "fecho": "photorealistic, true-to-life, no text, no letters, no logos, no readable packaging, any screen is turned off",
  "negativo": "text, letters, words, logo, watermark, readable packaging label, airbrushed, plastic skin, waxy, deformed face, extra fingers, distorted hands, plastic-looking food, cartoon, 3d render, CGI, oversaturated, stock photo smile, cluttered, lit screen with interface",
  "planos": {
    "retrato": {"lente": "85mm f/1.8 lens", "w": 1280, "h": 1600,
      "composicao": "subject in the upper two thirds of the frame, clean bright empty space in the lower third",
      "variacoes": {"roupa": ["white lab coat over a light shirt", "beige knit cardigan", "gray sweater", "olive linen shirt"], "luz": ["morning window light", "soft afternoon window light", "bright overcast daylight"], "angulo": ["eye level, slightly off-center", "three-quarter view from the side", "over-the-shoulder"]}},
    "comida": {"lente": "50mm f/2 lens", "w": 1280, "h": 1600,
      "composicao": "close-up, shallow depth of field, food in the upper center, clean empty surface in the lower third",
      "variacoes": {"prato": ["colorful vegetable bowl", "grilled fish with olive oil being poured", "fiber-rich breakfast bowl with seeds and berries", "balanced plate with vegetables, protein and grains"], "superficie": ["light oak table", "white linen", "pale stone counter"], "angulo": ["slightly from above", "eye level macro", "45 degrees"]}},
    "flatlay": {"lente": "50mm lens", "w": 1280, "h": 1600,
      "composicao": "top-down flat lay, objects arranged naturally and slightly imperfect, soft shadows, clean bright space in the lower third",
      "variacoes": {"superficie": ["white table", "light oak", "cream linen"], "luz": ["soft window light", "bright daylight"]}},
    "ambiente": {"lente": "35mm lens", "w": 1280, "h": 1600,
      "composicao": "wide interior with leading lines, soft window light, clean bright lower third",
      "variacoes": {"ambiente": ["bright home kitchen", "welcoming nutrition office", "breakfast table by a window"], "luz": ["morning", "midday", "late afternoon"]}},
    "tech": {"lente": "50mm f/2 lens", "w": 1280, "h": 1600,
      "composicao": "device in the upper center with a turned-off screen, a coffee cup and a small plant beside it, clean bright lower third",
      "variacoes": {"dispositivo": ["tablet", "laptop closed", "smartwatch"], "luz": ["soft window light", "bright daylight"]}}
  }
}
```
