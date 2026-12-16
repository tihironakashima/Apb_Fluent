# Roteiro explicado — o que vamos fazer no ANSYS e por quê

Versão explicada (13/12/2026). A versão técnica, com equações e pedidos para o Claude Code, está em `docs/ROTEIRO_tecnico.md`. Para rodar, vá direto para `casos/LEIA_PRIMEIRO.md`.

Nada foi rodado no ANSYS ainda.

---

## 1. A ideia em poucas linhas

A bancada tem:
- um **tubo central**, por onde passa fluido quente (produção) ou frio (injeção);
- três **anulares fechados** em volta dele, chamados A, B e C, cheios de líquido.

Quando o líquido de um anular esquenta, ele quer dilatar. Como está preso, a **pressão sobe**: isso é o APB.

Já temos um **modelo simplificado em Python** que prevê as temperaturas e as pressões. Ele é rápido, mas depende de dois tipos de número que hoje são ajustados "no olho":

1. **Quanto calor passa** do tubo para os anulares e dos anulares para o ar. São os coeficientes de troca, h, ou o Nusselt.
2. **Quanto a bancada cede** quando a pressão sobe. Os tubos de aço incham um pouquinho. É a **complacência**.

O ANSYS entra para **medir esses números por dentro**, onde o termopar não chega, e devolver ao Python números com base física. Também entra para responder duas perguntas de projeto: **congelamento** e **segurança**. Uma quinta pergunta, sobre **propriedades dos fluidos**, é quase toda em Python.

Regra que vale para tudo:

- só vai para o ANSYS o que o Python não consegue fazer sozinho;
- cada etapa termina num número que volta para o Python;
- você roda um caso por vez e confere;
- se parar no meio, o que já foi feito continua útil.

---

## 2. A preparação e as cinco perguntas

Cada pergunta tem a sua pasta em `casos/`, com um `LEIA.md` e um passo por subpasta.

### Preparação — o pacote roda no seu Fluent?

**Pasta:** `casos/P0_preparacao`.

Rodar 60 s do exemplo do pacote v1. Se compilar, inicializar e andar, os outros casos do Fluent vão funcionar do mesmo jeito.

**Como o APB é calculado no Fluent.** Por uma UDF, a cada passo de tempo:
1. o Fluent calcula as temperaturas;
2. a UDF procura a pressão que mantém a massa de cada anular constante, em **volume rígido**;
3. a pressão vai para um arquivo.

Essa pressão não volta para o cálculo térmico: é o "desacoplado". Por isso cada caso também traz a pressão **calculada por fora**, com as mesmas temperaturas do CFD, o P0 de cada anular e o inchamento dos tubos.

---

### Pergunta 1 — Como o calor passa na bancada? (Nusselt)

**Em palavras simples.** O Nusselt diz quantas vezes o fluido em movimento transporta mais calor do que o mesmo fluido parado (só condução). Nu = 1 é fluido parado; Nu = 10 é dez vezes mais.

**Onde olhar:**
- **Tubo central.** O fluido entra por um furo de 6 mm num tubo de 33 mm: é um jato. Na produção, o fluido quente entra por cima e desce; como quente quer subir, o jato desce, perde força e volta (como uma fonte de água ao contrário). As correlações que o Python usa hoje dão um Nusselt 5 a 12 vezes maior que o valor de livro para tubo liso. Ou isso é real (jato, mistura), ou está compensando outro erro do modelo. O CFD mostra qual dos dois.
- **Anulares.** Dentro de cada anular a água forma células de convecção: sobe junto à parede quente e desce junto à fria. Queremos saber quanto isso aumenta a troca em relação à condução pura.
- **Externo.** A bancada perde calor para o ar por convecção e por **radiação**. A conta mostra que a radiação da manta é do mesmo tamanho da convecção (~6 contra ~5 W/m²K a 50 °C), e nem o Fluent v1 nem o Python incluem radiação hoje.
- **Flanges.** Os flanges são o maior "acumulador de calor" da bancada (mais que toda a água dos anulares). Quanto calor eles roubam pelas pontas muda as temperaturas.

