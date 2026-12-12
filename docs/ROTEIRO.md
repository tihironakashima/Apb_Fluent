# Roteiro — ANSYS na bancada de APB

Versão 1 · 12/12/2026 · status de tudo aqui: **proposto** (nada rodado no ANSYS ainda).

## 0. Regra de ouro

Vai para o ANSYS só o que o modelo simplificado (Python) não consegue responder sozinho:

- distribuição local de calor e escoamento (entrada do tubo, células de convecção, frente de gelo);
- efeitos de geometria real que não são "tubo longo" (flanges, tirantes, extremidades);
- tensões e fatores de segurança.

Todo resto (pressão com Lamé/Halal–Mitchell, gás, propriedades de fluidos e lamas, comparação com o poço) fica no simplificado. **Cada pacote termina num número ou numa correlação que volta para o Python.** Se você parar depois de qualquer pacote, o que foi feito já é útil sozinho.

## 1. Mapa

| Pacote | Pergunta | Ferramenta | Entrega | Depende de | Tamanho |
|---|---|---|---|---|---|
| **B0** Base comum | O v1 roda? As condições são as dos ensaios? | Fluent 2D + scripts | caso v2 com malha refinada, condições medidas, empuxo β(T) | – | médio |
| **P3** Complacência | Quanto a bancada "cede" e como levar a pressão para o poço? | Python + APDL + 1 ensaio P–V | matriz de complacência; grupos adimensionais bancada × poço | – | pequeno/médio |
| **P4r** Segurança rápida | Tirantes, flanges, parafusos e tubos aguentam 400 bar? | Python/contas | tabela de margens | – | pequeno |
| **P1** Troca de calor | Nu interno, anulares, externo, perdas pelos flanges | Fluent 2D | correlações com a mesma definição do Python | B0 | grande |
| **P4** Segurança completa | Tensões com o perfil de T real e a P calculada | Fluent → pressão → Mechanical | fatores de segurança por caso de carga | P1, P3 | médio |
| **P2** Congelamento | Frente ou volume? Inversão em 4 °C? Que pressão aparece? | Fluent 2D | campos, tempos de bloqueio, P × tempo | B0 | médio/grande |
| **S** Simplificado | Lamas, gás, fluidos, similaridade | Python (ApbModels) | módulos e calibrações | P1, P3 | contínuo |
| Futuro | Sedimentação | 1D primeiro; Fluent depois | – | S | – |

Ordem sugerida: **B0 e P3/P4r em paralelo → P1 → P4 → P2.** P4r vem cedo porque, numa conta de ordem de grandeza, a força axial nos flanges no ensaio 6 já é de ~1 MN (ver P4r).

## 2. Convenções (valem para tudo)

- SI. Pressão **absoluta em Pa** dentro dos códigos; bar manométrico só em entrada/saída, com sufixo `_bar_g`.
- Temperatura em K dentro dos códigos; °C só em entrada/saída, com sufixo `_C`.
- Malha 2D axisimétrica: x axial **para baixo** (gravidade +x), y radial. `C_VOLUME` é por radiano; volume físico = 2π × soma.
- Fluxo de calor: no Fluent, `Wall Heat Flux` é positivo entrando na zona adjacente à face; todo script escreve a convenção usada no cabeçalho do CSV.
- Coeficientes de troca (h, Nu, k_ef) **sempre com a mesma definição do modelo Python** — temperatura de referência, área e comprimento característico escritos junto do número.
- Status de cada item: proposto → implementado → verificado (simulado/mock) → verificado (ANSYS) → validado (ensaio). Não pular etapas no texto.

## 3. Arquivos ANSYS: o que dá para gerar por script

