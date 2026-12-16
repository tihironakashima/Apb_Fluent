# Dados de referência

## `ensaios_tcc.csv`

Transcrito do TCC de Iran Wehrmeister Lemos (Tabelas 9 a 14). Uma linha por ensaio da matriz principal.

| Coluna | Significado | Unidade | Fonte |
|---|---|---|---|
| `T0_X_C`, `P0_X_bar_g` | temperatura e pressão iniciais do anular X (média sup/inf) | °C, bar manométrico* | Tab. 9 e 12 |
| `Tin_med_C`, `Tamb_med_C`, `Q_med_Lmin` | médias temporais na janela analisada | °C, °C, L/min | Tab. 10 e 13 |
| `Tmanta_med_C` | temperatura média da manta (só injeção) | °C | Tab. 13 |
| `janela_h` | duração do intervalo mostrado nas Figuras 27/28 e 31/32 | h | texto das seções 5.2.1 e 5.3 |
| `dT_X_C`, `dP_X_bar` | variações no fim da janela, relativas ao instante inicial | °C, bar | Tab. 11 e 14 |

\* Os transdutores (BD Sensors DMP 334, 0–1000 bar) são manométricos; o TCC não escreve "g" nas tabelas. Assumido manométrico — **confirmar**.

Cuidados:

- As temperaturas são médias de dois termopares (sup/inf), não médias volumétricas.
- A vazão nominal (0,6/0,9/1,2) é a de referência à temperatura ambiente. Use a medida (`Q_med_Lmin`) ou, melhor, a série temporal.
- Fluido dos anulares segundo o TCC: **etilenoglicol 5 % vol em água deionizada**; circuito interno 10 % vol. O arquivo da campanha se chama `Testes_agua`: **confirmar qual fluido estava nos anulares**.
- O enchimento usou bomba de vácuo antes da bomba manual (reduz, mas não elimina, ar livre).

## `mapa_tcc.csv`

De onde sai cada ensaio do TCC: arquivo do LabVIEW e instante inicial (`inicio_s`, segundos desde a primeira linha do arquivo).

Achado procurando, em todos os arquivos, o instante em que as três temperaturas e as três pressões batem com as Tabelas 9 e 12. Conferido no fim da janela: o ΔT bate com as Tabelas 11 e 14 em até 0,05 °C e o ΔP em até 0,3 bar, nos 9 ensaios.

Os ensaios de injeção do TCC (7–9) são a fase de resfriamento de ensaios que começam aquecendo (rótulo `Temp_10` no nome do arquivo).

## `ensaios_agua.csv`

Resumo dos 19 arquivos da campanha de jun–nov/2026 (`Testes_agua.zip`): data, duração, rótulos do nome, vazão mediana com bomba ligada, faixa de Tin, T0 e P0 na primeira linha, máximos e mínimos de P e T por anular, ambiente mediano, e qual ensaio do TCC está dentro (se algum).

Dos 10 arquivos que não estão no TCC, 9 repetem as mesmas condições nominais (outros dias, outro ambiente) e um é o **ensaio 32 (congelamento)**:
- banho a −30 °C, 0,34 L/min, 9,8 h de vazão fria;
- A congela e chega a 278 bar; B e C vão ao vácuo;
- ver `casos/P4_congelamento/LEIA.md`.

## Séries temporais

Os CSVs do LabVIEW (`Test_XX_...csv`) ficam em `ensaios/brutos/` (não versionados; ver `.gitignore`).

**Formato:**
- algumas linhas de metadados separadas por CR;
- depois, linha de nomes e dados separados por `;`, **decimal `.`**, linhas CRLF;
- primeiro as leituras brutas em mA ("Read ..."), depois as convertidas;
- `Set Point Banho (C)` e `Temp Banho (C)` vêm com "C" no fim do número;
- amostragem de ~1 s, com segundos repetidos.

**Ferramentas:**
- `tools/ler_labview.py` lê o arquivo;
- `tools/extrair_ensaio.py` recorta uma janela e grava as séries a cada N s, por exemplo `--tcc 6`;
- `casos/comum/analisar.py` também lê esses arquivos (conferido).

## Cuidados com os sensores (vistos nos 19 arquivos)

- **Diferença entre os transdutores de cima e de baixo.** Em repouso, o de cima lê menos que o de baixo:

  | Anular | Diferença média (desvio) |
  |---|---|
  | A | 1,3 (0,3) bar |
  | B | 0,9 (0,3) bar |
  | C | 1,0 (0,2) bar |

  - A diferença é quase a mesma a 100–300 bar, então é **offset**, não ganho.
  - Cresce de junho (~0,9 bar em A) para novembro (~1,6 bar).
  - A coluna d'água entre os dois sensores explica só ~0,03 bar.
  - **Hipótese a conferir:** no vácuo do ensaio 32 (pressão absoluta ~0, ou seja, −1,0 bar g), os transdutores de cima marcam −1,1 a −1,3 bar g. Isso indica que o de cima está mais perto do valor real e o de baixo lê ~1 bar alto.
  - A média sup/inf, usada no TCC, teria então ~0,5 bar a mais. Pouco perto de ΔP de centenas de bar, mas importa com P0 baixo (A começa em 0–1 bar g) e perto do vácuo.
  - **Para conferir:** ler os dois transdutores abertos para a atmosfera.
- **Ambiente estratificado.** `Temp Amb` (em cima) e `Temp Inf Amb` (embaixo) diferem até ~8 °C, por exemplo 30,1 e 22,4 °C no ensaio 1 do TCC. O TCC usa a média. O caso do Fluent usa um ambiente uniforme.
- **Ensaio 32: `Temp Out` mais frio que `Temp In`** em ~5,5 °C durante toda a vazão fria. Isso só fecha se o fluido entrou pela porta de baixo ou se os sensores estão trocados. **Confirmar.**
- **Vazão no frio.** O ensaio 32 tem rótulo `High_Flow`, mas mede 0,34 L/min. Pode ser a bomba com MEG 50 % viscoso a −10 °C, ou o medidor fora da calibração nessa viscosidade. **Confirmar.**