**Como vamos fazer.**
1. **Primeiro, confiar no Fluent.** Dois testes curtos com resposta conhecida da literatura:
   - **cavidade quadrada** aquecida de um lado: convecção natural com resultado tabelado;
   - **tubo** com parede quente: Nusselt = 3,66 conhecido.

   Se o Fluent, montado do nosso jeito, acertar esses dois, podemos confiar nele na bancada.
2. **Rodar os ensaios reais** (1, 6 e 9 do TCC) e comparar com os termopares. A primeira rodada usa o modelo como está (linha de base). Depois melhoramos malha, radiação e o resto, uma coisa de cada vez, e vemos se chega mais perto.
3. **Extrair os coeficientes** do CFD com a mesma definição que o Python usa, e ajustar o Python.
4. **Perda externa** medida na própria bancada (deixar esfriar uma noite em cada configuração: aberta, enclausurada, com exaustão). É mais simples e mais confiável que simular o ar da sala.

**Sai no final:** coeficientes de troca para o Python, justificados.

**Pasta:** `casos/P1_troca_de_calor` (passos 01 a 07).

---

### Pergunta 2 — Quanto a bancada cede? (complacência)

**Em palavras simples.** A água é muito "dura": para comprimir 1 % do volume, precisa de ~220 bar. Então qualquer coisa que dê um pouco mais de espaço derruba a pressão:
- o tubo inchar alguns micrômetros;
- o flange afastar;
- o tirante esticar;
- uma bolha de ar.

**Por que importa.** Com as temperaturas medidas no TCC, a conta de "volume rígido" (o que o Fluent v1 faz) dá **25 a 55 % mais pressão** do que foi medido. Incluindo o inchamento dos tubos (fórmula de Lamé), a diferença cai para 4 a 15 %.

**Para comparar com o poço.** No poço, os tubos são longos, e as fórmulas de tubo longo (Lamé, Halal–Mitchell) valem bem. A bancada é curta, com flanges e tirantes. Medindo quanto a bancada cede, dá para escrever a pressão em forma **adimensional**: "quanto da pressão de volume rígido aparece de verdade". Com isso, bancada e poço ficam comparáveis.

**Como vamos fazer (três jeitos, um confere o outro).**
1. **Fórmula** (Lamé), já pronta.
2. **Seu modelo 3D** com tirantes e pré-carga: aplicar 100 bar num anular de cada vez e ver quanto cada volume muda.
3. **Ensaio na bancada:** injetar volumes conhecidos com a bomba manual e ler as três pressões. Esse inclui tudo: ar, vedações, linhas.

**Sai no final:** uma tabela de "quanto cada anular cede por bar", que corrige a pressão no Python e permite comparar com o poço.

**A régua para comparar com o poço.** Π = pressão real / pressão de volume rígido. Na bancada, pela fórmula: Π ≈ 0,98 em A, 0,92 em B e 0,71 em C. O anular C perde mais porque o tubo de fora só tem ar em volta. O passo 04 faz a mesma conta para um trecho do poço; faltam os raios do poço.

**Pasta:** `casos/P2_complacencia` (01 fórmula, 02 ensaio, 03 seu 3D, 04 bancada × poço).

---

### Pergunta 3 — Dá para operar com segurança?

**Já apareceu nas contas à mão:**
- **Tirantes:** no fim do ensaio 6, a pressão empurra os flanges para fora com ~1 MN no total (cerca de 100 toneladas-força). Com 400 bar nos três anulares, ~1,6 MN. Isso é mais do que a pré-carga de 200 N·m segura, então a junta abre e os tirantes passam a levar a carga toda. Para saber se eles aguentam, falta saber quantos são e de que classe.
- **Revestimento 2:** se C estiver a 400 bar e B vazio, a fórmula de colapso da norma (API) dá colapso em ~205 bar. A norma é para tubo longo, e o tubo curto preso nas pontas aguenta mais, mas até conferir no 3D: **não pressurizar C com B vazio.**