| Arquivo | Formato | Gera por script? | Como fica verificado |
|---|---|---|---|
| UDF Fluent | `.c` | Sim | Fluent simulado (`tests/mock_fluent`) + compilar no Fluent 15 |
| Journal Fluent | `.jou` (TUI/Scheme) | Sim | Rodar no Fluent; ler o `.trn` |
| Malha 2D | `.msh` ASCII | Sim (gerador Python) | `tools/inspecionar_cas.py` + `mesh/check` no Fluent |
| Caso Fluent | `.cas` texto | Sim, editando um modelo salvo pela interface (como o v1 faz) | Script de conferência do `.cas` + abrir no Fluent |
| Perfis de contorno | CSV lido por UDF | Sim | Fluent simulado |
| Sessão CFD-Post | `.cse` | Sim | Rodar no CFD-Post |
| Geometria | `.js` do DesignModeler | Sim (já existe no v1) | Abrir no DM |
| Mechanical APDL | `.inp`/`.mac` | Sim; roda em lote | Caso de verificação com Lamé analítico |
| Projeto Workbench, `.agdb`, `.mechdb` | binário | **Não** | – |

Lote, para você ou o Claude Code rodarem na máquina com ANSYS (confirme as opções com `-help` na sua instalação):

```text
fluent 2ddp -g -i caso.jou          (no Windows, se abrir janela: -hidden -wait)
ANSYS150 -b -i modelo.inp -o modelo.out
```

Nada é "verificado (ANSYS)" até rodar aí. O Claude Code no VS Code roda na sua máquina: se você permitir, ele mesmo dispara rodadas curtas em lote e lê o `.trn`.

---

## B0 — Base comum (pré-requisito de P1, P2 e P4)

**Objetivo.** Ter um caso Fluent que roda os ensaios reais com malha e empuxo confiáveis.

**Passos**

1. **Teste de fumaça do v1** (60 s, produção, laminar, ambiente) no Fluent 15. Critérios: compila, inicializa, `apb_verificar` passa, CSV do monitor com P(0) = P0, sem divergência. Guardar o `.trn` em `fluent/rodadas/`.
2. **Condições medidas** (UDF `DEFINE_PROFILE` lendo um CSV por ensaio):
   - entrada: `Tin(t)` e vazão mássica `ṁ(t) = ρ(Tin)·Q(t)`;
   - ambiente: `Tamb(t)` (média sup/inf);
   - modo "contorno medido": T de flange sup/inf e da superfície externa de C (interpolada em x) como temperatura imposta;
   - T0, P0 e ar inicial **por anular** (Tabelas 9 e 12 do TCC em `dados/ensaios_tcc.csv`).
   - Um script converte o CSV do LabVIEW em `ensaios/condicoes/ensaio_XX.csv` e detecta o início do transiente pelo salto de vazão.
3. **Malha v2** por gerador Python (`fluent/malha/gerar_malha.py`), mesmos nomes de zona do v1:
   - anulares: 1ª célula ≤ 0,1 mm nas paredes, crescimento ≤ 1,15, ≥ 40 células radiais; axial ~2 mm com refino nas tampas;
   - tubo: porta com ≥ 12 células radiais; furo com 1ª célula ~0,1 mm; refino axial (~0,5 mm) nos 30 mm abaixo da entrada;
   - ar: 1ª célula 0,5 mm junto da manta e dos flanges;
   - variante **sem ar** (fronteira na manta e nos flanges) para o modo contorno medido;
   - três níveis (razão de refino ~1,4) para estudo de independência.
4. **Empuxo com β(T)**: densidade constante na continuidade e fonte de momento `S_x = (ρ(T) − ρ_ref)·g_x` por UDF nos líquidos — o mesmo truque que o `gelo_x` do v1 já usa. Desligar Boussinesq nesses materiais. Corrige o erro de até ~2× no empuxo (R5).
5. **Modelo do caso v2** salvo pela interface uma vez, seguindo uma lista de conferência; o gerador edita esse modelo como o v1 faz. Um script lê o `.cas` e confere gravidade, modelos, materiais, tipos de contorno e hooks.

**Verificação (antes de usar para calibrar)**
- Cavidade quadrada diferencialmente aquecida, Ra = 10⁶, 2D plano, com a fonte de empuxo da UDF: Nu médio ≈ 8,80 (de Vahl Davis, 1983).
- Tubo com g = 0, parede a T constante: Nu → 3,66 desenvolvido.
- Independência de malha (GCI, Celik et al., 2008) e de passo de tempo em ensaio 6, primeiros 30 min, para: fluxo na parede interna, T média de A, P de A.

**Pronto quando**: GCI < 5 % nessas grandezas, as duas verificações passam, e o ensaio 6 completo roda numa noite.

