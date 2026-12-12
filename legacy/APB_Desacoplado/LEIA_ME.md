# APB — configurar um caso e calcular pressão desacoplada

Abra **Iniciar.cmd**, escolha as opções no painel e clique em **Preparar e abrir Fluent**. O pacote gera somente a simulação escolhida. Não há uma árvore pronta com dezenas de combinações.

## Uso

1. Extraia tudo em uma pasta curta e sem acentos, por exemplo **C:\APB**. Mantenha `comum` junto de `preparar.py`.
2. Dê dois cliques em **Iniciar.cmd**. Requer Python **3.9+ com Tcl/Tk** e o compilador C++ já usado no seu Fluent. Não é necessário instalar CoolProp, numpy ou pandas para preparar e rodar os casos.
3. Escolha operação, entrada, temperatura inicial, vazão, ambiente/cavidade, laminar/SST, manta, pressão inicial e ar. Deixe o nome vazio para um nome automático ou escreva seu identificador.
4. Clique **Preparar e abrir Fluent**. Ele abre **2D, Double Precision, SERIAL** com o journal. Se aparecer o Launcher, deixe **Setup Compilation Environment for UDF desmarcado**: o ambiente já foi preparado pelo CMD. Confira também o Working Directory indicado pelo painel.
5. O journal lê a base, compila/carrega **libapb**, lê o caso configurado, associa inicialização e monitor, inicializa e salva Case & Data inicial. Não há ativação de UDRGM ou frações de espécies para preencher.
6. A caixa **Executar os passos e salvar o resultado final** fica inicialmente desmarcada para permitir conferir a inicialização. Marcando-a antes de preparar, o journal também executa o período escolhido e salva o resultado final. O Fluent permanece aberto.

O campo Executável Fluent aponta inicialmente para o caminho que você informou. Se a instalação for diferente, ajuste esse campo. O CMD procura primeiro o Build Tools 2026 já encontrado e depois usa `vswhere`. Aplica os mesmos `/FI` aos cabeçalhos padrão que permitiram compilar na sua máquina; não altera o Windows ou os cabeçalhos instalados.

Use uma sessão nova do Fluent para cada nova simulação. Se o painel abriu um Fluent ainda em execução, ele pede que essa sessão seja encerrada antes de abrir outra.

## Opções iniciais

| Operação | Entrada | T inicial | Manta | Circuito | Anulares | Pressão APB |
|---|---:|---:|---:|---|---|---|
| Produção | 50 °C, editável para 80 °C | 20 °C | desligada | MEG 10% vol | água/ar equivalente | desacoplada |
| Injeção/resfriamento | 20 °C | 50 °C | 500 W | MEG 10% vol | água/ar equivalente | desacoplada |
| Congelamento | −15 °C | 20 °C | desligada | MEG 50% vol | água com calor latente e bloqueio do escoamento | indisponível |

Vazão inicial: **0,6 L/min**, editável para 0,9/1,2 ou outros valores suportados. Pressão inicial dos três anulares: **20 bar manométricos**. Ar inicial: **0,5% em volume no estado T0/P0 já pressurizado**, e não a pressão atmosférica. Esses parâmetros são hipóteses editáveis, iguais nos três anulares nesta versão. A vazão mássica é calculada com a densidade do MEG na temperatura de entrada.

Produção/injeção: temperaturas de **10 a 95 °C**. Congelamento: **−20 a 30 °C**. Os limites suportados são verificados antes de criar arquivos. Trocar a operação aplica seus valores iniciais no painel; você pode editá-los depois. A duração é arredondada para cima até um número inteiro de passos. Passos iniciais: 0,1 s acima de zero e 0,02 s no congelamento; devem ser avaliados por sensibilidade.

Na cavidade, base aberta e teto/lateral fechados, com perda equivalente para a sala. Em ambiente, essas faces também ficam abertas. O domínio é a aproximação axisimétrica já usada, com 1,40 m de altura e 1,20 m de diâmetro; a caixa retangular real não é reproduzida exatamente. A malha, contatos e sólidos foram preservados. Não foi feita nova análise de independência de malha/y+.

## Onde ficam os arquivos

A raiz contém o painel, um CMD, este guia e um exemplo JSON. `comum` contém as bases compactadas, propriedades, UDF, malha, STEP, script DesignModeler e pós-processamento.

