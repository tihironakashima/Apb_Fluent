# Registro de decisões

Uma entrada por decisão de modelagem ou de método. Mais recente no topo.

**Atenção:** até 13/12/2026 os pacotes tinham outros rótulos. Nas entradas antigas, leia B0 = P0, P2 = congelamento (hoje P4), P3 = complacência (hoje P2), P4r/P4 = segurança (hoje P3r/P3).

Modelo:

```text
## AAAA-MM-DD — título curto
Pacote: P0 | P1 | P2 | P3 | P4 | P5 | S
Decisão: o que foi escolhido.
Alternativas: o que mais foi considerado.
Motivo: números, referências, resultados que justificam.
Consequência: o que muda nos arquivos / o que fica pendente.
```

## 2026-12-18 — Posição dos termopares e caminho de saída do CFD-Post (P1/03)
Pacote: P1
Decisão: no `P1/03` (`P1_ens06_pos.cse`), os seis pontos de sensor ficam no meio radial de cada anular e a 1/3 e 2/3 da altura do anular: x = 0,550 m (`sup`) e 0,650 m (`inf`); r = 0,034595 m (A), 0,066395 m (B), 0,106430 m (C). O `$saida` passa a ter caminho absoluto.
Alternativas: posição provisória do v1 (15 mm das tampas, x = 0,465 e 0,735 m; R13).
Motivo: posição informada pelo usuário em 18/12/2026; os limites dos anulares (x = 0,450..0,750 m) saem do `tools/inspecionar_cas.py` sobre `P1_ens06.cas`. Na 1ª reprodução da sessão (18/12/2026) o CSV saiu certo, mas em `C:\Users\Tihiro\`: com caminho relativo, o CFD-Post grava na pasta de trabalho dele.
Consequência: R13 resolvido para o `P1/03`. Os outros `*_pos.cse` (P0/01, P1/04, P1/05, P4/01, P4/02) ainda têm a posição provisória e o caminho relativo. O CSV de 18/12 (sensores antigos) deve ser refeito.

## 2026-12-17 — CFD-Post: expressões CEL sem sublinhado
Pacote: P0, P1, P4
Decisão: nos seis `*_pos.cse`, as expressões `APB_...` viram `apb...` (`apbGeloX`, `apbFliq`, `apbTin`, `apbTout`, `apbTA/TB/TC`, `apbTAsensor/...`, `apbQi`, `apbQext`). As colunas do CSV de saída não mudam; `analisar.py` não é afetado.
Motivo: o CFD-Post 15 recusou o `.cse` com `Invalid parameter name 'APB_gelo_x' ... must be named according to 'CEL' restrictions` (17/12/2026): nome de expressão CEL só aceita letras e números.
Consequência: verificado só por leitura (nomes só com letras/dígitos; nenhuma referência antiga sobrando). Confirmação na próxima reprodução da sessão.

## 2026-12-16 — Correção de journal do P0/01 levada para P1/03–05 e P4/01–02
Pacote: P1, P4
Decisão: os `iniciar.jou` e `etapa*.jou` de P1/03–05 e P4/01–02 recebem a mesma correção do `P0/01`: `/file/confirm-overwrite? no` antes do `start-transcript` e depois de cada leitura de caso, e `ok` no `read-case` do caso real. Ordem dos comandos e física sem mudança.

Motivo: 1ª tentativa do `P1/03` no Fluent 15 (16/12/2026). Com um `P1_ens06_console.trn` de rodada anterior na pasta, o `start-transcript` perguntou `OK to overwrite?`; o `read-case` do caso de compilação e o início do `compile` foram gastos como respostas até o `yes`. O transcript abriu só então, começando com `"P1_ens06.c" invalid command`; nada foi compilado e o `load "libapb"` falhou.
Consequência: verificado só sem ANSYS (ordem e formato dos journals; `testar_casos.py` passa). Confirmação na próxima rodada do `P1/03`.

## 2026-12-14 — UDF: gravar a linha de t = 0 sem depender de `Data_Valid_P()` na inicialização
Pacote: P0 (correção levada a P1/03–05 e P4/01–02)
Decisão: em `apb_record`, a checagem `Data_Valid_P()` vale só nos passos (`if(!reset && !Data_Valid_P())return 0;`). `reset = 1` só é usado pelo `DEFINE_INIT`. O Fluent simulado passou a responder `Data_Valid_P() = 0` durante o `DEFINE_INIT`, como o Fluent 15 real. O `rodar_mock.py` mantém o valor antigo só para o v1 congelado em `legacy/`.
Alternativas:
- tirar a gravação da inicialização e escrever a linha de t = 0 no primeiro `DEFINE_EXECUTE_AT_END`: muda o CSV e o `apb_verificar`;
- tirar a checagem de vez: nos passos ela protege contra o monitor rodar sem dados (por exemplo, ao ler só o caso).

Motivo: 2ª tentativa do P0/01 no Fluent 15.0.0 (14/12/2026). O `initialize-flow` parou com `APB: campo termico ainda indisponivel na inicializacao`, que só sai quando `Data_Valid_P()` é 0. As linhas anteriores do `DEFINE_INIT` já tinham escrito `C_T` e `C_UDMI` sem erro, então os campos existem. O Fluent simulado devolvia sempre 1. Com a mudança, ele reprova a UDF antiga com a mesma mensagem e aprova a corrigida.
Consequência: as 6 UDFs de `casos/` corrigidas; `testar_casos.py`, `rodar_mock.py` e `testar_udfs_verificacao.py` passam. O `legacy/APB_Desacoplado/comum/monitor.c.in` continua com o defeito (R17). Inicialização ainda não verificada no Fluent.

## 2026-12-14 — Journals do v1: o `iniciar.jou` responde a pergunta de descarte
Pacote: P0
Decisão: no `iniciar.jou` e no `etapa1.jou` de `P0/01`, manter a ordem do v1 (caso de compilação → compila → carrega → caso real), com duas mudanças:
- `/file/read-case "<caso>.cas" ok`: o `ok` responde ao `OK to discard? [cancel]`, que o Fluent faz depois do nome do arquivo porque compilar e carregar a UDF marcam o caso de compilação como modificado;
- `/file/confirm-overwrite? no` no começo e depois de cada leitura de caso, para uma segunda rodada não parar em `OK to overwrite?`.

Alternativas:
- ler o caso real primeiro: ele já aponta para a `libapb` e para os hooks (`udf/libname`, `udf/init-fcns`), então na primeira rodada a biblioteca ainda não existe; nas seguintes, a DLL carregada pelo caso pode impedir a recompilação no Windows;
- gravar o caso de compilação num arquivo descartável para limpar a marca de modificado: funciona, mas deixa lixo na pasta;
- corrigir no `preparar.py`: `legacy/` é somente leitura.

Motivo: 1ª tentativa do teste de fumaça no Fluent 15 (14/12/2026). A UDF compilou e a `libapb` abriu com as 4 funções, mas o journal parou em `OK to discard?`. Cada linha seguinte foi gasta como resposta inválida e, no fim do arquivo, a leitura foi cancelada: caso não lido, hooks não associados, sem inicializar, sem gravar. Os `etapa1.jou` e `iniciar.jou` lidos depois na mesma sessão pararam em `A transcript has already been started` (os journals são para Fluent novo).
Consequência: `P0/01` corrigido e tutorial atualizado. Os `iniciar.jou` de P1/03–05 e P4/01–02 têm o mesmo padrão: corrigir depois que o P0/01 passar. O `preparar.py` continua gerando o journal antigo; um caso regerado precisa da mesma correção (`docs/revisao_v1.md`, R16).
Verificado (ANSYS), 2ª tentativa, 14/12/2026: `/file/confirm-overwrite? no` é aceito pelo Fluent 15; num Fluent recém-aberto a leitura do caso real não perguntou nada, o `ok` sobrou como `invalid command [ok]` e o journal seguiu até o `initialize-flow` (ver a entrada seguinte).

## 2026-12-14 — Ensaios da bancada ligados aos casos; congelamento real (ensaio 32)
Pacote: P0, P1, P4, P5
Decisão:
- Os 9 ensaios do TCC foram localizados nos arquivos do LabVIEW (`dados/mapa_tcc.csv`). Os tutoriais de P1/03–05 usam o arquivo e o instante corretos.
- O ensaio 32 virou referência da P4: caso `P4/02_ensaio32`, com entrada por cima e Tin constante, e marcos de tempo no `LEIA.md`.
- O leitor `wbp:` da P5 passou a aceitar a saída do `Generate_tables.py` e a recusar pontos com gás.

Alternativas: esperar condições de contorno variáveis no tempo (UDF de perfil) antes de montar o caso do ensaio 32.
Motivo: simples primeiro. O caso com condições constantes já responde quando A passa de 4 °C e onde o gelo começa.
Pendências: sentido da vazão no ensaio 32 (Temp Out < Temp In); fluido dos anulares (TCC: EG 5 %; arquivo: "Testes_agua"); zero dos transdutores (offset de 0,7–1,7 bar entre sup e inf).

## 2026-12-13 — Casos organizados por pergunta; propriedades viram a Pergunta 5
Pacote: todos
Decisão: `casos/` passa a ter uma pasta por pergunta do roteiro (P0_preparacao, P1_troca_de_calor, P2_complacencia, P3_seguranca, P4_congelamento, P5_propriedades), com `LEIA.md` e um passo por subpasta. Rótulos renumerados para casar com a ordem do roteiro explicado. Propriedades dos fluidos (CoolProp, MEG, WellboreProps) viram a P5, com scripts de comparação e de geração de tabela no formato da UDF.
Alternativas: manter `casos/fluent`, `casos/estrutural`, `casos/bancada` (por ferramenta).
Motivo: pedido do usuário; fazer uma pergunta por vez, do começo ao fim.
Consequência: `fluent/` e `estrutural/` da raiz (vazios) foram removidos; caminhos atualizados em README, CLAUDE e roteiros. Trocar o fluido começa pela pressão calculada por fora (`pressao_por_fora.py --tabela`); propriedades térmicas no Fluent só se a P5/01 mostrar diferença relevante.

## 2026-12-13 — ApbModel atual conferido: Lamé e API 5C3 corretos
Pacote: P2, P3r, S
Decisão: nada a corrigir no `mechanics.py` atual. `hoop_strain_coefficients` reproduz Lamé em deformação plana (diferença máxima 2e-16, pressão interna e externa, faces r = a e r = b, raios da bancada + um tubo fino + um grosso). `api_5ct_ratings` usa as constantes P110 da tabela (contínuas nas fronteiras de D/t) e dá os mesmos limites do `seguranca_rapida.py`.
Alternativas: –
Motivo: código colado pelo usuário em 13/12/2026; conferência numérica com `comparar_bancada_poco.u_lame` e com a continuidade das fórmulas API.
Consequência: o `seguranca_rapida.py` passou a usar a Eq. 7.6 (pressão externa equivalente), como `api_5ct_wall_utilization`. O que ainda falta no ApbModel para a bancada é a opção de tensão plana (bancada ~8 % mais flexível). A entrada abaixo fica como histórico da versão de 28/09.

## 2026-12-13 — Halal–Mitchell: sinal do termo em ν² dos coeficientes de pressão externa (versão de 28/09; corrigido na atual, ver acima)
Pacote: P2, S
Decisão: usar Lamé conferido (`casos/P2_complacencia/04_bancada_x_poco/comparar_bancada_poco.py`) nas contas deste repositório; pedir ao ApbModels a conferência de `cw_o`, `ce_o` em `apb_ann_coef`.
Alternativas: usar os coeficientes do `mechanics.py` de 28/09 como estão.
Motivo: em deformação plana, u(b)/p_e = −b/E·[(1−2ν)(1+ν)b² + (1+ν)a²]/(b²−a²). Os coeficientes de pressão interna do código batem com isso; os externos têm o ν² com sinal trocado e saem 18–29 % maiores em módulo. Em tubo fino, o erro tende a (1+ν²)/(1−ν²) − 1 ≈ 18 % (ν = 0,29). Efeito na bancada: Λ diagonal +2/+4/+7 %, Π até ~4 %. Fonte: versão de 28/09 nos arquivos do projeto; não vi a versão atual.
Consequência: diferença pequena na bancada; no poço, o efeito no APB depende de quanto a pressão externa pesa em cada anular e precisa ser medido com a geometria do poço.

## 2026-12-13 — Empuxo: começar pelo nativo; UDF só se fizer diferença
Pacote: B0, P1
Decisão: a verificação da cavidade (caso 02, hoje `P1/01`) é feita primeiro com o Boussinesq nativo do Fluent (Parte A). A fonte de empuxo por UDF (Parte B) fica opcional e só será adotada na bancada se, num ensaio, a diferença entre nativo e UDF for relevante perto do erro contra os termopares.
Alternativas: adotar a UDF de empuxo direto (versão anterior do roteiro).
Motivo: pergunta do usuário (validar o que o programa calcula sozinho antes de trocar por código próprio); simplicidade.
Consequência: roteiro explicado em `docs/ROTEIRO.md`; versão técnica em `docs/ROTEIRO_tecnico.md`.

## 2026-12-12 — Casos montados em casos/, cada um com tutorial
Pacote: B0, P1, P2, P3, P4r, P4
Decisão: 13 pastas em `casos/` (fluent, estrutural, bancada). Casos Fluent de linha de base gerados com o `preparar.py` do v1 (física v1), com condições médias do TCC, T0 média e ar = 0; pressão comparável ao ensaio calculada fora (`casos/comum/pressao_por_fora.py`, P0 por anular + Lamé). Rodadas longas divididas em etapas de passo crescente (0,1 → 0,5 → 2 s), um journal por etapa, Fluent reaberto entre etapas.
Alternativas: esperar a UDF v2 (T0/P0 por anular, perfis medidos) antes de qualquer rodada.
Motivo: ter linha de base já, com o que existe; a v2 é medida contra ela.
Consequência: passo de 2 s na etapa 3 é hipótese a conferir (tutorial manda reduzir se não convergir); manta do ensaio 9 = 230 W (estimada).

## 2026-12-12 — Casos montados um a um, sem rodadas automáticas em série
Pacote: todos
Decisão: o Claude Code pode montar casos (caso, UDF, journal), um por pedido; nada de script que gera e roda vários casos de uma vez.
Alternativas: pipeline que prepara e roda a matriz de ensaios em lote.
Motivo: pedido do usuário; cada caso é conferido e analisado antes do próximo.
Consequência: `preparar.py` continua gerando um caso por chamada; journals não encadeiam casos.

## 2026-12-12 — Simplicidade e uso do modelo 3D estrutural existente
Pacote: todos; P3 e P4 em especial
Decisão: automatizar só as partes tediosas; o usuário monta o caso, a malha e o modelo estrutural e roda tudo. Complacência (P3) e tensões (P4) saem do modelo 3D com tirantes e pré-carga que o usuário já tem, não de um APDL novo.
Alternativas: gerador de malha, montagem do caso por journal e modelo APDL 2D escritos do zero.
Motivo: pedido do usuário; menos código para manter e conferir.
Consequência: gerador de malha e APDL 2D ficam como opção, só se forem necessários; scripts novos se limitam a ler exportações (deslocamentos, `ds.dat`, CSVs) e fazer as contas.

## 2026-12-12 — Escopo reduzido a quatro pacotes ANSYS
Pacote: todos
Decisão: ANSYS só para (P1) troca de calor, (P2) congelamento, (P3) complacência, (P4) segurança; o resto no simplificado.
Alternativas: roteiro com 12 fases (acoplamento completo, fluidos customizados no Fluent, gás no Fluent, 3D externo).
Motivo: evitar abandono no meio; cada pacote entrega um número útil sozinho.
Consequência: acoplamento completo no Fluent (líquido compressível/FSI) fora do escopo; deformações de 10–125 µm não afetam o escoamento.

## 2026-12-12 — Pressão dos anulares por balanço de massa com complacência, não por líquido compressível no Fluent
Pacote: P3, P4
Decisão: manter a pressão calculada pela UDF (ou em Python) com matriz de complacência C e dilatação D.
Alternativas: UDRGM/densidade compressível no Fluent + System Coupling.
Motivo: pressão praticamente uniforme por anular (tempo acústico ~0,2 ms ≪ passo); volume rígido superestima ΔP em 25–55 % e Lamé + dilatação traz para 4–15 % (estimativa em `docs/revisao_v1.md`, R1).
Consequência: C e D vêm da P3 (analítico, APDL e ensaio P–V).