> **Pedido para o Claude Code (B0)**
> Objetivo: caso v2 com condições medidas, malha refinada e empuxo β(T). Arquivos prováveis: `fluent/malha/gerar_malha.py`, `fluent/udf/*.c.in`, `fluent/preparar/`, `tools/ler_labview.py`, `tools/verificar_cas.py`. Equações: S_x = (ρ(T,p0) − ρ_ref)·g_x [N/m³]; ṁ = ρ(Tin)·Q. Unidades SI, K, Pa abs. Critério: `tests/mock_fluent/rodar_mock.py` passa para v1 e v2; malha gerada confere volumes do v1 em 1e-6 e tem refino pedido; UDF compila em C89. Rotina: `/testar-componente`.

---

## P3 — Complacência da bancada e adimensionalização para o poço

**Pergunta.** Quanto o volume de cada anular muda com as pressões (dos três anulares e do tubo) e com a temperatura do aço? Com isso, como comparar a pressão da bancada com a de um poço, onde os tubos são longos (Lamé/Halal–Mitchell valem bem)?

**Formulação (linearizada, por anular i).**

$$\kappa_i\,\Delta p_i + \sum_j C_{ij}\,\Delta p_j = \beta_i\,\Delta T_i - \sum_k D_{ik}\,\Delta T_{s,k} - (\text{termo de gás})$$

- κ, β: compressibilidade isotérmica e expansividade do fluido [1/Pa, 1/K];
- C_ij = (1/V_i) ∂V_i/∂p_j: complacência [1/Pa] (j inclui o tubo interno);
- D_ik = −(1/V_i) ∂V_i/∂T_s,k: dilatação térmica do aço do tubo k [1/K].

Em forma matricial: (K_f + C) Δp = B ΔT. Pressão adimensional e grupos de semelhança:

$$\Delta p_i^* = \frac{\kappa_i\,\Delta p_i}{\beta_i\,\Delta T_i},\qquad \Lambda_{ij} = \frac{C_{ij}}{\kappa_i},\qquad \Theta_{ik} = \frac{D_{ik}}{\beta_i},\qquad \Gamma_i = \frac{\alpha_{0,i}}{\kappa_i\,p_{0,i}}$$

Bancada e trecho de poço têm resposta de pressão semelhante quando Λ, Θ e Γ são parecidos. Estimativa já feita (Lamé, estado plano de tensões): Λ_AA = 0,29; Λ_BB = 0,57; Λ_CC = 0,78. Para o poço, Λ sai de Halal–Mitchell (`mechanics.apb_ann_coef`) na profundidade equivalente que o TCC escolheu pelo critério térmico. Com isso:
- em primeira ordem (só diagonal), Δp_poço ≈ Δp_bancada × (β_poço/β_banc) × (1 + Λ_ii,banc)/(1 + Λ_ii,poço), para o mesmo ΔT;
- com a matriz cheia, resolve-se o sistema 3×3 dos dois lados.

**Três jeitos de obter C e D (fazer os três — um checa o outro)**
1. **Analítico (Python):** Lamé em estado plano de tensões (tubos deslizando nas gaxetas) e Halal–Mitchell (deformação plana, tubo longo). Os dois limitam a resposta.
2. **APDL 2D axisimétrico** (`estrutural/apdl/complacencia.inp`): tubos + flanges + alojamentos das vedações (simplificados) + tirantes como mola equivalente n·E·A/L. Contato tubo–flange sem atrito (as gaxetas K20-R/S20-R são de êmbolo e haste, permitem deslizar). Carga unitária em cada anular → ΔV pela integração dos deslocamentos nas superfícies molhadas → coluna de C. ΔT unitário em cada tubo → D.
3. **Ensaio P–V isotérmico na bancada:** bomba manual com volume por curso conhecido (ou pesar o reservatório). Injetar incrementos em A, ler P_A, P_B, P_C. Repetir em B e C, em 2–3 níveis de pressão, e repetir depois de 2–4 h parado. Mede κ + C **reais**, com ar, linhas, manômetros e vedações; a repetição mostra dissolução de gás. Você já simulou esse cenário no notebook de pressurização sequencial.

