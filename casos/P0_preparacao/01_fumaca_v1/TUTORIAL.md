# Preparação · 01 · O pacote roda no seu Fluent?

**Para que serve.** Antes de qualquer pergunta, conferir que o pacote v1 compila a UDF, lê o caso, inicializa e roda 60 s no seu Fluent 15. Também serve para medir quanto tempo um passo leva na sua máquina, e com isso estimar os casos longos.

**Caso.** O exemplo padrão do v1, sem mudar nada:
- produção, entrada a 50 °C, 0,6 L/min;
- ambiente aberto, laminar;
- P0 = 20 bar g e 0,5 % de ar nos três anulares;
- passo de 0,1 s, 600 passos.

**Testado fora do ANSYS:** a UDF desta pasta compila e roda no Fluent simulado, a partir desta pasta.

## Arquivos

| Arquivo | O que é |
|---|---|
| `abrir_fluent_aqui.cmd` | Abre o Fluent 2ddp serial com o compilador configurado e esta pasta como Working Directory |
| `iniciar.jou` | Compila a UDF (`libapb`), lê o caso, inicializa e grava `P0_fumaca_inicial.cas.gz` |
| `etapa1.jou` | Lê o inicial, roda 600 passos de 0,1 s e grava `P0_fumaca_t000060s.cas.gz` |
| `P0_fumaca.cas`, `P0_fumaca.c` | Caso e UDF |
| `P0_fumaca_pos.cse` | Sessão do CFD-Post |

## Passo a passo

1. Dois cliques em `abrir_fluent_aqui.cmd`. No Launcher: **2D, Double Precision, Serial**; *Setup Compilation Environment for UDF* desmarcado; confira se o *Working Directory* é esta pasta.
2. **File → Read → Journal → `iniciar.jou`.**
3. No console, confira:
   - compilação sem `error` (avisos podem aparecer);
   - `APB desacoplado inicializado. P0abs=2.10132e+06 Pa, alpha0=0.005`;
   - `APB: inicializacao e gravacao do monitor confirmadas.`
4. Apareceu `P0_fumaca_monitor.csv`, com a linha de t = 0, `status_A/B/C = 0` e `P_A_abs_bar ≈ 21,01`.
5. **Feche o Fluent.** Abra de novo pelo `.cmd` e leia **`etapa1.jou`**.
6. Durante a rodada:
   - os resíduos caem a cada passo?
   - **não abra o CSV do monitor no Excel** enquanto roda (o Excel trava o arquivo e a UDF para); copie o arquivo se quiser olhar.

## Me mande

`P0_fumaca_console.trn`, `P0_fumaca_etapa1.trn`, `P0_fumaca_monitor.csv` e quanto tempo de relógio a etapa 1 levou.

## Problemas comuns

| Sintoma | Causa provável |
|---|---|
| Erro de compilação com cabeçalhos | Fluent aberto sem o ambiente do compilador: use o `.cmd`, não o atalho do menu Iniciar |
| `tabela de agua ausente/invalida` | Working Directory errado; a UDF lê `../../comum/agua_TP.csv` |
| `hook de inicializacao nao executado` | Hooks não associados; ver `legacy/APB_Desacoplado/LEIA_ME.md` |
| Para com `nao foi possivel abrir ..._monitor.csv` | CSV aberto no Excel |
