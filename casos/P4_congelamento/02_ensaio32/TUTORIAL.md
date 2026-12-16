# Pergunta 4 · 02 · Congelamento nas condições do ensaio 32

**Para que serve.** Rodar o modo congelamento do pacote com as condições do ensaio de congelamento da bancada e comparar os tempos com os termopares:
- quando o anular A passa de 4 °C;
- quando começa o gelo;
- de que lado (em cima ou embaixo) o gelo começa.

A pressão ainda não está no modelo. Ela é o passo seguinte, e o ensaio já mostra o que ela faz (ver `../LEIA.md`).

## Condições (do arquivo `Test_32_Temp_m30bath_High_Flow__07_21_19.csv`)

Medianas durante a vazão fria, que vai de 1,15 h a 10,98 h do arquivo:

| Grandeza | Valor no ensaio | No caso |
|---|---|---|
| Vazão | 0,337 L/min | 0,337 L/min (6,08 g/s de MEG 50 %) |
| Temperatura de entrada | −10,0 °C (`Temp In`) | −10,0 °C, constante |
| Temperatura inicial A/B/C | 20,98 / 21,11 / 21,06 °C | 21,05 °C, uniforme |
| Ambiente | 20,9 (sup) / 19,7 (inf) °C | 20,3 °C |

`t = 0` do caso corresponde a **1,15 h do arquivo** (4125 s), quando a vazão começa. Para extrair as séries no mesmo relógio, rode na raiz do repositório:

```text
python tools/extrair_ensaio.py <pasta>\Test_32_Temp_m30bath_High_Flow__07_21_19.csv --inicio 4125 --duracao_h 9.83 --passo 30
```

## O que o caso não tem (e pode fazer diferença)

- **Entrada mais quente no começo.** No ensaio, a entrada leva ~1 h para chegar a −10 °C (média de −7,1 °C na primeira hora). O caso usa −10 °C desde o início, então deve esfriar um pouco antes.
- **Sentido da vazão.** No ensaio, `Temp Out` (−15,5 °C) é mais fria que `Temp In` (−10,0 °C) o tempo todo. Com o fluido ganhando calor dos anulares, isso só fecha se o frio entrar pela porta de baixo, ou se os sensores estiverem trocados. **O caso entra por cima, como os outros.** Se você confirmar que entrou por baixo, eu remonto o caso.
- **Pressão.** No ensaio, a pressão de A sobe até 278 bar, e a água só congela abaixo de 0 °C (−2,2 °C a 278 bar). O caso congela a 0 °C e sem pressão.
- **Vácuo em B e C.** No ensaio, B e C esfriam e vão a ~0 bar absoluto. Isso não muda o térmico, mas mostra o que o modelo de pressão precisa aguentar.

## Etapas

| Journal | De → até | Passo | Passos | Autosave |
|---|---|---|---|---|
| `iniciar.jou` | inicialização | – | – | – |
| `etapa1.jou` | 0 → 60 s | 0,02 s | 3000 | a cada 10 s |
| `etapa2.jou` | 60 → 1200 s | 0,1 s | 11400 | a cada 60 s |
| `etapa3.jou` | 1200 s → 3 h | 0,5 s | 19200 | a cada 300 s |
| `etapa4.jou` | 3 h → 6 h | 0,5 s | 21600 | a cada 300 s |
| `etapa5.jou` | 6 h → 9,83 h | 0,5 s | 27600 | a cada 300 s |

**Onde parar.** A etapa 3 cobre a passagem por 4 °C (2,6 h no ensaio). A etapa 4 cobre o começo do gelo e o ponto em que a pressão começa a subir no ensaio (4,4 h). A etapa 5 só vale se as anteriores baterem com o ensaio.

**Tempo de máquina.** Não medido. Use o tempo por passo do `P0/01` para estimar antes de começar cada etapa.

**Corrigido em 14/12/2026 (visto no `P0/01`):** no Fluent 15, a UDF parava o `initialize-flow` com `APB: campo termico ainda indisponivel na inicializacao`; a UDF desta pasta já está corrigida. **Journals corrigidos em 16/12/2026** (mesma correção do `P0/01`, que já passou): `/file/confirm-overwrite? no` antes do transcript e depois de cada leitura de caso, e `ok` no `read-case` do caso real. Sem isso, um `.trn` de rodada anterior fazia o Fluent perguntar `OK to overwrite?` e gastar o `read-case` e o `compile` como respostas; o `.trn` começava com `"<caso>.c" invalid command` e o `load` não achava a `libapb` (visto no `P1/03`). Num Fluent recém-aberto, `invalid command [ok]` logo depois da leitura do caso real é normal. Ainda não rodado no Fluent.

## Passo a passo

Igual ao `01_congelamento_base`:
1. `abrir_fluent_aqui.cmd` → **File → Read → Journal → `iniciar.jou`**.
2. Se aparecer o aviso das fontes `gelo_x`/`gelo_y`, associe-as em `fluid_a`, `fluid_b` e `fluid_c`, salve e rode de novo.
3. Feche o Fluent e leia uma etapa de cada vez, reabrindo o Fluent entre elas. Se uma etapa não convergir dentro do passo, reduza o passo para 0,2 s nela.

## O que comparar com o ensaio

Tempos contados do início da vazão:

| Marco | Ensaio 32 | Caso (você preenche) |
|---|---|---|
| A passa 4 °C (média dos termopares) | 2,63 h | |
| Termopar de baixo de A < 0 °C | 2,69 h | |
| Diferença sup − inf em A logo depois | +3 a +4 °C: embaixo mais frio | |
| Pressão de A começa a subir (> 5 bar g) | 4,39 h | – (sem pressão) |
| Pressão de A no fim do frio | 278 bar em 9,56 h, ainda subindo | – |

No monitor (`P4_ens32_monitor.csv`), use `T_A_min_C` e `fliq_A`. Para comparar com os termopares, use a temperatura nos pontos dos termopares, que você pega no CFD-Post: profundidade de inserção a confirmar (ver `dados/README.md`).

## Me mande

- os `.trn` e o monitor;
- a tabela acima preenchida;
- contornos de fração líquida e temperatura (isotermas de 0 e 4 °C) em 2,5 h, 3 h e no fim da última etapa rodada.