**Verificação.** APDL só com tubos (sem flanges, extremidades livres) reproduz Lamé em ≤ 1 %.

**Pronto quando**: C e D pelos três caminhos numa tabela, e diferença explicada; função Python que recebe C, D e devolve Δp; tabela de Λ, Θ, Γ da bancada × poço.

> **Pedido para o Claude Code (P3)**
> Objetivo: matriz de complacência e grupos adimensionais. Arquivos prováveis: `estrutural/complacencia.py` (Lamé tensão plana, Halal–Mitchell deformação plana, mesma assinatura), `estrutural/apdl/complacencia.inp`, `estrutural/apdl/verificacao_lame.inp`, `estrutural/ler_resultado_apdl.py`, `tools/analisar_ensaio_pv.py`. Equações acima. Unidades: Pa, m³, K. Critério: Python reproduz Lamé analítico em 1e-10; o pós do APDL integra ΔV e devolve C; verificação APDL × Lamé ≤ 1 % (essa última só depois de você rodar o APDL). Rotina: `/testar-componente`, depois `/revisar-modelo`.

---

## P4r — Segurança rápida (contas, sem ANSYS)

**Por quê.** Força axial que a pressão dos anulares faz nos flanges (área de fluido × pressão; estimativa):

| Caso | Força axial total |
|---|---|
| Ensaio 6 (A 366, B 279, C 194 bar) | ≈ 0,98 MN |
| 400 bar nos três (ajuste das válvulas de alívio) | ≈ 1,64 MN |

Com tirantes M20 (área resistente 245 mm²), isso dá de ~420 a ~840 MPa por tirante a 400 bar, conforme sejam 16 ou 8. A pré-carga de 200 N·m é ~50 kN por tirante (fator de aperto 0,2). **Precisa do número e da classe dos tirantes** e do modelo do Sucaria (2025) para fechar.

**Checagens**
1. Tirantes: carga externa × pré-carga × separação da junta (diagrama de junta parafusada).
2. Flange como placa (Roark) sob a pressão dos anulares.
3. Chapas de retenção das vedações e parafusos M5.
4. Tubos e revestimentos: ruptura e colapso por pressão diferencial com `Norm_pressure` (API 5C3) — inclui o pico transitório Δp_AB ≈ 123 bar do ensaio 6.
5. Vedações (gaxetas 700 bar, O-rings 600 bar) e conexões 1/4" NPT.

**Pronto quando**: tabela "elemento × carga × margem" para os casos de carga da P4, com as hipóteses escritas.

> **Pedido para o Claude Code (P4r)**
> Objetivo: verificação analítica de segurança. Arquivos prováveis: `estrutural/seguranca_rapida.py`, `docs/seguranca_rapida.md`. Equações: força axial Σ A_i p_i; junta parafusada (VDI 2230 simplificado); placa circular (Roark); `Norm_pressure`. Unidades: N, Pa, m. Critério: cada número com hipótese e fonte; casos de carga da P4. Rotina: `/revisar-modelo`.

---

## P1 — Troca de calor (Nusselts)

**O que se quer ver**
- **Tubo interno:** como entra o jato pela porta de 6 mm (Re ≈ 1.900 na injeção a 0,6 L/min; 3.400–8.800 na produção); a "fonte" quente descendo na produção (penetração estimada 0,15–0,27 m num tubo de 0,30 m); o jato frio mergulhando na injeção; recirculações; h local ao longo do tubo. É convecção mista dominada por empuxo (Ri 14–44 no início).
- **Anulares A, B, C:** células de convecção natural; k_ef/k com a razão de aspecto real (H/d = 14; 9,6; 8,6) e as tampas.
- **Externo:** convecção natural + radiação da manta (ε ≈ 0,9) e dos flanges; aberto × enclausurado × enclausurado com exaustão.
- **Flanges:** quanto calor vai para os flanges (maior capacidade térmica do modelo) e qual resistência de contato tubo–flange reproduz os termopares de flange.

