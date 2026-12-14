# Pergunta 1 · 05 · Linha de base: ensaio 9 (injeção 20 °C, 1,2 L/min nominal)

**Pergunta.** Com a física e a malha do v1, mas com as condições medidas do ensaio 9 do TCC, quanto o CFD erra nas temperaturas dos anulares? E a pressão calculada por fora, com Lamé, chega perto da medida? Esta é a **linha de base**: cada melhoria (malha refinada, radiação e, se fizer diferença, empuxo com β variável) vai ser medida contra ela.

**Condições** (`dados/ensaios_tcc.csv`, ensaio 9): Tin = 20,08 °C; Q = 1,24 L/min (medida); Tamb = 24,57 °C; T0 = 50,22 °C (média de A 49,72, B 50,15, C 50,80); manta 230 W; duração 4,41 h. Montagem "ambiente" (aberto) a Tamb; laminar.

**Testado fora do ANSYS.** Caso gerado pelo `preparar.py` do v1; a UDF desta pasta compila e roda no Fluent simulado a partir desta pasta; o `pressao_por_fora.py` foi testado com um monitor simulado.

## O que este caso NÃO representa bem (física v1)

- Malha sem refino de parede (R4), β constante (R5), sem radiação (R3), contato perfeito tubo–flange (R8) — ver `docs/revisao_v1.md`.
- Tin em degrau e vazão constante (médias do TCC), em vez das séries medidas.
- T0 única (média dos três anulares).
- **A pressão que a UDF escreve é rígida e usa o P0 de A nos três anulares.** A pressão para comparar com o ensaio vem do `pressao_por_fora.py` (P0 de cada anular, Lamé e dilatação do aço).
- **Manta:** 230 W é o meio da faixa que o TCC estima (193–262 W); a potência real não foi medida. Compare a T média da manta simulada (`T_manta_C` no CSV do CFD-Post) com os **60,35 °C** medidos. Se ficar longe, me diga: ajustamos a potência num segundo caso.
- **Inicial:** tudo começa a 50,22 °C, inclusive os flanges. Na bancada os flanges estavam mais frios (ver Tabela 7 do TCC); o início do resfriamento vai ficar diferente.

## Etapas

| Journal | De → até | Passo | Passos | Autosave | Grava |
|---|---|---|---|---|---|
| `iniciar.jou` | inicialização | – | – | – | `P1_ens09_inicial.cas.gz` |
| `etapa1.jou` | 0 → 300 s | 0,1 s | 3000 | a cada 60 s | `P1_ens09_t000300s.cas.gz` |
| `etapa2.jou` | 300 → 1800 s | 0,5 s | 3000 | a cada 300 s | `P1_ens09_t001800s.cas.gz` |
| `etapa3.jou` | 1800 → 15876 s | 2 s | 7038 | a cada 300 s | `P1_ens09_t015876s.cas.gz` |

Até 30 iterações por passo. Os passos maiores nas etapas 2 e 3 são uma **hipótese**: o escoamento de entrada já se acomodou e o resto é lento. Confira (abaixo).

## Passo a passo

1. Dois cliques em `abrir_fluent_aqui.cmd` (2D, Double Precision, Serial). **File → Read → Journal → `iniciar.jou`.**
2. Confira no console: compilação sem `error`; `APB desacoplado inicializado`; `inicializacao e gravacao do monitor confirmadas`. O `P1_ens09_monitor.csv` tem a linha de t = 0 com `status = 0`.
3. Olhe o campo inicial (Graphics → Contours → Temperature): anulares a T0, ar a Tamb.
4. **Feche o Fluent.** Abra de novo pelo `.cmd` e leia **`etapa1.jou`**. Anote o tempo de relógio da etapa 1.
5. Ao fim da etapa 1, olhe: vetores de velocidade na entrada do tubo (jato descendo pela porta de 6 mm) e contornos de T no tubo. Os resíduos convergiram dentro de cada passo? Se não, me mande o `.trn` antes de seguir.
6. Feche, abra de novo, leia **`etapa2.jou`**; depois **`etapa3.jou`**.
7. Na etapa 3 (passo 2 s): se os resíduos não caírem dentro de cada passo, ou T_A no monitor oscilar, pare (Ctrl+C no console ou botão Stop), edite o `etapa3.jou` para passo 1 s e o dobro de passos, e rode de novo a partir do último arquivo gravado. Anote a mudança.
8. **Não abra o `P1_ens09_monitor.csv` no Excel enquanto roda** (trava o arquivo e a UDF para). Copie se quiser olhar.

## Pós-processamento

1. **CFD-Post** com esta pasta como Working Directory: File → Load Results → o último `.cas.gz` e os `.dat.gz` do autosave (`P1_ens09_auto...`), carregando a sequência de tempos. **Session → Play Session → `P1_ens09_pos.cse`**. Gera `P1_ens09_termico.csv` (inclui as médias do aço, do flange e da manta).
2. Pressão por fora:
   ```text
   python ../../comum/pressao_por_fora.py P1_ens09_monitor.csv --ensaio 9 --pos P1_ens09_termico.csv
   ```
   Gera `P1_ens09_monitor_pressao_por_fora.csv` e `.png`: pressão rígida e com Lamé + aço, com P0 de cada anular.
3. Compare no fim da janela com o ensaio (TCC, Tabelas 11 e 14):

   | | A | B | C |
   |---|---|---|---|
   | ΔT medido [°C] | −22,17 | −16,73 | −14,08 |
   | ΔP medido [bar] | −156,07 | −123,23 | −87,15 |

   O ΔT do CFD é média volumétrica; o do ensaio é média de dois termopares. Para comparar com o ponto do termopar, use as colunas `T_X_sensor_C` do CSV do CFD-Post (posições provisórias, ver R13).
4. Quando tiver o CSV do LabVIEW deste ensaio: `python ../../comum/analisar.py P1_ens09_termico.csv --pressao P1_ens09_monitor.csv --experimental <arquivo_labview.csv> --inicio <segundos>`.

## Me mande

Os `.trn` de cada etapa, `P1_ens09_monitor.csv`, `P1_ens09_termico.csv`, a saída do `pressao_por_fora.py`, o tempo de relógio de cada etapa e três imagens: vetores na entrada do tubo ao fim da etapa 1; contornos de T nos anulares no fim; contornos de T no tubo no fim.
