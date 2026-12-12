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
- A vazão nominal (0,6/0,9/1,2) é a de referência à temperatura ambiente. Use a medida (`Q_med_Lmin`) ou, melhor, a série temporal do CSV do LabVIEW.
- Fluido dos anulares nos ensaios: **etilenoglicol 5 % vol em água deionizada**. Circuito interno: 10 % vol.
- O enchimento usou bomba de vácuo antes da bomba manual (reduz, mas não elimina, ar livre).

## Séries temporais

Os CSVs do LabVIEW (`Test_XX_...csv`) ficam em `ensaios/brutos/` (não versionados se forem grandes; ver `.gitattributes`). Colunas usadas: `Flow Meter IN (LPM)`, `Temp In (C)`, `Temp Out (C)`, `Temp Sup/Inf A|B|C (C)`, `Pressao Sup/Inf A|B|C (bar)`, `Temp Amb (C)`, `Temp Inf Amb (C)`, `Temp Sup Flange (C)`, `Temp Inf Flange (C)`, `Temp Manta (C)`, `Temp Sup Ext_C (C)`, `Temp Inf Ext_C (C)`. Separador `;`, decimal `,`, cabeçalho com linhas de metadados antes da linha de nomes.
