# Pergunta 4 — Como congela?

**O que a física diz (a confirmar):**
- **Frente, não o volume todo.** O gelo cresce como uma camada a partir da parede fria (o tubo central) para fora. Congelar tudo de uma vez só acontece se a água ficar super-resfriada e cristalizar de repente. O modelo do Fluent não mostra isso; um termopar mostraria um salto de temperatura.
- **Inversão em ~4 °C.** A água é mais densa a ~4 °C. Acima disso, a água que esfria na parede fria desce; abaixo, sobe. Aparecem duas células girando ao contrário, e o gelo cresce desigual em altura.
- **Pressão.** O gelo ocupa ~9 % mais volume. No anular fechado, a pressão sobe, e com pressão maior a água só congela mais frio. O congelamento se trava sozinho.

  Pela curva do gelo Ih (IAPWS R14-08), a pressão de equilíbrio com a parede a cada temperatura é:

  | Parede | Pressão |
  |---|---|
  | −1 °C | 132 bar |
  | −2 °C | 257 bar |
  | −3 °C | 376 bar (perto das válvulas de alívio de 400 bar) |
  | −5 °C | 600 bar |

## O que o ensaio 32 mostrou (17/11/2026)

Banho a −30 °C, MEG frio a 0,34 L/min e −10 °C na entrada, durante 9,8 h; depois o banho volta a +10 °C. Tempos contados do início da vazão. Fonte: `dados/ensaios_agua.csv` e o arquivo do ensaio. Leitura minha dos dados, ainda sem modelo.

![Ensaio 32](ensaio32.png)

**Anular A congelou com pressão:**

| Tempo | O que aconteceu |
|---|---|
| 0 → 2,6 h | A esfria de 21 para 4 °C, com os dois termopares juntos |
| 2,7 h | O termopar de baixo passa de 0 °C (chega a −1,8 °C e salta para −1,1 °C: provável super-resfriamento seguido de nucleação). O de cima fica em +2 a +3 °C: **embaixo mais frio** |
| 2,7 → 4,3 h | Já há gelo, mas a pressão fica em ~0 bar g |
| 4,4 h em diante | A pressão sobe ~100 bar/h e depois desacelera |
| 9,6 h | 278 bar, com os termopares a −3,1 e −4,7 °C. Ainda subia (~25 bar/h) quando a entrada começou a esquentar, então **não é um teto** |

- **Por que a pressão demora a subir.** Ao esfriar de 21 para 0 °C, a água de A contrai e a pressão vai a ~0 bar absoluto. Deve ter aberto um vazio (vapor ou ar que saiu da água). O gelo primeiro ocupa esse vazio, depois pressuriza. É uma hipótese que o modelo de pressão precisa conseguir reproduzir.
- **278 bar.** A curva do gelo dá −2,2 °C de fusão a 278 bar. Os termopares estão abaixo disso, então provavelmente já estão dentro do gelo.
- **Sem bloqueio entre os sensores.** As pressões de cima e de baixo de A ficam juntas o tempo todo, sem tampão de gelo separando os dois transdutores.
- **Sem alívio.** Não chegou nos 400 bar das válvulas.

**B e C não congelaram** (mínimos de 4,1 e 6,4 °C). Esfriando, a pressão caiu até o vácuo (~−1 bar g, ou seja, ~0 bar absoluto) em 0,4 h (B) e 2,5 h (C), e ficou lá. O modelo de pressão precisa tratar esse piso; volume rígido com líquido puro daria pressão negativa.

**Por que embaixo mais frio?** Há duas explicações possíveis:
- **Água fria acumulada embaixo.** Acima de 4 °C, a água fria desce, então o fundo junta a água mais fria antes da inversão.
- **Frio entrando por baixo.** O `Temp Out` mais frio que o `Temp In` aponta para esse lado (ver `02_ensaio32/TUTORIAL.md`).

O CFD com entrada por cima separa as duas. **Precisa confirmar o sentido da vazão neste ensaio.**

## O modelo Python já faz parte disso

Pela documentação do ApbModels de outubro, o modelo simplificado já tem:
- gelo Ih, com a curva de fusão IAPWS e a pressão acoplada;
- frente de Stefan crescendo como casca a partir da parede mais fria;
- convecção natural no líquido que sobra.

Pelo `mechanics.py` atual, o fechamento de volume tem piso de pressão para nós com gelo (`freezing.MINIMUM_PRESSURE`).

O ensaio 32 é o teste direto para o modelo Python:
- tempo até começar o gelo;
- atraso da pressão (o vazio);
- curva P(t) até 278 bar;
- vácuo em B e C.

O CFD serve para conferir as hipóteses do modelo Python: a frente é mesmo uma casca uniforme? Onde o gelo começa?

## Passos

| Passo | O quê | Estado |
|---|---|---|
| `01_congelamento_base` | Frente e inversão, sem pressão, 2 h, condições genéricas | Pronto |
| `02_ensaio32` | As mesmas físicas, nas condições do ensaio 32, até 9,8 h | Pronto (confirmar o sentido da vazão) |

Próximos passos, montados depois de ver o 02:
1. Comparar a frente do CFD com a do Python nas mesmas condições.
2. Pressão: primeiro calculada por fora (fração de gelo de cada célula + densidade do gelo + o vazio inicial); depois, se for preciso, a temperatura de fusão dependendo da pressão dentro do Fluent.
3. Etilenoglicol 5 % (se for o fluido dos anulares): congela numa faixa abaixo de 0 °C, não num ponto.
