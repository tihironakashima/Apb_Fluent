# apb-fluent

Simulações ANSYS da bancada de APB (Fluent 15 2D axisimétrico, Mechanical APDL 15) para calibrar o modelo simplificado (ApbModels), estudar congelamento, levantar a complacência da bancada e verificar a segurança estrutural.

**Comece por `docs/ROTEIRO.md` (explicado). Para rodar: `casos/LEIA_PRIMEIRO.md`. Detalhes técnicos: `docs/ROTEIRO_tecnico.md`.**

## Estrutura

```text
CLAUDE.md                 regras para o Claude Code
docs/
  ROTEIRO.md              o plano explicado em linguagem direta
  ROTEIRO_tecnico.md      o mesmo plano com equações e pedidos para o Claude Code
  revisao_v1.md           revisão do pacote antigo (R1–R15) com números
  decisoes.md             registro de decisões de modelagem
casos/                    uma pasta por pergunta (LEIA.md), um passo por subpasta (TUTORIAL.md)
  LEIA_PRIMEIRO.md        índice, ordem e status
  comum/                  tabelas, casos-base do v1, lançador do Fluent, pressao_por_fora.py
  P0_preparacao/          01 fumaça do v1
  P1_troca_de_calor/      01 cavidade, 02 tubo, 03–05 ensaios 6/1/9, 06 perda externa, 07 malha v2
  P2_complacencia/        01 Lamé, 02 ensaio P–V, 03 seu 3D, 04 bancada × poço
  P3_seguranca/           01 contas rápidas, 02 tensões no 3D
  P4_congelamento/        01 linha de base, 02 condições do ensaio 32 (congelamento real)
  P5_propriedades/        01 comparar fluidos, 02 tabela para a pressão
dados/
  ensaios_tcc.csv         condições e resultados dos 9 ensaios (TCC, Tab. 9–14)
  mapa_tcc.csv            arquivo do LabVIEW e instante inicial de cada ensaio do TCC
  ensaios_agua.csv        resumo dos 19 arquivos da campanha jun–nov/2026 (inclui o 32, congelamento)
ensaios/                  CSVs do LabVIEW (brutos/) e condições derivadas (condicoes/)
legacy/APB_Desacoplado/   pacote v1, intocado (somente leitura)
tools/
  inspecionar_cas.py      zonas, volumes e tamanhos de célula de .cas/.msh ASCII
  gerar_malha_retangulo.py  malhas dos casos de verificação
  checar_pressao_ensaios.py  ΔP medido × rígido × Lamé (estimativa)
  ler_labview.py          lê os CSVs do LabVIEW
  extrair_ensaio.py       recorta um ensaio (ex.: --tcc 6) e grava as séries a cada N s
tests/mock_fluent/        Fluent simulado para compilar e testar UDFs sem ANSYS
simulacoes/               saídas (ignorado pelo git)
resultados/               resultados escolhidos, CSV pequeno, por pergunta
```

## Primeiros comandos

```text
python tests/mock_fluent/rodar_mock.py
python tests/mock_fluent/testar_casos.py
python tests/mock_fluent/testar_udfs_verificacao.py
python tools/inspecionar_cas.py legacy/APB_Desacoplado/comum/termico_ambiente.cas.gz
python tools/checar_pressao_ensaios.py
```

Requisitos: Python 3.9+, numpy e scipy (`checar_pressao_ensaios.py` e scripts da P2), matplotlib (gráficos), CoolProp (fontes `coolprop:` e `meg:` da P5), gcc (para o Fluent simulado).

## Arquivos grandes

`.cas.gz`, `.msh`, `.step` e `agua_TP.csv` somam ~7 MB e podem ir no git normal. CSVs do LabVIEW (~13 MB cada) e resultados do Fluent (`.dat.gz`) ficam fora: use Git LFS (`git lfs track "ensaios/brutos/*.csv"`) ou uma pasta compartilhada.
