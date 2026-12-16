# Pergunta 1 — Como o calor passa na bancada? (Nusselt)

**Em palavras simples.** O Nusselt diz quantas vezes o fluido em movimento leva mais calor que o mesmo fluido parado. O modelo Python usa correlações ajustadas para o tubo central, os anulares e o lado de fora. Aqui o CFD mostra o que acontece por dentro, e daí saem coeficientes com base física para o Python.

## Passos

| Passo | O quê | Por quê | Estado |
|---|---|---|---|
| `01_verif_cavidade` | Caixa de ar aquecida de um lado; resposta tabelada (Nu = 8,80) | Confiar no Fluent em convecção natural | Pronto |
| `02_verif_tubo` | Tubo com parede quente; Nu = 3,66 | Confiar no Fluent no tubo axisimétrico | Pronto |
| `03_ensaio06_base` | Ensaio 6 (80 °C, 2,7 h), modelo como está | Primeira comparação com os termopares; o mais curto | Pronto |
| `04_ensaio01_base` | Ensaio 1 (50 °C, 5,9 h) | Idem, outra temperatura | Pronto |
| `05_ensaio09_base` | Ensaio 9 (injeção, 4,4 h) | Idem, resfriamento | Pronto (potência da manta estimada) |
| `06_perda_externa_bancada` | Deixar esfriar uma noite em cada configuração | Perda externa medida (aberto, enclausurado, exaustão) | Pronto (procedimento) |
| `07_malha_v2` | Malha mais fina e estudo de independência | Saber se o resultado depende da malha | Você faz a malha |

## O que os ensaios 03–05 têm e não têm

São a **linha de base**: o modelo do pacote v1 com as condições medidas do TCC. Já sabemos do que eles carecem:
- malha grossa;
- radiação;
- β variando com a temperatura;
- contato real tubo–flange.

Cada melhoria vai ser medida contra essa linha de base, **uma de cada vez**.

## Dados da bancada

- **De onde sai cada ensaio.** Cada ensaio do TCC está num arquivo do LabVIEW, a partir de um instante conhecido (`dados/mapa_tcc.csv`). O `tools/extrair_ensaio.py --tcc N` grava as séries no mesmo relógio do caso.
- **Ambiente estratificado.** O ar perto da bancada chega a ~8 °C mais quente em cima do que embaixo (no ensaio 1, 30,1 e 22,4 °C). O caso usa um ambiente uniforme, na média. Isso pesa na perda externa (passo 06) e no h externo.
- **Repetições.** Há 9 repetições das mesmas condições nominais, em outros dias (`dados/ensaios_agua.csv`). Elas dão a repetibilidade da bancada, que é o limite do quanto faz sentido o CFD acertar.

## O que volta para o Python

Coeficientes com a **mesma definição** que o modelo Python usa (mesma temperatura de referência, mesma área):
- h do tubo central;
- k efetivo dos anulares;
- h externo de convecção e de radiação, separados.