**Como vamos fazer.** Contas à mão (prontas) → seu modelo 3D com os casos de carga → tabela de fatores de segurança.

**Pasta:** `casos/P3_seguranca`.

---

### Pergunta 4 — Como congela?

**O que a física diz (a confirmar no CFD):**
- **Frente, não o volume todo.** O gelo cresce como uma camada a partir da parede fria (o tubo central) para fora. Congelar tudo de uma vez só acontece se a água ficar "super-resfriada" abaixo de 0 °C e cristalizar de repente; o modelo do Fluent não mostra isso, mas o termopar mostraria um salto de temperatura.
- **Inversão em 4 °C.** A água é mais densa a ~4 °C. Acima disso, a água que esfria na parede fria fica mais pesada e desce. Abaixo, fica mais leve e **sobe**. Aparecem duas células girando em sentidos opostos, e o gelo cresce desigual em altura.
- **Pressão.** O gelo ocupa ~9 % mais volume que a água. No anular fechado, a pressão sobe, e com pressão maior a água só congela em temperatura mais baixa. O congelamento "se trava" sozinho. Pela curva do gelo, com a parede a −3 °C a pressão chegaria a ~376 bar, perto das válvulas de alívio (400 bar). **Isso é um ponto de projeto do ensaio.**

**O que o ensaio de congelamento já mostrou (ensaio 32).**
- **Anular A:** o gelo começou 2,7 h depois de ligar o frio, primeiro no termopar de baixo. A pressão ficou em ~0 bar por mais 1,7 h, provavelmente enquanto o gelo enchia o vazio deixado pela contração da água. Depois subiu até **278 bar**, sem chegar nas válvulas de alívio.
- **B e C** não congelaram: esfriaram e a pressão caiu até o vácuo.

**Como vamos fazer.** Primeiro o modelo como está (frente e inversão, sem pressão), também nas condições do ensaio 32. Depois acrescentar a pressão.

O modelo Python (ApbModels) já tem gelo, frente de Stefan e a pressão acoplada. O CFD serve para conferir as hipóteses dele: a frente é mesmo uma casca uniforme?

**Pasta:** `casos/P4_congelamento`.

---

### Pergunta 5 — Que propriedades entram, e quanto o fluido muda o APB?

**Em palavras simples.** Em volume rígido, a pressão sobe β/κ bar por grau:
- β é quanto o líquido dilata por grau;
- κ é quanto ele comprime por bar.

Na água, a 40 °C e 100 bar, β/κ ≈ 9 bar/K. Outro fluido, outro número, outro APB.

**O que entra hoje nos casos:**

| O quê | De onde vem |
|---|---|
| Água dos anulares | CoolProp (IAPWS-95), numa tabela de T e p |
| Ar dentro dos anulares | Gás ideal misturado à água, com massa fixa (não dissolve) |
| Tubo central | Etilenoglicol (CoolProp, 1 atm) |
| Ar em volta | Gás ideal |

O que falta:
- **A bancada usa etilenoglicol 5 % nos anulares**, e o Fluent usa água pura.
- **O WellboreProps não entra no Fluent.** Entra no modelo Python, pelo `wellbore.py`. E o WellboreProps 6.5 não tem glicol: os fluidos com glicol estão declarados, mas sem equações.

As tabelas que vocês geram com o `Generate_tables.py` (pasta `results\<fluido>`) entram direto nos scripts desta pergunta.

**Como vamos fazer.** Comparar β, κ e o APB de cada fluido (água, MEG 5 %, tabelas do WellboreProps). Depois gerar a tabela do fluido escolhido no formato que a UDF e o `pressao_por_fora.py` leem. O jeito mais simples de trocar o fluido é na pressão calculada por fora.

