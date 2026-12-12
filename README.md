# apb-fluent

Simulações ANSYS da bancada de APB (Fluent 15 2D axisimétrico, Mechanical APDL 15) para calibrar o modelo simplificado (ApbModels), estudar congelamento, levantar a complacência da bancada e verificar a segurança estrutural.

**Comece por `docs/ROTEIRO.md`.**

## Estrutura

```text
CLAUDE.md                 regras para o Claude Code
docs/
  ROTEIRO.md              plano por pacotes (B0, P1–P4, S, futuro)
  revisao_v1.md           revisão do pacote antigo (R1–R15) com números
  decisoes.md             registro de decisões de modelagem
dados/
  ensaios_tcc.csv         condições e resultados dos 9 ensaios (TCC, Tab. 9–14)
ensaios/                  CSVs do LabVIEW (brutos/) e condições derivadas (condicoes/)
legacy/APB_Desacoplado/   pacote v1, intocado (somente leitura)
fluent/                   v2: malha, UDFs, gerador de casos, journals, pós   (a criar)
estrutural/               complacência, APDL, segurança                     (a criar)
tools/
  inspecionar_cas.py      zonas, volumes e tamanhos de célula de .cas/.msh ASCII
  checar_pressao_ensaios.py  ΔP medido × rígido × Lamé (estimativa)
tests/mock_fluent/        Fluent simulado para compilar e testar UDFs sem ANSYS
simulacoes/               saídas (ignorado pelo git)
resultados/               resultados escolhidos, CSV pequeno, por pacote
```

## Primeiros comandos

```text
python tests/mock_fluent/rodar_mock.py
python tools/inspecionar_cas.py legacy/APB_Desacoplado/comum/termico_ambiente.cas.gz
python tools/checar_pressao_ensaios.py
```

Requisitos: Python 3.9+, numpy e scipy (só para `checar_pressao_ensaios.py`), gcc (para o Fluent simulado).

## Arquivos grandes

`.cas.gz`, `.msh`, `.step` e `agua_TP.csv` somam ~7 MB e podem ir no git normal. CSVs do LabVIEW (~13 MB cada) e resultados do Fluent (`.dat.gz`) ficam fora: use Git LFS (`git lfs track "ensaios/brutos/*.csv"`) ou uma pasta compartilhada.