**Como (dois modos, para não misturar erros)**
1. **Contorno medido** (sem ar): T de flanges e da superfície externa de C impostas. Isola tubo interno, anulares e flanges da incerteza externa. Rodar ensaios 1 (50 °C/0,6), 6 (80 °C/1,2) e 9 (injeção/1,2); depois os outros seis se der tempo.
2. **Completo** (com ar e radiação): para o externo. Aberto e enclausurado sem exaustão cabem no 2D axisimétrico com radiação (S2S ou parede mista h, T∞, ε). **Exaustão** não é axisimétrica: medir na bancada (abaixo) e, só se precisar, um 3D só do ar.

**Ensaio de perda externa (barato, vale mais que CFD aqui):** bancada cheia, sem vazão, manta a potência fixa (ex.: 100 e 200 W medidos com wattímetro) até regime permanente, nas três configurações. UA = P/(T_sup − T_amb) por configuração, e o resfriamento livre depois de desligar dá a constante de tempo.

**Turbulência na entrada:** comparar laminar (malha fina), SST e Transition SST no ensaio 6. Escolher pelo erro em Tout e em T_A contra o ensaio. Confirmar que a porta de entrada é centrada; se não for, o 2D axisimétrico não representa a entrada, e um 3D só do tubo vira verificação.

**Definições (iguais às do Python; conferir no ApbModels atual antes de extrair)**
- Interno: h_i = Q_wi / [A_wi (T_ref − T_wi)], com T_ref = a mesma temperatura do nó do tubo no Python (o `boundaries.py` diz "lumped core temperature").
- Anulares: k_ef/k = Q ln(r_o/r_i) / (2π L k ΔT_paredes), em janelas quase estacionárias, com Ra no gap como em `annular.py`.
- Externo: h_conv e h_rad separados, referência T_amb (não a média do ar da cavidade).

**Saídas**: CSV com séries temporais de Q, T, Re, Ra, Ri, h, Nu por ensaio; ajuste dos coeficientes do Python (`internal_forced`, `internal_natural`, Zhou, Teertstra + radiação), feito como calibração modelo × CFD sobre as séries de tempo, não ponto a ponto.

**Pronto quando**: CFD × termopares com RMSE ≤ ~0,5–1 °C na produção e ≤ ~1,5 °C na injeção (referência: incerteza ±0,5 °C e repetibilidade do TCC, Tabela 8); Python com os coeficientes novos reproduz o CFD no modo contorno medido.

> **Pedido para o Claude Code (P1)**
> Objetivo: extrair h/Nu/k_ef do CFD com as definições do Python e recalibrar. Arquivos prováveis: `fluent/pos/extrair_troca.cse`, `fluent/pos/analisar_troca.py` (substitui o `analisar.py` do v1), `fluent/journals/p1_*.jou`, `docs/definicoes_troca.md`. Equações acima. Unidades: W, m², K. Critério: definições batem com o código do ApbModels (citar arquivo e linha); script roda com um CSV sintético conhecido e recupera h imposto em 1 %. Rotina: `/testar-componente`, depois `/revisar-modelo`.

---

## P4 — Segurança completa (perfil de T → pressão → tensões)

**Cadeia**
1. Perfil de temperatura: rodadas da P1 (ou do simplificado, se bastar).
2. Pressão: UDF com complacência (ou Python offline com C e D da P3, usando as médias de T do Fluent). As duas devem dar o mesmo número.
3. Mechanical APDL 2D axisimétrico (o mesmo modelo da P3): temperaturas do Fluent exportadas em ASCII e interpoladas nos nós; pressões nas superfícies molhadas; pré-carga dos tirantes.
4. Tensões de von Mises e lineares (membrana + flexão) nos tubos, flanges, tirantes e chapas; comparar com o limite do material e a margem que vocês adotarem (sugestão: análise por projeto, ASME VIII-2 parte 5; decidir com o responsável pela segurança do laboratório).

**Casos de carga mínimos**
- LC1: 400 bar em A, B e C.
- LC2: 400 bar em A, B = C = 0 (máximo diferencial no revestimento 1).
- LC3: 400 bar em C, B = 0.
- LC4: pico de Δp_AB do ensaio 6 + gradiente térmico do mesmo instante.
- LC5: fim da injeção (resfriamento, pressões baixas, tubos frios).
- LC6: congelamento até a válvula de alívio (vem da P2).

