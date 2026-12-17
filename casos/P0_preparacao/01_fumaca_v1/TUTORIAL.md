# Preparação · 01 · O pacote roda no seu Fluent?

**Para que serve.** Antes de qualquer pergunta, conferir que o pacote v1 compila a UDF, lê o caso, inicializa e roda 60 s no seu Fluent 15. Também serve para medir quanto tempo um passo leva na sua máquina, e com isso estimar os casos longos.

**Caso.** O exemplo padrão do v1, sem mudar nada:
- produção, entrada a 50 °C, 0,6 L/min;
- ambiente aberto, laminar;
- P0 = 20 bar g e 0,5 % de ar nos três anulares;
- passo de 0,1 s, 600 passos.

**Testado fora do ANSYS:** a UDF desta pasta compila e roda no Fluent simulado, a partir desta pasta.

**Verificado no Fluent 15 (14/12/2026):**
- 1ª tentativa: a UDF compila e a `libapb` abre com as 4 funções (`apb_inicializar`, `apb_monitor`, `apb_agora`, `apb_verificar`). O journal antigo parou na pergunta `OK to discard?`. Journal corrigido.
- 2ª tentativa, com o journal corrigido: `confirm-overwrite? no` aceito; caso real lido sem a pergunta (o `ok` sobrou como `invalid command [ok]` e o journal seguiu); `mesh/check` sem erro; hooks associados. O `initialize-flow` parou na UDF com `APB: campo termico ainda indisponivel na inicializacao`: dentro do `DEFINE_INIT`, o Fluent 15 ainda responde `Data_Valid_P() = 0`. UDF corrigida (a checagem vale só nos passos); o Fluent simulado agora reproduz esse comportamento e reprovava a UDF antiga com a mesma mensagem.
- Falta rodar de novo a partir da inicialização.

## Arquivos

| Arquivo | O que é |
|---|---|
| `abrir_fluent_aqui.cmd` | Abre o Fluent 2ddp serial com o compilador configurado e esta pasta como Working Directory |
| `iniciar.jou` | Lê um caso só para compilar (`../../comum/termico_ambiente.cas.gz`), compila e carrega a UDF (`libapb`), lê o caso real respondendo `ok` à pergunta de descarte, inicializa e grava `P0_fumaca_inicial.cas.gz` |
| `etapa1.jou` | Lê o inicial, roda 600 passos de 0,1 s e grava `P0_fumaca_t000060s.cas.gz` |
| `P0_fumaca.cas`, `P0_fumaca.c` | Caso e UDF |
| `P0_fumaca_pos.cse` | Sessão do CFD-Post |

## Passo a passo

1. Dois cliques em `abrir_fluent_aqui.cmd`. No Launcher: **2D, Double Precision, Serial**; *Setup Compilation Environment for UDF* desmarcado; confira se o *Working Directory* é esta pasta.
2. **File → Read → Journal → `iniciar.jou`.** Só num Fluent recém-aberto: não leia outro journal antes nem depois dele na mesma sessão. Antes, com o Fluent fechado:
   - se existir a pasta `libapb` de uma rodada anterior, apague-a: o journal compila a UDF do zero;
   - se quiser guardar os `.trn` da tentativa anterior, renomeie-os: o journal sobrescreve sem perguntar.
3. No console, confira:
   - compilação sem `error` (avisos podem aparecer, ver abaixo);
   - depois de `/file/read-case "P0_fumaca.cas" ok`: **nenhum** `Please answer o[k] or c[ancel]`, e sim as mensagens de leitura do caso, terminando em `Done.`. `invalid command [ok]` logo depois é o normal num Fluent recém-aberto: o Fluent não fez a pergunta e o journal segue;
   - `APB desacoplado inicializado. P0abs=2.10132e+06 Pa, alpha0=0.005`;
   - `APB: inicializacao e gravacao do monitor confirmadas.`
