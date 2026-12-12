# CLAUDE.md — instruções para o Claude Code neste repositório

## Contexto

Simulações ANSYS (Fluent 15, 2D axisimétrico; Mechanical APDL 15) da bancada de APB do TCC de Iran Wehrmeister Lemos, para: (1) calibrar troca de calor do modelo simplificado em Python (repositório ApbModels); (2) estudar congelamento nos anulares; (3) levantar a complacência da bancada e levar a pressão para um poço real; (4) verificar tensões e fatores de segurança.

- Plano: `docs/ROTEIRO.md` (pacotes B0, P1–P4, S). **Leia antes de começar qualquer tarefa** e diga em qual pacote ela se encaixa.
- Estado do pacote antigo: `docs/revisao_v1.md` (problemas com código R1–R15).
- Dados dos ensaios: `dados/ensaios_tcc.csv` (+ `dados/README.md`).
- Decisões: `docs/decisoes.md` — registre cada decisão de modelagem ali (data, opção escolhida, alternativas, motivo).

## Regras

1. Converse e documente em português. Nomes no código seguem o v1 (português, ASCII, sem acento).
2. Unidades SI. Pressão **absoluta em Pa** nos cálculos; temperatura em K. bar manométrico e °C só em entrada/saída, com sufixos `_bar_g`, `_C`. Declare unidade em todo cabeçalho de CSV e docstring.
3. `legacy/` é **somente leitura**. Versões novas vão em `fluent/`, `estrutural/`, `tools/`.
4. Restrições do Fluent 15 para UDF:
   - C89: declarações no início do bloco, comentários `/* */`, sem `//`, sem VLA;
   - cada `DEFINE_*` em linha própria (o scanner do Fluent exige);
   - só `udf.h` e a biblioteca C padrão;
   - caminhos de arquivo ASCII, curtos (< 240 caracteres no total), Windows;
   - enquanto não houver versão paralela, manter o `#error` para `RP_HOST || RP_NODE`.
5. **Teste sem ANSYS sempre:** `python tests/mock_fluent/rodar_mock.py` precisa passar. Ao usar uma macro nova do Fluent numa UDF, acrescente-a em `tests/mock_fluent/udf.h` com o mesmo significado do manual (cite a seção) e um cenário em `rodar_mock.py`.
6. Status honesto: proposto → implementado → verificado (simulado) → verificado (ANSYS) → validado (ensaio). Só escreva "verificado (ANSYS)" com o `.trn`/CSV que o usuário rodou. Nunca invente resultado de simulação.
7. Rodar ANSYS só com autorização explícita do usuário em cada sessão (usa licença e tempo de máquina). Comandos de lote no `docs/ROTEIRO.md`, seção 3.
8. Propriedades e correlações: sempre com fonte e faixa de validade no código ou no metadado da tabela. Se não souber a fonte, diga. Tabelas são geradas por script versionado, nunca editadas à mão.
9. Coeficientes de troca (h, Nu, k_ef) com **a mesma definição do ApbModels** — cite arquivo e linha do ApbModels de onde tirou a definição.
10. Saídas de simulação em `simulacoes/` (ignorado pelo git). Resultados escolhidos para guardar, em CSV pequeno, em `resultados/<pacote>/`.
11. Um pacote por branch. PR com: o que mudou, como foi testado, o que ainda precisa rodar no ANSYS.
12. Rotinas `/testar-componente`, `/corrigir-falha`, `/revisar-modelo`, `/preparar-pr`: se não existirem em `.claude/commands/`, peça ao usuário para copiar do ApbModels. Não invente o conteúdo delas.

## Comandos

```text
python tests/mock_fluent/rodar_mock.py                 # UDFs no Fluent simulado (precisa de gcc)
python tools/inspecionar_cas.py <caso.cas.gz|malha.msh> # zonas, volumes, tamanhos de célula
python tools/checar_pressao_ensaios.py                 # ΔP medido × rígido × Lamé (estimativa)
python legacy/APB_Desacoplado/preparar.py --config <opcoes.json>   # gerador v1
```

No Windows sem gcc: instalar MinGW-w64 ou usar WSL; alternativa é adaptar `rodar_mock.py` para `cl.exe` (o mesmo do Fluent).

## Física que costuma dar errado aqui

- `C_VOLUME` em axisimétrico é por radiano (multiplicar por 2π para volume físico).
- x é axial **para baixo** nesta malha; gravidade = +9,81 em x.
- Boussinesq com β constante erra o empuxo da água em até ~2× entre 20 e 80 °C; use a fonte de empuxo por UDF (ROTEIRO, B0).
- Anular fechado com densidade variável na continuidade não conserva massa no Fluent; por isso a densidade é constante na continuidade e a variação vai como fonte de momento.
- A pressão dos anulares é calculada pela UDF de balanço de massa; ela **não** escreve o campo de pressão do Fluent.