**Pronto quando**: tabela de fatores de segurança por elemento e caso, com a figura do ponto crítico; comparação com o Sucaria (2025).

> **Pedido para o Claude Code (P4)**
> Objetivo: cadeia Fluent → pressão → APDL automatizada. Arquivos prováveis: `fluent/journals/exportar_temperaturas.jou`, `estrutural/apdl/tensoes.inp`, `estrutural/mapear_temperaturas.py`, `estrutural/casos_de_carga.json`. Unidades: Pa, K, m. Critério: um caso sintético com T uniforme e p conhecida reproduz Lamé nos tubos em 1 %; mapeamento de T conserva a média por zona em 0,1 K. Rotina: `/testar-componente`, `/revisar-modelo`.

---

## P2 — Congelamento

**O que esperar da física (hipóteses a confirmar no CFD e no ensaio)**
- **Frente, não volume.** Com resfriamento pela parede do tubo, o gelo cresce como camada a partir da parede fria (problema de Stefan). Congelar "no todo" só acontece se a água super-resfriar e nuclear de repente; o modelo de calor latente aparente do Fluent supõe equilíbrio e **não** captura isso. No ensaio, super-resfriamento aparece como patamar a 0 °C precedido de um salto de temperatura (recalescência).
- **Inversão em ~4 °C.** Acima de ~4 °C, a água junto à parede fria fica mais densa e desce; abaixo, fica mais leve e sobe. Aparecem duas células em sentidos opostos, separadas pela isoterma de densidade máxima, e o gelo cresce de forma desigual em altura. A UDF do v1 já usa densidade com máximo em ~4 °C (polinômio UNESCO). A temperatura de densidade máxima cai com a pressão (da ordem de 2 °C a cada 100 bar) e com o etilenoglicol — o v1 usa água pura a 1 atm.
- **Pressão.** O gelo ocupa ~9 % a mais; anular fechado → a pressão sobe → a temperatura de fusão cai → o congelamento se autolimita em p_fusão(T_parede). Curva do gelo Ih (IAPWS R14-08): −1 °C ↔ 132 bar; −2 °C ↔ 257 bar; −3 °C ↔ 376 bar; −5 °C ↔ 600 bar. **Com a válvula de alívio a 400 bar, parede abaixo de ~−3 °C abre a válvula.** Isso alimenta a P4 (LC6) e o projeto do ensaio.
- **Etilenoglicol 5 %:** congela numa faixa (a fase líquida concentra glicol), com início abaixo de 0 °C. Água pura é aproximação.

**Passos**
1. Verificação: benchmark de congelamento de água com inversão de densidade em cavidade (Kowalewski & Rebow, 1999), 2D plano, com as UDFs de gelo.
2. Rodar o modo congelamento do v1 na malha v2: frente, células, tempo até bloquear cada anular.
3. Pressão pós-processada (sem realimentação) com densidade do gelo (IAPWS R10-06): mostra quão rápido a pressão subiria.
4. Se passar de ~50 bar (vai passar), realimentar: T de fusão dependente de p na fração líquida e no calor latente. Decisão de implementação (cp aparente por UDF × fonte de entalpia, Voller & Swaminathan, 1991) registrada em `docs/decisoes.md`.

**Pronto quando**: benchmark reproduzido; espessura de gelo × tempo e P × tempo para o caso de projeto; recomendação de operação (temperatura mínima com alívio a 400 bar, ou anular aberto para acumulador).

> **Pedido para o Claude Code (P2)**
> Objetivo: congelamento com pressão. Arquivos prováveis: `fluent/udf/gelo_*.c.in`, `fluent/udf/pressao_gelo.c.in`, `dados/propriedades/gelo_ih.csv`, `fluent/verificacao/kowalewski/`. Equações: v = f·v_água(T,p) + (1−f)·v_gelo(T,p); Σ V_q/v_q = m_0; T_fusão(p) pela IAPWS R14-08. Unidades: K, Pa, kg/m³. Critério: Fluent simulado com anular rígido e parede uniforme a −3 °C converge para p ≈ 376 bar; f entre 0 e 1; sem gelo, reproduz a UDF de pressão. Rotina: `/testar-componente`.