4. Apareceu `P0_fumaca_monitor.csv`, com a linha de t = 0, `status_A/B/C = 0` e `P_A_abs_bar ≈ 21,01`.
5. **Feche o Fluent.** Abra de novo pelo `.cmd` e leia **`etapa1.jou`**.
6. Durante a rodada:
   - os resíduos caem a cada passo?
   - **não abra o CSV do monitor no Excel** enquanto roda (o Excel trava o arquivo e a UDF para); copie o arquivo se quiser olhar.

**Avisos esperados, que não param nada:**
- `warning C4113` no `udf_names.c`: arquivo gerado pelo próprio Fluent; o compilador só reclama da forma de declarar os ponteiros de função.
- `Material ...: New property "Molecular Weight" has been added` (`agua_ar_ref`, `meg10`) e `Available material properties or methods have changed`: aparecem ao ler os dois casos. Na interface, essa última vem numa janela de informação; é só clicar OK. No `P0_fumaca.cas`, os dois são Boussinesq, e a massa molar não é usada.
- `it is recommended to use a specified operating density value of zero`: o v1 usa densidade de operação = densidade do ar a Tamb (1,205 kg/m³), com o ar externo como gás ideal. Isso só muda a parte hidrostática do campo de pressão do Fluent. No ar, o efeito no gás ideal é no máximo ρ·g·h = 1,205 × 9,81 × 1,4 m (altura da cavidade) ≈ 17 Pa em 1 atm, ou 0,02 %. A pressão dos anulares vem da UDF e não usa esse campo.

## Me mande

`P0_fumaca_console.trn`, `P0_fumaca_etapa1.trn`, `P0_fumaca_monitor.csv` e quanto tempo de relógio a etapa 1 levou.

## Problemas comuns

| Sintoma | Causa provável |
|---|---|
| Erro de compilação com cabeçalhos | Fluent aberto sem o ambiente do compilador: use o `.cmd`, não o atalho do menu Iniciar |
| `tabela de agua ausente/invalida` | Working Directory errado; a UDF lê `../../comum/agua_TP.csv` |
| `hook de inicializacao nao executado` | Hooks não associados; ver `legacy/APB_Desacoplado/LEIA_ME.md` |
| Para com `nao foi possivel abrir ..._monitor.csv` | CSV aberto no Excel |
| `OK to discard? [cancel]` seguido de vários `Please answer o[k] or c[ancel]` | Journal sem o `ok` na linha do `read-case` (versão antiga). Cada linha seguinte foi gasta como resposta e, no fim, a leitura foi cancelada: caso não lido, sem hooks, sem inicializar, sem gravar. Digitar `ok` depois não adianta. Feche o Fluent e rode o `iniciar.jou` corrigido num Fluent novo |
| `Error: A transcript has already been started.` e o journal para ali | Journal lido numa sessão que já tem transcript aberto (por exemplo, `etapa1.jou` logo depois do `iniciar.jou`). Feche o Fluent e abra outro pelo `.cmd` |
| CFD-Post: `CCL validation failed` com `Invalid parameter name 'APB_...'` | `.cse` antigo, com sublinhado no nome das expressões (o CEL não aceita). Use o `.cse` corrigido em 17/12/2026 e abra o CFD-Post de novo |
| `OK to overwrite?` no meio do journal | Journal sem `/file/confirm-overwrite? no` (versão antiga) e arquivo de uma rodada anterior na pasta |
| `Error: APB: campo termico ainda indisponivel na inicializacao.` no `initialize-flow`, e o journal para | UDF antiga, com `if(!Data_Valid_P())return 0;` no começo de `apb_record`. A corrigida tem `if(!reset && !Data_Valid_P())`. Apague a pasta `libapb` e rode o `iniciar.jou` de novo num Fluent novo |
| `File "P0_fumaca_inicial.cas.gz" not found!` no `etapa1.jou` | O `iniciar.jou` não chegou ao fim. Resolva o erro dele primeiro |