**Pasta:** `casos/P5_propriedades`.

---

## 3. O que fica só no Python

- Pressão com a complacência medida (Pergunta 2).
- Gás dissolvido: o "gás" de hoje no Python é uma bolha que nunca dissolve. Pelas contas, o ar dissolveria em horas.
- Propriedades de lamas e fluidos do WellboreProps (Pergunta 5 compara e prepara as tabelas).
- **`mechanics.py` atual conferido (13/12):** a deformação dos tubos bate exatamente com Lamé, e os limites da norma API usam as constantes certas. Os dois erros que eu tinha visto na versão antiga do projeto (28/09) já estão corrigidos. Para a bancada, falta só a opção de tensão plana (tubos que deslizam nas gaxetas).
- Sedimentação: começar por um modelo simples em Python e um ensaio de coluna; o Fluent só depois, se precisar.

---

## 4. Ordem e jeito de trabalhar

1. Testes curtos do Fluent: `P0/01` (o pacote roda?), `P1/01` (cavidade) e `P1/02` (tubo).
2. Em paralelo, sem ANSYS: `P3/01` (preencher nº e classe dos tirantes), `P2/01`, `P5/01` e a noite de resfriamento na bancada (`P1/06`).
3. Ensaios reais no Fluent: `P1/03` (ensaio 6, o mais curto) → `P1/04` → `P1/05`.
4. Congelamento: `P4/01` (curto) e `P4/02` (condições do ensaio 32, longo).
5. Quando o seu 3D chegar: `P2/03` e `P3/02`.

Como trabalhamos:
- cada caso tem um `TUTORIAL.md` com o passo a passo e o que me mandar;
- um caso por vez, você roda e confere;
- o Claude Code monta casos e faz as partes chatas (converter CSV, contas, extrair números);
- nada roda sem você.

---

## 5. Glossário

| Termo | O que é |
|---|---|
| **APB** | Aumento de pressão num anular fechado quando o líquido esquenta |
| **Anular** | Espaço em forma de anel entre dois tubos (A, B, C) |
| **Nusselt (Nu), h** | Quanto o fluido em movimento troca calor em relação à condução pura; h é o mesmo em W/m²K |
| **Convecção natural** | Movimento causado só pela diferença de densidade (quente sobe, frio desce) |
| **Boussinesq** | Jeito simplificado que o Fluent usa para o empuxo: densidade cai em linha reta com a temperatura, com uma inclinação só (β). Ver `P1/01` |
| **β (expansividade)** | Quanto o líquido dilata por grau. Na água muda muito: 2,1 × 10⁻⁴ a 20 °C e 6,4 × 10⁻⁴ 1/K a 80 °C |
| **Complacência** | Quanto o volume do anular aumenta por bar, porque o aço cede |
| **κ (compressibilidade)** | Quanto o líquido comprime por bar; na água ~4,5 × 10⁻¹⁰ 1/Pa |
| **Λ, Π** | Λ = complacência/κ (quanto o tubo cede perto do quanto a água comprime); Π = pressão real / pressão de volume rígido |
| **Lamé / Halal–Mitchell** | Fórmulas de quanto um tubo grosso incha com pressão dentro e fora |
| **UDF** | Pedaço de código em C que se acopla ao Fluent para fazer o que ele não faz sozinho (aqui: calcular a pressão do anular) |
| **Journal (.jou)** | Arquivo de comandos que o Fluent executa em sequência, no lugar de cliques |
| **Malha** | Divisão do domínio em células; mais fina perto das paredes, onde tudo acontece |
| **GCI** | Conta (Celik, 2008) que diz quanto o resultado ainda depende da malha |
| **Linha de base** | Primeira rodada, com o modelo como está, para medir o ganho de cada melhoria |
| **Caso de carga** | Combinação de pressões e temperaturas para checar tensões |