---

## S — O que fica no simplificado (Python)

- Pressão com C e D da P3: o `mechanics.py` já tem Halal–Mitchell; falta aceitar matriz C/D externa e a opção de tensão plana para a bancada.
- **Gás:** o `Dissolved_gas` atual é gás livre de massa constante. Acrescentar solubilidade (Henry) e taxa de dissolução; calibrar com o ensaio P–V repetido.
- **Fluidos e lamas:** PVT (ρ(T,p), cp, k) pelo WellboreProps ou tabelas; reologia entra só no Nu dos anulares. Lamas com tensão limite tendem a suprimir a convecção: usar Nu = 1 (condução) como limite inferior e um critério de início de convecção. CFD de lama (Fluent tem Herschel–Bulkley) só se um caso específico exigir.
- Etilenoglicol 5 % nos anulares (o v1 e o Python usam água).
- Radiação no contorno externo; correlações calibradas da P1.
- Similaridade bancada × poço com Λ, Θ, Γ da P3.

## Futuro — Sedimentação

Dá para fazer no Fluent (modelo de mistura com velocidade de escorregamento, ou euleriano granular, com fluido Herschel–Bulkley), mas o difícil não é o software: é reologia (gel, sedimentação impedida), escalas de horas a dias e difusão numérica da interface. Caminho sensato:
1. Modelo 1D de sedimentação impedida (Richardson–Zaki/Kynch, com critério de gel que segura a partícula) no simplificado.
2. Ensaio de coluna estática com a lama (densidade no topo e no fundo ao longo do tempo).
3. Só então 2–3 casos no Fluent para ver convecção térmica × sedimentação. Inclinado ou com rotação da bancada vira 3D.

## 4. Dados da bancada que faltam (levantar antes de cada pacote)

| Dado | Usado em |
|---|---|
| Posição (centrada?) e diâmetro da porta de entrada/saída do tubo | B0, P1 |
| Profundidade de inserção dos termopares dos anulares | P1 |
| Número, classe e comprimento livre dos tirantes; pré-carga real | P3, P4r, P4 |
| Desenho dos alojamentos das vedações, chapas de retenção e parafusos M5 | P3, P4 |
| Volume das linhas, válvulas, manômetros ligados a cada anular | P3 |
| Volume por curso da bomba manual | P3 |
| Dimensões do enclausuramento, aberturas e vazão do ventilador | P1 |
| Emissividade da manta, flanges e policarbonato (ou adotar com faixa) | P1 |
| Potência real da manta (wattímetro) | P1 |
| Preparo do fluido: desgaseificado ou não; composição exata | P3, S |
| Modelo e relatório do Sucaria (2025) | P4r, P4 |

## 5. Referências

- Celik, I. B. et al. (2008). Procedure for estimation and reporting of uncertainty due to discretization in CFD applications. *J. Fluids Eng.* 130, 078001.
- de Vahl Davis, G. (1983). Natural convection of air in a square cavity: a bench mark numerical solution. *Int. J. Numer. Methods Fluids* 3, 249–264.
- Halal, A. S.; Mitchell, R. F. (1994). Casing design for trapped annular pressure buildup. *SPE Drilling & Completion* 9(2).
- IAPWS R14-08(2011): pressão ao longo das curvas de fusão e sublimação. IAPWS R10-06(2009): equação de estado do gelo Ih.
- Kowalewski, T. A.; Rebow, M. (1999). Freezing of water in a differentially heated cubic cavity. *Int. J. Comput. Fluid Dyn.* 11, 193–210.
- Sander, R. (2023). Compilation of Henry's law constants (version 5.0.0) for water as solvent. *Atmos. Chem. Phys.* 23, 10901–12440.
- Turner, J. S. (1966). Jets and plumes with negative or reversing buoyancy. *J. Fluid Mech.* 26, 779–792.
- Voller, V. R.; Swaminathan, C. R. (1991). General source-based method for solidification phase change. *Numer. Heat Transfer B* 19, 175–189.
- TCC de Iran Wehrmeister Lemos (bancada, Tabelas 2 e 9–14); revisão do v1 em `docs/revisao_v1.md`.
