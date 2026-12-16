# CLAUDE.md — instruções para o Claude Code neste repositório

## Contexto

Simulações ANSYS (Fluent 15, 2D axisimétrico; Mechanical APDL 15) da bancada de APB do TCC de Iran Wehrmeister Lemos, para: (1) calibrar troca de calor do modelo simplificado em Python (repositório ApbModels); (2) estudar congelamento nos anulares; (3) levantar a complacência da bancada e levar a pressão para um poço real; (4) verificar tensões e fatores de segurança.

- Plano: `docs/ROTEIRO.md` (explicado, para o usuário) e `docs/ROTEIRO_tecnico.md` (pacotes P0–P5 e S, com equações e critérios — use este). Casos montados: `casos/<pergunta>/<passo>/` (índice em `casos/LEIA_PRIMEIRO.md`; cada pergunta tem `LEIA.md`, cada passo tem `TUTORIAL.md`). Ao mudar um passo, atualize o tutorial dele na mesma mudança. Passo novo = subpasta nova numerada na pergunta certa. **Leia antes de começar qualquer tarefa** e diga em qual pacote ela se encaixa.
- Estado do pacote antigo: `docs/revisao_v1.md` (problemas com código R1–R15).
- Dados dos ensaios: `dados/ensaios_tcc.csv`, `dados/mapa_tcc.csv` (arquivo e instante de cada ensaio do TCC), `dados/ensaios_agua.csv` (19 arquivos) e `dados/README.md` (formato e cuidados com os sensores). Os CSVs brutos ficam fora do git, em `ensaios/brutos/`; leia com `tools/ler_labview.py`.
- Decisões: `docs/decisoes.md` — registre cada decisão de modelagem ali (data, opção escolhida, alternativas, motivo).

## Regras

0. **Simplicidade.** Você (Claude Code) pode montar casos — caso Fluent, UDF, journal —, **um por pedido**. O usuário confere, roda o ANSYS e analisa cada caso antes do próximo. **Não escreva rotinas que geram e rodam vários casos de uma vez** (laços sobre ensaios, filas, pipelines). Um journal prepara ou roda um único caso. Automatize só o que é repetitivo e tedioso (lista em `docs/ROTEIRO_tecnico.md`, "Modo de trabalho"). Antes de criar uma ferramenta, classe ou camada nova, pergunte se um passo manual com lista de conferência resolve. Prefira scripts curtos, legíveis e com comentários sobre a física, a frameworks.
1. Converse e documente em português. Nomes no código seguem o v1 (português, ASCII, sem acento).
2. Unidades SI. Pressão **absoluta em Pa** nos cálculos; temperatura em K. bar manométrico e °C só em entrada/saída, com sufixos `_bar_g`, `_C`. Declare unidade em todo cabeçalho de CSV e docstring.
3. `legacy/` é **somente leitura**. Casos e scripts novos vão em `casos/<pergunta>/<passo>/`; o que servir a várias perguntas, em `casos/comum/` ou `tools/`.
4. Restrições do Fluent 15 para UDF:
   - C89: declarações no início do bloco, comentários `/* */`, sem `//`, sem VLA;
   - cada `DEFINE_*` em linha própria (o scanner do Fluent exige);
   - só `udf.h` e a biblioteca C padrão;
   - caminhos de arquivo ASCII, curtos (< 240 caracteres no total), Windows;
   - enquanto não houver versão paralela, manter o `#error` para `RP_HOST || RP_NODE`.
5. **Teste sem ANSYS sempre:** `python tests/mock_fluent/rodar_mock.py` precisa passar. Ao usar uma macro nova do Fluent numa UDF, acrescente-a em `tests/mock_fluent/udf.h` com o mesmo significado do manual (cite a seção) e um cenário em `rodar_mock.py`.
6. Status honesto: proposto → implementado → verificado (simulado) → verificado (ANSYS) → validado (ensaio). Só escreva "verificado (ANSYS)" com o `.trn`/CSV que o usuário rodou. Nunca invente resultado de simulação.
7. Rodar ANSYS só com autorização explícita do usuário, uma rodada por vez (usa licença e tempo de máquina). Comandos no `docs/ROTEIRO_tecnico.md`, seção 3.
8. Propriedades e correlações: sempre com fonte e faixa de validade no código ou no metadado da tabela. Se não souber a fonte, diga. Tabelas são geradas por script versionado, nunca editadas à mão.
9. Coeficientes de troca (h, Nu, k_ef) com **a mesma definição do ApbModels** — cite arquivo e linha do ApbModels de onde tirou a definição.
10. Saídas de simulação ficam na pasta do passo (ignoradas pelo git: `*.dat`, monitor, `.trn`) ou em `simulacoes/`. Resultados escolhidos para guardar, em CSV pequeno, em `resultados/<pergunta>/`.
11. Um pacote por branch. PR com: o que mudou, como foi testado, o que ainda precisa rodar no ANSYS.
12. Rotinas `/testar-componente`, `/corrigir-falha`, `/revisar-modelo`, `/preparar-pr`: se não existirem em `.claude/commands/`, peça ao usuário para copiar do ApbModels. Não invente o conteúdo delas.

## Comandos

```text
python tests/mock_fluent/rodar_mock.py                 # UDFs do v1 no Fluent simulado (precisa de gcc)
python tests/mock_fluent/testar_casos.py               # UDF de cada caso do Fluent em casos/*/NN_*, rodando da própria pasta
python tests/mock_fluent/testar_udfs_verificacao.py    # UDFs opcionais de P1/01 e P1/02
python tools/inspecionar_cas.py <caso.cas.gz|malha.msh> # zonas, volumes, tamanhos de célula
python tools/checar_pressao_ensaios.py                 # ΔP medido × rígido × Lamé (estimativa)
python tools/extrair_ensaio.py --tcc 6 --pasta ensaios/brutos   # séries do ensaio no relógio do caso
python casos/P5_propriedades/01_comparar_fluidos/comparar_fluidos.py tabela: meg:0.05   # β, κ, β/κ por fluido
python legacy/APB_Desacoplado/preparar.py --config <opcoes.json>   # gerador v1
```

No Windows sem gcc: instalar MinGW-w64 ou usar WSL; alternativa é adaptar `rodar_mock.py` para `cl.exe` (o mesmo do Fluent).

## Física que costuma dar errado aqui

- `C_VOLUME` em axisimétrico é por radiano (multiplicar por 2π para volume físico).
- x é axial **para baixo** nesta malha; gravidade = +9,81 em x.
- Boussinesq com β constante erra o empuxo da água em até ~2× entre 20 e 80 °C. A fonte de empuxo por UDF corrige, mas **só adote depois de comparar nativo × UDF num ensaio** (decisões, 13/12); se a diferença for pequena, fica o nativo.
- Anular fechado com densidade variável na continuidade não conserva massa no Fluent; por isso a densidade é constante na continuidade e a variação vai como fonte de momento.
- A pressão dos anulares é calculada pela UDF de balanço de massa; ela **não** escreve o campo de pressão do Fluent.
- O líquido da UDF é **água pura** (tabela IAPWS-95); a bancada usa etilenoglicol 5 %. O WellboreProps 6.5 não tem glicol. Ver `casos/P5_propriedades/LEIA.md`.
- Lamé: a bancada é tensão plana (tubos deslizam nas gaxetas); o poço é deformação plana. O `mechanics.py` atual do ApbModel (`hoop_strain_coefficients`) é Lamé em deformação plana, conferido; para a bancada falta a opção de tensão plana (ver `docs/decisoes.md`, 13/12).
