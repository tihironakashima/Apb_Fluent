# Pergunta 4 — Como congela?

**O que a física diz (a confirmar):**
- **Frente, não o volume todo.** O gelo cresce como uma camada a partir da parede fria (o tubo central) para fora. Congelar tudo de uma vez só acontece se a água ficar super-resfriada e cristalizar de repente. O modelo do Fluent não mostra isso; um termopar mostraria um salto de temperatura.
- **Inversão em ~4 °C.** A água é mais densa a ~4 °C. Acima disso, a água que esfria na parede fria desce; abaixo, sobe. Aparecem duas células girando ao contrário, e o gelo cresce desigual em altura.
- **Pressão.** O gelo ocupa ~9 % mais volume. No anular fechado, a pressão sobe, e com pressão maior a água só congela mais frio. O congelamento se trava sozinho.

  Pela curva do gelo Ih (IAPWS R14-08), a pressão de equilíbrio com a parede a cada temperatura é:

  | Parede | Pressão |
  |---|---|
  | −1 °C | 132 bar |
  | −3 °C | 376 bar (perto das válvulas de alívio de 400 bar) |
  | −5 °C | 600 bar |

## O modelo Python já faz parte disso

Pela documentação do ApbModels de outubro, o modelo simplificado já tem:
- gelo Ih, com a curva de fusão IAPWS e a pressão acoplada;
- frente de Stefan crescendo como casca a partir da parede mais fria;
- convecção natural no líquido que sobra.

O CFD serve para **conferir essas hipóteses**: a frente é mesmo uma casca uniforme? A inversão em 4 °C muda onde o gelo cresce?

## Passos

| Passo | O quê | Estado |
|---|---|---|
| `01_congelamento_base` | Frente e inversão, sem pressão (modelo v1) | Pronto |

Próximos passos, montados depois de ver o 01:
1. Comparar a frente do CFD com a do Python nas mesmas condições.
2. Pressão: primeiro calculada por fora (fração de gelo de cada célula + densidade do gelo); depois, se for preciso, a temperatura de fusão dependendo da pressão dentro do Fluent.
3. Etilenoglicol 5 %: congela numa faixa abaixo de 0 °C, não num ponto.