Cada escolha cria somente **simulacoes/NOME/**, sem subpastas por parâmetro. Ali ficam:

- **NOME.cas**: caso térmico configurado com malha incorporada.
- **NOME.c**: UDF gerada para as opções escolhidas.
- **iniciar.jou**: único journal de preparação/execução.
- **opcoes.json**, **NOME_resumo.json**: opções e parâmetros derivados.
- **NOME_propriedades.csv**, **NOME_pos.cse**: propriedades do modelo térmico e sessão CFD-Post correspondente.

O Fluent cria `libapb` nessa pasta ao compilar. Essa estrutura interna da biblioteca é exigida pelo compilador e não corresponde a novos casos.

Os resultados recebem o mesmo prefixo:

- **NOME_inicial.cas.gz / .dat.gz** após inicializar.
- **NOME_final.cas.gz / .dat.gz** após os passos automáticos, quando habilitados.
- **NOME_auto…dat.gz** nos intervalos de autosave. Use o CAS configurado/inicial correspondente junto desses DATs.
- **NOME_monitor.csv**: temperaturas e pressão APB por anular a cada passo.
- **NOME_console.trn**: console da preparação/execução automática, inclusive mensagens de compilação.

Um nome já usado recebe `_v02`, `_v03` etc. A rotina não apaga nem sobrescreve suas simulações anteriores. O journal inicializa um NOVO ensaio: não o use para continuar um DAT existente. Se rodar manualmente após a preparação, o autosave permanece ativo; salve o resultado final pela interface com o prefixo escolhido.

Para continuar um resultado, abra o CAS configurado/inicial e o DAT correspondente **na mesma pasta da simulação**, com a biblioteca disponível, sem executar Initialize nem reler o journal de ensaio novo. Preserve o CSV monitor. Se escolher um DAT mais antigo que o fim do CSV, arquive a série posterior e mantenha somente as linhas até o instante desse DAT antes de continuar; não misture dois ramos de evolução temporal.

## Como a pressão é calculada

O Fluent resolve o escoamento térmico. Os líquidos usam **Boussinesq**, com referências coerentes com cada configuração; cp, viscosidade e condutividade são tabelados em temperatura. O ar externo usa o material térmico nativo. As propriedades térmicas dos anulares ficam avaliadas a P0, sem realimentação pela pressão calculada.

A UDF lê as temperaturas e volumes de TODAS as células de cada anular e resolve:

\[
\sum_i \rho_{eq}(T_i,p)\,V_i = m_0,\qquad
\frac{1}{\rho_{eq}}=\frac{1-Y_g}{\rho_{agua}(T,p)}+Y_g\frac{R_{ar}T}{p}.
\]

`m0` é a massa que ocupa o volume rígido a T0, P0 e fração inicial de ar escolhidas. `Yg` é a fração mássica de ar obtida desse estado inicial. Fica constante; a fração volumétrica muda com T e p. A pressão é uniforme por anular nesta aproximação; não há correção hidrostática dos sensores. A integração usa o campo não uniforme de temperatura, não apenas sua média.

Água: tabela **CoolProp HEOS::Water/IAPWS-95**, 10–95 °C, **1–1000 bar ABSOLUTOS**, interpolação bilinear da densidade. Ar do balanço: ideal, R=287,05 J/(kg K). As tabelas são geradas fora do Fluent e já acompanham o pacote. Só o CSV da água é lido pela UDF de pressão; MEG e ar externo não passam por esse leitor.

**A UDF de pressão não escreve o campo Pressure do Fluent nem sua densidade/entalpia.** O APB aparece no CSV e nas memórias:

| Memória | Produção/injeção | Congelamento |
|---|---|---|
| UDM-0 | pressão APB absoluta [Pa]; −1 se indisponível | fração líquida local |
| UDM-1 | fração volumétrica média de ar | zero |
| UDM-2 | código de validade | 10 = pressão não modelada |

No CSV: `P_A_abs_bar`, `P_A_g_bar`, `dP_A_bar`, temperaturas mínima/média/máxima e equivalentes para B/C. `alpha_A` é fração volumétrica, não percentual. `mass_residual_A` é o **resíduo numérico da raiz** do balanço; não é uma verificação independente de conservação de massa do solver térmico. O volume registrado converte a base axisimétrica de 1 radiano para 360°.

Status 0 = previsão válida; 1 = T fora da tabela/NaN; 2 = sem raiz entre 1 e 1000 bar; 3 = tabela/estado inicial inválido; 4 = volume vazio/inválido; 10 = congelamento sem pressão modelada. Para uma previsão inválida, o CSV recebe **nan**, a UDM recebe −1 e o cálculo térmico continua. Não há extrapolação ou pressão substituída artificialmente pelos limites. Falha de leitura da tabela na inicialização interrompe com uma mensagem específica.

Não há expansão do gelo no balanço de pressão, dissolução/segregação do gás, cavitação, vazamento, alívio ou deformação estrutural. Os volumes permanecem rígidos. A próxima extensão poderá substituir os volumes por sua resposta às pressões dos anulares e às temperaturas; ela **ainda não está implementada**. Sem realimentação da pressão, o campo térmico também não inclui os efeitos de compressão sobre propriedades/energia.

## Congelamento

Preservado o modelo térmico com cp aparente integrando **333550 J/kg**, transição −0,1 a +0,1 °C, condutividade da água/gelo e sumidouros de momento `gelo_x/gelo_y`. A UDF usa a mesma fração líquida da integral do pico de cp e empuxo não linear da água. O modelo nativo Solidification/Melting e Boussinesq dos anulares ficam desligados para não duplicar os termos. Os três anulares ficam laminares mesmo quando SST é selecionado para circuito/ar.

O CAS gerado contém as referências das duas fontes nos três anulares. A biblioteca é carregada antes de ler esse CAS. No primeiro passo, a UDF verifica se as fontes foram executadas e interrompe com mensagem específica caso sua versão não tenha resolvido essas associações. Nesse caso, em **Cell Zone Conditions → cada fluid_a/b/c → Source Terms**, selecione `gelo_x::libapb` para x-momentum e `gelo_y::libapb` para y-momentum, e salve o CAS. Não associe essas fontes ao MEG, ar ou sólidos.

## Pós-processamento

Abra os resultados no CFD-Post e execute **NOME_pos.cse**. Ele grava **NOME_termico.csv** no diretório de trabalho do CFD-Post; use a pasta da simulação ou ajuste `$saida` no início da sessão. As posições dos sensores continuam provisórias e devem ser conferidas antes da comparação experimental. O STEP e o script DesignModeler continuam em `comum`; o script gera esboços editáveis, não um AGDB nativo previamente salvo.

Opcionalmente, para h/Nu aparentes e comparação experimental:

```text
python -m pip install numpy pandas matplotlib
python comum/analisar.py simulacoes/NOME/NOME_termico.csv --pressao simulacoes/NOME/NOME_monitor.csv
```

O analisador usa a condutividade do modelo térmico a P0, coerente com o cálculo desacoplado. Não usa uma condutividade corrigida pela pressão APB só no pós-processamento. No congelamento, h/Nu anulares ficam indisponíveis quando há gelo. Para comparar ensaio, acrescente `--experimental arquivo.csv --inicio SEGUNDOS`, após identificar o início real do transiente. Médias volumétricas não são comparadas automaticamente com termopares pontuais.

## Uso sem painel e regeneração opcional

```text
python preparar.py --config opcoes_exemplo.json
Iniciar.cmd --config opcoes_exemplo.json --abrir
```

Você pode carregar o `opcoes.json` de uma simulação no painel e gerar outra com poucas mudanças. Para preparar sem abrir o Fluent, use **Somente preparar**. Para executar o journal manualmente, abra Fluent 2ddp SERIAL, selecione a pasta gerada como Working Directory e use **File → Read → Journal → iniciar.jou**.

As propriedades já estão prontas. Só para regenerá-las é necessário:

```text
python -m pip install CoolProp numpy
python comum/gerar_propriedades.py
```

Depois gere um caso novo pelo painel; simulações antigas mantêm suas propriedades térmicas dentro do CAS, mas a UDF lê o CSV compartilhado da água. Não troque esse CSV no meio de um estudo sem registrar a mudança e abrir nova sessão.

## Verificações e limites da entrega

Verificados fora do ANSYS: geração das **48 combinações** usuais, preservação da malha, vazão mássica, manta 500 W, materiais, modelos viscosos, UDMs e referências de hooks. O núcleo C89 foi compilado e o balanço foi comparado com CoolProp direto, incluindo campos não uniformes, casos sem ar e frações diferentes. O maior erro de pressão nesses testes ficou abaixo de **0,007%**. Foram exercitados também estados fora da faixa e ausência de raiz.

Inicialização, monitor, reinício do estado interno da biblioteca, fontes de gelo e registro das funções foram compilados e exercitados com um cabeçalho **simulado**. Foi conferido que a rotina não escreve P/rho/h do solver. **Não há Fluent/compilador Windows neste ambiente: o novo journal, suas associações e a execução CFD ainda precisam da primeira verificação na sua instalação do Fluent 15.** A compilação anterior na sua máquina era de outra UDF. Se o journal parar, envie a primeira mensagem de erro do arquivo `NOME_console.trn`.

Referências técnicas: [CoolProp](https://coolprop.org/coolprop/LowLevelAPI.html), [macros de célula e volume axisimétrico](https://www.afs.enea.it/project/neptunius/docs/fluent/html/udf/node97.htm), [compilação por journal](https://innovationspace.ansys.com/knowledge/forums/topic/how-to-compile-and-load-fluent-udf-in-linux-using-journal-file/), [fontes de momento](https://www.afs.enea.it/project/neptunius/docs/fluent/html/udf/node244.htm), [MSVC /FI](https://learn.microsoft.com/en-us/cpp/build/reference/fi-name-forced-include-file).
