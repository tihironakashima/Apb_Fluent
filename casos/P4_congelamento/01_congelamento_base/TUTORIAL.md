# Pergunta 4 · 01 · Congelamento, linha de base (sem pressão)

**Perguntas deste caso:**
- O gelo cresce como frente a partir da parede fria, ou aparece no volume todo?
- Como fica a convecção quando a água passa por ~4 °C?
- Quanto tempo até bloquear o anular A?

**Caso.** O modo congelamento do pacote v1:
- MEG 50 % a −15 °C entrando a 0,6 L/min no tubo central;
- tudo começa a 20 °C; ambiente aberto a 20 °C;
- anulares com **água pura**.

**O que o modelo tem:**
- calor latente da água (333,55 kJ/kg), distribuído entre −0,1 e +0,1 °C;
- o gelo trava o escoamento;
- a densidade da água tem o máximo em ~4 °C, então a inversão aparece.

**Testado fora do ANSYS:** a UDF compila e roda no Fluent simulado; a fração líquida vai de 1 a 0 de forma consistente.

**Corrigido em 14/12/2026 (visto no `P0/01`):** no Fluent 15, a UDF parava o `initialize-flow` com `APB: campo termico ainda indisponivel na inicializacao`; a UDF desta pasta já está corrigida. **Journals corrigidos em 16/12/2026** (mesma correção do `P0/01`, que já passou): `/file/confirm-overwrite? no` antes do transcript e depois de cada leitura de caso, e `ok` no `read-case` do caso real. Sem isso, um `.trn` de rodada anterior fazia o Fluent perguntar `OK to overwrite?` e gastar o `read-case` e o `compile` como respostas; o `.trn` começava com `"<caso>.c" invalid command` e o `load` não achava a `libapb` (visto no `P1/03`). Num Fluent recém-aberto, `invalid command [ok]` logo depois da leitura do caso real é normal. Ainda não rodado no Fluent.

## O que este caso ainda não tem

- **Pressão.** O gelo ocupa ~9 % mais volume, então no anular fechado a pressão sobe e a água só congela em temperatura mais baixa. Aqui isso não entra; é o passo seguinte (ver `LEIA.md` desta pergunta).
- **Super-resfriamento.** O modelo supõe que a água congela exatamente na temperatura de fusão.
- **Etilenoglicol 5 %.** Aqui é água pura.
- **Malha fina** na parede do tubo, onde a frente começa.

## Etapas

| Journal | De → até | Passo | Passos | Autosave |
|---|---|---|---|---|
| `iniciar.jou` | inicialização | – | – | – |
| `etapa1.jou` | 0 → 60 s | 0,02 s | 3000 | a cada 10 s |
| `etapa2.jou` | 60 → 1200 s | 0,1 s | 11400 | a cada 60 s |
| `etapa3.jou` | 1200 → 7200 s | 0,5 s | 12000 | a cada 300 s |

Ordem de grandeza (conta minha, não rodada): o anular A chega perto de 4 °C em dezenas de minutos e começa a congelar depois disso. Congelar boa parte do anular leva horas.

## Passo a passo

1. `abrir_fluent_aqui.cmd` → **File → Read → Journal → `iniciar.jou`**. Confira no console: `APB: congelamento termico inicializado; sem previsao de pressao nesta versao.`
2. Se aparecer `fontes gelo_x/gelo_y nao foram executadas`:
   - em **Cell Zone Conditions**, para `fluid_a`, `fluid_b` e `fluid_c`: Source Terms → `gelo_x::libapb` em X Momentum e `gelo_y::libapb` em Y Momentum;
   - não associe no MEG, no ar nem nos sólidos;
   - salve o caso e rode de novo.
3. Feche o Fluent e leia, um de cada vez (reabrindo o Fluent entre eles), `etapa1.jou`, `etapa2.jou` e `etapa3.jou`. Na etapa 3, se não convergir dentro do passo, reduza o passo para 0,2 s.
4. No monitor (`P4_congel_monitor.csv`; copie antes de abrir), acompanhe:
   - `fliq_A`: fração de água ainda líquida em A;
   - `T_A_min_C`: menor temperatura em A.

## O que olhar

- **Frente ou volume todo:** contornos de **User Memory 0** (neste modo é a fração líquida). Uma frente aparece como faixa de gelo colada à parede do tubo central, crescendo para fora.
- **Inversão em ~4 °C:** contornos de temperatura com níveis em 0, 2, 4, 6 e 8 °C, mais vetores de velocidade em A. Acima de ~4 °C, a água junto à parede fria desce. Abaixo, sobe. Aparecem duas células girando ao contrário.
- **Bloqueio:** quando `fliq_A` cai abaixo de ~0,1.

## Me mande

Os `.trn`, o monitor e imagens (fração líquida + isoterma de 4 °C + vetores) em 3–4 instantes:
- antes de chegar a 4 °C;
- logo depois de passar de 4 °C;
- no início do gelo;
- no último instante.
