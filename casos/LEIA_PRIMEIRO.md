# Casos, organizados por pergunta

Cada pasta `P*` é uma pergunta do `docs/ROTEIRO.md`, com um `LEIA.md` explicando a pergunta e uma subpasta numerada por passo. Cada passo tem o seu `TUTORIAL.md`. **Um passo por vez:** você roda, confere e me manda o que o tutorial pede antes do próximo.

Nada foi rodado no ANSYS ainda. O que foi testado fora dele está escrito em cada tutorial: UDFs compiladas e rodadas num Fluent simulado, scripts conferidos com dados sintéticos ou com exemplos publicados.

## Antes do primeiro passo

1. Coloque o repositório num caminho curto e sem acento (ex.: `C:\apb-fluent`).
2. Confira a linha `FLUENT_EXE` em `comum\abrir_fluent.cmd`.
3. Python 3.9+ com `pip install numpy scipy matplotlib pandas`. Para a Pergunta 5, também `pip install CoolProp`.

## As perguntas

| Pasta | Pergunta | Passos | Estado |
|---|---|---|---|
| `P0_preparacao` | O pacote roda no seu Fluent? | 01 fumaça (60 s) | **Pronto** |
| `P1_troca_de_calor` | Como o calor passa na bancada (Nusselt)? | 01 cavidade · 02 tubo · 03–05 ensaios 6, 1, 9 · 06 perda externa na bancada · 07 malha fina | **Prontos** (07: você faz a malha) |
| `P2_complacencia` | Quanto a bancada cede e como comparar com o poço? | 01 conta de Lamé · 02 ensaio P–V · 03 seu modelo 3D · 04 bancada × poço | 01, 02 **prontos**; 03 aguarda seu 3D; 04 aguarda os raios do poço |
| `P3_seguranca` | Dá para operar com segurança? | 01 contas rápidas · 02 tensões no 3D | 01 **pronto** (faltam nº e classe dos tirantes); 02 aguarda seu 3D |
| `P4_congelamento` | Como congela (frente, 4 °C, pressão)? | 01 linha de base · 02 condições do ensaio 32 | **Prontos** (02: confirmar o sentido da vazão) |
| `P5_propriedades` | Que propriedades entram, e quanto o fluido muda o APB? | 01 comparar fluidos · 02 tabela para a pressão | **Prontos** (precisam do CoolProp ou das tabelas do WellboreProps) |

Sugestão de ordem: `P0/01` → `P1/01` → `P1/02` e, enquanto isso, sem ANSYS: `P3/01`, `P2/01` e `P5/01`. Depois `P1/03` (o ensaio mais curto), `P1/04`, `P1/05`, `P4/01` e `P4/02` (longo).

**Dados da bancada.** Os arquivos do LabVIEW vão em `ensaios/brutos/` (fora do git). `dados/mapa_tcc.csv` diz de que arquivo e de que instante sai cada ensaio do TCC; os tutoriais de `P1/03–05` já trazem o comando de comparação com o arquivo certo. Leia os cuidados com os sensores em `dados/README.md`.

## Pasta `comum`

| Arquivo | O que é |
|---|---|
| `abrir_fluent.cmd` | Lançador do Fluent 15 com o compilador; cada caso tem um `abrir_fluent_aqui.cmd` que chama este |
| `agua_TP.csv` | Água pura, ρ(T, p) e cp, μ, k (CoolProp 8.1.0, IAPWS-95), 10–95 °C, 1–1000 bar |
| `fluidos_termicos.csv` | MEG 10 % e 50 % (CoolProp INCOMP::MEG) e ar, a 1 atm |
| `termico_*.cas.gz`, `congelamento_*.cas.gz` | Casos-base do v1, lidos pelos journals |
| `pressao_por_fora.py` | Pressão de A, B, C a partir das temperaturas do CFD (P0 por anular, Lamé, qualquer tabela de líquido) |
| `analisar.py` | Pós do v1 (comparação com o LabVIEW) |

Não edite `comum` sem registrar em `docs/decisoes.md`: os casos dependem dela.
