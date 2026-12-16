# Roteiro técnico — ANSYS na bancada de APB

(Versão explicada, em linguagem direta: `docs/ROTEIRO.md`.)

Versão 3 · 13/12/2026 · nada rodado no ANSYS ainda. Rótulos renumerados para casar com as pastas de `casos/` (antes: B0→P0, P3→P2, P4r→P3r, P4→P3, P2→P4; P5 é nova). **Os casos prontos para rodar estão em `casos/` (comece por `casos/LEIA_PRIMEIRO.md`).**

## 0. Regra de ouro

Vai para o ANSYS só o que o modelo simplificado (Python) não consegue responder sozinho:

- distribuição local de calor e escoamento (entrada do tubo, células de convecção, frente de gelo);
- efeitos de geometria real que não são "tubo longo" (flanges, tirantes, extremidades);
- tensões e fatores de segurança.

Todo resto (pressão com Lamé/Halal–Mitchell, gás, propriedades de fluidos e lamas, comparação com o poço) fica no simplificado. **Cada pacote termina num número ou numa correlação que volta para o Python.** Se você parar depois de qualquer pacote, o que foi feito já é útil sozinho.

### Modo de trabalho

- **Simples primeiro.** Cada pacote começa pela versão mais simples que responde à pergunta. Só se complica se o resultado simples não bastar, e a decisão vai para `docs/decisoes.md`.
- **Automatizar só o tedioso:**
  - converter os CSVs do LabVIEW em condições de contorno e gráficos de comparação;
  - gerar tabelas de propriedades (água, MEG, gelo, WellboreProps) no formato que a UDF lê;
  - montar casos (caso Fluent, UDF, journal), **um caso por pedido**;
  - extrair h/Nu e ΔV de exportações de resultado;
  - contas analíticas (Lamé, margens) e o teste das UDFs no Fluent simulado.
- **Você faz e confere:**
  - confere cada caso montado (lista de conferência) antes de rodar;
  - faz ou refina a malha;
  - mantém e roda o seu modelo 3D estrutural;
  - roda as simulações e olha os campos.
- **Sem rodadas automáticas em série.** Nada de script que gera e roda vários casos de uma vez. Cada caso é montado, conferido, rodado e analisado antes do próximo. Um journal prepara ou roda **um** caso.
- **Nada roda no ANSYS sem você.** O Claude Code prepara arquivos, lê `.trn`, CSVs e `ds.dat`, e aponta o que não bate.

## 1. Mapa

Casos já montados (`casos/`, uma pasta por pergunta, um passo por subpasta):

| Rótulo | Pasta | Passos |
|---|---|---|
| P0 | `P0_preparacao` | 01 fumaça do v1 |
| P1 | `P1_troca_de_calor` | 01 cavidade · 02 tubo · 03–05 linhas de base (ensaios 6, 1, 9) · 06 perda externa na bancada · 07 malha v2 |
| P2 | `P2_complacencia` | 01 Lamé com os ensaios · 02 ensaio P–V · 03 seu 3D · 04 bancada × poço |
| P3r, P3 | `P3_seguranca` | 01 contas rápidas (P3r) · 02 tensões no 3D (P3) |
| P4 | `P4_congelamento` | 01 linha de base |
| P5 | `P5_propriedades` | 01 comparar fluidos · 02 tabela para a pressão |


| Pacote | Pergunta | Ferramenta | Entrega | Depende de | Tamanho |
|---|---|---|---|---|---|
| **P0** Base comum | O v1 roda? As condições são as dos ensaios? | Fluent 2D + scripts | caso v2 com malha refinada, condições medidas, empuxo β(T) | – | médio |
| **P2** Complacência | Quanto a bancada "cede" e como levar a pressão para o poço? | Python + seu modelo 3D + 1 ensaio P–V | matriz de complacência; grupos adimensionais bancada × poço | – | pequeno/médio |
| **P3r** Segurança rápida | Tirantes, flanges, parafusos e tubos aguentam 400 bar? | Python/contas | tabela de margens | – | pequeno |
| **P1** Troca de calor | Nu interno, anulares, externo, perdas pelos flanges | Fluent 2D | correlações com a mesma definição do Python | P0 | grande |
| **P3** Segurança completa | Tensões com o perfil de T real e a P calculada | Fluent → pressão → seu modelo 3D | fatores de segurança por caso de carga | P1, P2 | médio |
| **P4** Congelamento | Frente ou volume? Inversão em 4 °C? Que pressão aparece? | Fluent 2D | campos, tempos de bloqueio, P × tempo | P0 | médio/grande |
| **P5** Propriedades | O que entra hoje? Quanto o fluido muda o APB? | Python (CoolProp, WellboreProps) | β, κ, β/κ por fluido; tabela no formato da UDF | – | pequeno |
| **S** Simplificado | Lamas, gás, fluidos, similaridade | Python (ApbModels) | módulos e calibrações | P1, P2 | contínuo |
| Futuro | Sedimentação | 1D primeiro; Fluent depois | – | S | – |

Ordem sugerida: **P0 e P2/P3r/P5 em paralelo → P1 → P3 → P4.** P3r vem cedo porque, numa conta de ordem de grandeza, a força axial nos flanges no ensaio 6 já é de ~1 MN (ver P3r).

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
| Mechanical APDL | `.inp`/`.mac` | Sim; roda sem interface | Caso de verificação com Lamé analítico |
| Projeto Workbench, `.agdb`, `.mechdb` | binário | **Não** | – |

Modo sem interface, **um caso por comando**, para você ou o Claude Code rodarem na máquina com ANSYS (confirme as opções com `-help` na sua instalação):

```text
fluent 2ddp -g -i caso.jou          (no Windows, se abrir janela: -hidden -wait)
ANSYS150 -b -i modelo.inp -o modelo.out
```

Nada é "verificado (ANSYS)" até rodar aí. O Claude Code no VS Code roda na sua máquina: se você permitir, ele mesmo dispara **uma** rodada curta e lê o `.trn`. Nunca várias em sequência.

---

## P0 — Preparação e base comum (pré-requisito de P1, P3 e P4)

**Objetivo.** Ter um caso Fluent que roda os ensaios reais com malha e empuxo confiáveis.

**Passos**

1. **Teste de fumaça do v1** (60 s, produção, laminar, ambiente) no Fluent 15. Critérios: compila, inicializa, `apb_verificar` passa, CSV do monitor com P(0) = P0, sem divergência. Guardar o `.trn` na pasta do caso (`casos/P0_preparacao/01_fumaca_v1`).
2. **Condições medidas** (UDF `DEFINE_PROFILE` lendo um CSV por ensaio):
   - entrada: `Tin(t)` e vazão mássica `ṁ(t) = ρ(Tin)·Q(t)`;
   - ambiente: `Tamb(t)` (média sup/inf);
   - modo "contorno medido": T de flange sup/inf e da superfície externa de C (interpolada em x) como temperatura imposta;
   - T0, P0 e ar inicial **por anular** (Tabelas 9 e 12 do TCC em `dados/ensaios_tcc.csv`).
   - *Feito (13–14/12):* `tools/ler_labview.py` lê os CSVs (decimal `.`, metadados separados por CR); `tools/extrair_ensaio.py` recorta a janela e reamostra; `dados/mapa_tcc.csv` dá arquivo e instante inicial de cada ensaio do TCC (achado pelos estados iniciais; ΔT e ΔP no fim da janela batem com as Tabelas 11 e 14 em 0,05 °C e 0,3 bar). Falta a UDF de perfil que lê essas séries.
   - Cuidados (ver `dados/README.md`): o transdutor de cima lê 0,7–1,7 bar menos que o de baixo (offset); o ambiente tem ~8 °C de estratificação entre os dois termopares.
3. **Malha v2**, feita por você no ANSYS Meshing (ou refinando a atual) com os mesmos nomes de zona do v1. `tools/inspecionar_cas.py` confere se os requisitos abaixo foram atendidos. Um gerador Python (`tools/gerar_malha.py`) só vale a pena se for preciso refazer a malha muitas vezes. Requisitos:
   - anulares: 1ª célula ≤ 0,1 mm nas paredes, crescimento ≤ 1,15, ≥ 40 células radiais; axial ~2 mm com refino nas tampas;
   - tubo: porta com ≥ 12 células radiais; furo com 1ª célula ~0,1 mm; refino axial (~0,5 mm) nos 30 mm abaixo da entrada;
   - ar: 1ª célula 0,5 mm junto da manta e dos flanges;
   - variante **sem ar** (fronteira na manta e nos flanges) para o modo contorno medido;
   - três níveis (razão de refino ~1,4) para estudo de independência.
4. **Empuxo com β(T) — decidir pela comparação.** Rodar um ensaio (o 6, que tem a maior faixa de temperatura) com o Boussinesq nativo e com a fonte de momento por UDF `S_x = (ρ(T) − ρ_ref)·g_x` (densidade constante na continuidade, como o `gelo_x` do v1). Só adotar a UDF se a diferença nas temperaturas dos anulares for relevante perto do erro contra os termopares (R5). A cavidade (`P1/01`) verifica primeiro o nativo (Parte A) e, se for o caso, a UDF (Parte B).
5. **Modelo do caso v2** salvo pela interface uma vez, seguindo uma lista de conferência; o gerador edita esse modelo como o v1 faz. Um script lê o `.cas` e confere gravidade, modelos, materiais, tipos de contorno e hooks.

**Verificação (antes de usar para calibrar)**
- Cavidade quadrada diferencialmente aquecida, Ra = 10⁶, 2D plano: Nu médio ≈ 8,80 (de Vahl Davis, 1983), primeiro com o Boussinesq nativo e, se a UDF for adotada, com a fonte de empuxo (mesmo resultado).
- Tubo com g = 0, parede a T constante: Nu → 3,66 desenvolvido.
- Independência de malha (GCI, Celik et al., 2008) e de passo de tempo em ensaio 6, primeiros 30 min, para: fluxo na parede interna, T média de A, P de A.

**Pronto quando**: GCI < 5 % nessas grandezas, as duas verificações passam, e o ensaio 6 completo roda numa noite.

> **Pedido para o Claude Code (P0)**
> Objetivo: caso v2 com condições medidas, malha refinada e empuxo β(T). Arquivos prováveis: `tools/gerar_malha.py`, UDFs dos casos em `casos/<pergunta>/<passo>/`, `legacy/APB_Desacoplado/preparar.py` (base), `tools/ler_labview.py`, `tools/verificar_cas.py`. Equações: S_x = (ρ(T,p0) − ρ_ref)·g_x [N/m³]; ṁ = ρ(Tin)·Q. Unidades SI, K, Pa abs. Critério: `tests/mock_fluent/rodar_mock.py` passa para v1 e v2; malha gerada confere volumes do v1 em 1e-6 e tem refino pedido; UDF compila em C89. Rotina: `/testar-componente`.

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
> Objetivo: extrair h/Nu/k_ef do CFD com as definições do Python e recalibrar. Arquivos prováveis: `casos/P1_troca_de_calor/extrair_troca.cse`, `casos/P1_troca_de_calor/analisar_troca.py` (substitui o `analisar.py` do v1), journals na pasta de cada passo, `docs/definicoes_troca.md`. Equações acima. Unidades: W, m², K. Critério: definições batem com o código do ApbModels (citar arquivo e linha); script roda com um CSV sintético conhecido e recupera h imposto em 1 %. Rotina: `/testar-componente`, depois `/revisar-modelo`.

---

## P2 — Complacência da bancada e adimensionalização para o poço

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
2. **Seu modelo 3D no Mechanical** (com tirantes e pré-carga). Pressão de 100 bar só no anular A, as outras pressões a 0 e a pré-carga mantida → exportar os deslocamentos das faces molhadas de cada anular (seleções nomeadas, texto) → um script integra ΔV → coluna A de C. Repetir para B, C e o tubo interno. ΔT uniforme num tubo de cada vez → D. Contato tubo–flange: conferir se está sem atrito (as gaxetas K20-R/S20-R são de êmbolo e haste e deixam deslizar) ou colado; rodar os dois se houver dúvida, porque isso muda C. Se o 3D for pesado, um 2D axisimétrico simples (tirantes como mola equivalente n·E·A/L) serve.
3. **Ensaio P–V isotérmico na bancada:** bomba manual com volume por curso conhecido (ou pesar o reservatório). Injetar incrementos em A, ler P_A, P_B, P_C. Repetir em B e C, em 2–3 níveis de pressão, e repetir depois de 2–4 h parado. Mede κ + C **reais**, com ar, linhas, manômetros e vedações; a repetição mostra dissolução de gás. Você já simulou esse cenário no notebook de pressurização sequencial.

**Verificação.** O mesmo modelo só com os tubos (sem flanges, extremidades livres) reproduz Lamé em ≤ 1 %.

**Pronto quando**: C e D pelos três caminhos numa tabela, e diferença explicada; função Python que recebe C, D e devolve Δp; tabela de Λ, Θ, Γ da bancada × poço.

> **Pedido para o Claude Code (P2)**
> Objetivo: matriz de complacência e grupos adimensionais. Arquivos prováveis: `casos/P2_complacencia/04_bancada_x_poco/comparar_bancada_poco.py` (já existe: Lamé em tensão e deformação plana), `casos/P2_complacencia/03_modelo_3D/integrar_dV.py` (já existe; lê os deslocamentos exportados do Mechanical e integra ΔV por anular), `casos/P2_complacencia/02_ensaio_PV_bancada/analisar_pv.py` (já existe). Equações acima; ΔV = ∮ u·n dA sobre as faces molhadas. Unidades: Pa, m³, K. Critério: Python reproduz Lamé analítico em 1e-10; `integrar_dV.py` recupera o ΔV exato de um campo de deslocamento sintético (cilindro com u_r imposto) em 1e-6; comparação 3D × Lamé só depois de você exportar os resultados. Rotina: `/testar-componente`, depois `/revisar-modelo`.

---

## P3r — Segurança rápida (contas, sem ANSYS)

**Por quê.** Força axial que a pressão dos anulares faz nos flanges (área de fluido × pressão; estimativa):

| Caso | Força axial total |
|---|---|
| Ensaio 6 (A 366, B 279, C 194 bar) | ≈ 0,98 MN |
| 400 bar nos três (ajuste das válvulas de alívio) | ≈ 1,64 MN |

Com tirantes M20 (área resistente 245 mm²), isso dá de ~420 a ~840 MPa por tirante a 400 bar, conforme sejam 16 ou 8. A pré-carga de 200 N·m é ~50 kN por tirante (fator de aperto 0,2). **Precisa do número e da classe dos tirantes** para fechar. Essas contas servem de conferência do seu modelo 3D com tirantes e pré-carga (e do Sucaria, 2025): se o 3D e a conta à mão discordarem em mais de ~20 % na força por tirante, um dos dois tem erro de carga ou de contorno.

**Checagens**
1. Tirantes: carga externa × pré-carga × separação da junta (diagrama de junta parafusada).
2. Flange como placa (Roark) sob a pressão dos anulares.
3. Chapas de retenção das vedações e parafusos M5.
4. Tubos e revestimentos: ruptura e colapso por pressão diferencial pela API 5C3 (constantes conferidas por continuidade; as mesmas de `api_5ct_ratings` do ApbModel atual, com a Eq. 7.6 para pressão dos dois lados) — inclui o pico transitório Δp_AB ≈ 123 bar do ensaio 6.
5. Vedações (gaxetas 700 bar, O-rings 600 bar) e conexões 1/4" NPT.

**Pronto quando**: tabela "elemento × carga × margem" para os casos de carga da P3, com as hipóteses escritas.

> **Pedido para o Claude Code (P3r)** — *a primeira versão já está em `casos/P3_seguranca/01_contas_rapidas`; o pedido agora é estender (flanges, chapas, parafusos M5) quando houver desenho.*
> Objetivo: verificação analítica de segurança. Arquivos prováveis: `casos/P3_seguranca/01_contas_rapidas/seguranca_rapida.py` (já existe), `docs/seguranca_rapida.md`. Equações: força axial Σ A_i p_i; junta parafusada (VDI 2230 simplificado); placa circular (Roark); API 5C3. Unidades: N, Pa, m. Critério: cada número com hipótese e fonte; casos de carga da P3. Rotina: `/revisar-modelo`.

---

## P3 — Segurança completa (perfil de T → pressão → tensões)

**Cadeia**
1. Perfil de temperatura: rodadas da P1 (ou do simplificado, se bastar).
2. Pressão: UDF com complacência (ou Python offline com C e D da P2, usando as médias de T do Fluent). As duas devem dar o mesmo número.
3. Seu modelo 3D no Mechanical (o mesmo da P2): temperaturas do Fluent importadas (exportação ASCII do Fluent → carga de temperatura externa no Workbench, ou interpolação nos nós por script); pressões nas superfícies molhadas; pré-carga dos tirantes no primeiro passo de carga. Para revisão em texto, gere o arquivo de entrada do solver (`ds.dat`, em Mechanical: Tools → Write Input File).
4. Tensões de von Mises e lineares (membrana + flexão) nos tubos, flanges, tirantes e chapas; comparar com o limite do material e a margem que vocês adotarem (sugestão: análise por projeto, ASME VIII-2 parte 5; decidir com o responsável pela segurança do laboratório).

**Casos de carga mínimos**
- LC1: 400 bar em A, B e C.
- LC2: 400 bar em A, B = C = 0 (máximo diferencial no revestimento 1).
- LC3: 400 bar em C, B = 0.
- LC4: pico de Δp_AB do ensaio 6 + gradiente térmico do mesmo instante.
- LC5: fim da injeção (resfriamento, pressões baixas, tubos frios).
- LC6: congelamento até a válvula de alívio (vem da P4).

**Pronto quando**: tabela de fatores de segurança por elemento e caso, com a figura do ponto crítico; comparação com o Sucaria (2025).

> **Pedido para o Claude Code (P3)**
> Objetivo: automatizar só as passagens tediosas da cadeia Fluent → pressão → Mechanical (você monta e roda o 3D). Arquivos prováveis: `casos/P3_seguranca/02_tensoes_3D/exportar_temperaturas.jou`, `casos/P3_seguranca/02_tensoes_3D/mapear_temperaturas.py` (só se a importação do Workbench não servir), `casos/P3_seguranca/02_tensoes_3D/casos_de_carga.json`, `casos/P3_seguranca/02_tensoes_3D/ler_ds_dat.py` (lista cargas, contatos e pré-carga do `ds.dat` para conferência). Unidades: Pa, K, m. Critério: o resumo do `ds.dat` lista corretamente as cargas de um arquivo de exemplo; mapeamento de T conserva a média por zona em 0,1 K. Rotina: `/testar-componente`, `/revisar-modelo`.

---

## P4 — Congelamento

**O que esperar da física (hipóteses a confirmar no CFD e no ensaio)**
- **Frente, não volume.** Com resfriamento pela parede do tubo, o gelo cresce como camada a partir da parede fria (problema de Stefan). Congelar "no todo" só acontece se a água super-resfriar e nuclear de repente; o modelo de calor latente aparente do Fluent supõe equilíbrio e **não** captura isso. No ensaio, super-resfriamento aparece como patamar a 0 °C precedido de um salto de temperatura (recalescência).
- **Inversão em ~4 °C.** Acima de ~4 °C, a água junto à parede fria fica mais densa e desce; abaixo, fica mais leve e sobe. Aparecem duas células em sentidos opostos, separadas pela isoterma de densidade máxima, e o gelo cresce de forma desigual em altura. A UDF do v1 já usa densidade com máximo em ~4 °C (polinômio UNESCO). A temperatura de densidade máxima cai com a pressão (da ordem de 2 °C a cada 100 bar) e com o etilenoglicol — o v1 usa água pura a 1 atm.
- **Pressão.** O gelo ocupa ~9 % a mais; anular fechado → a pressão sobe → a temperatura de fusão cai → o congelamento se autolimita em p_fusão(T_parede). Curva do gelo Ih (IAPWS R14-08): −1 °C ↔ 132 bar; −2 °C ↔ 257 bar; −3 °C ↔ 376 bar; −5 °C ↔ 600 bar. **Com a válvula de alívio a 400 bar, parede abaixo de ~−3 °C abre a válvula.** Isso alimenta a P3 (LC6) e o projeto do ensaio.
- **Etilenoglicol 5 %:** congela numa faixa (a fase líquida concentra glicol), com início abaixo de 0 °C. Água pura é aproximação.

**Ensaio 32 (17/11/2026; dados, não modelo).** Banho −30 °C; MEG a 0,34 L/min e −10,0 °C (`Temp In`) por 9,83 h. Tempos contados do início da vazão:
- A passa 4 °C em 2,63 h;
- o termopar inferior de A fica < 0 °C em 2,69 h (−1,8 °C → salto para −1,1 °C: super-resfriamento e nucleação);
- a pressão de A fica em ~0 bar g até 4,39 h, depois sobe ~100 bar/h até 278 bar em 9,56 h, com os termopares a −3,1/−4,7 °C, abaixo do T_fusão(278 bar) ≈ −2,2 °C;
- B e C vão a ~0 bar absoluto e ficam lá.

Leitura proposta: o atraso de 1,7 h é o gelo ocupando o vazio aberto pela contração da água ao esfriar com a pressão já no piso.

Duas pendências: `Temp Out` < `Temp In` em 5,5 °C (sentido da vazão ou sensores trocados) e a vazão medida no frio. Caso montado: `casos/P4_congelamento/02_ensaio32` (entrada por cima, Tin constante).

**Passos**
1. Verificação: benchmark de congelamento de água com inversão de densidade em cavidade (Kowalewski & Rebow, 1999), 2D plano, com as UDFs de gelo.
2. Rodar o modo congelamento do v1 na malha v2: frente, células, tempo até bloquear cada anular.
3. Pressão pós-processada (sem realimentação) com densidade do gelo (IAPWS R10-06): mostra quão rápido a pressão subiria.
4. Se passar de ~50 bar (vai passar), realimentar: T de fusão dependente de p na fração líquida e no calor latente. Decisão de implementação (cp aparente por UDF × fonte de entalpia, Voller & Swaminathan, 1991) registrada em `docs/decisoes.md`.

**Pronto quando**: benchmark reproduzido; espessura de gelo × tempo e P × tempo para o caso de projeto; recomendação de operação (temperatura mínima com alívio a 400 bar, ou anular aberto para acumulador).

> **Pedido para o Claude Code (P4)**
> Objetivo: congelamento com pressão. Arquivos prováveis: `casos/P4_congelamento/02_*/` (UDF de gelo e pressão), `casos/comum/gelo_ih.csv`, `casos/P4_congelamento/0N_verif_kowalewski/`. Equações: v = f·v_água(T,p) + (1−f)·v_gelo(T,p); Σ V_q/v_q = m_0; T_fusão(p) pela IAPWS R14-08. Unidades: K, Pa, kg/m³. Critério: Fluent simulado com anular rígido e parede uniforme a −3 °C converge para p ≈ 376 bar; f entre 0 e 1; sem gelo, reproduz a UDF de pressão. Rotina: `/testar-componente`.

---

## P5 — Propriedades dos fluidos

**Estado (implementado no pacote, sem ANSYS):**

| Onde | Fluido | Fonte | Hipótese |
|---|---|---|---|
| UDF de pressão (A, B, C) | água | CoolProp 8.1.0 HEOS::Water, tabela bilinear 10–95 °C × 1–1000 bar (`casos/comum/agua_TP.csv`) | volume rígido, massa constante |
| Ar nos anulares | ar | gás ideal, R = 287,05 J/(kg K), homogêneo com a água, massa fixa | sem dissolução, sem separação |
| Térmico dos anulares (Fluent) | água + ar | tabela avaliada em P0; Boussinesq com β único | β(T) só se P1/01 parte B mostrar diferença |
| Tubo central | MEG 10 % / 50 % | CoolProp INCOMP::MEG a 1 atm (`fluidos_termicos.csv`) | – |
| Ar externo | ar | gás ideal no Fluent; cp, k, μ a 1 atm | sem radiação |

**WellboreProps.** Não está no Fluent. Está no ApbModels, pelo `wellbore.py`, que gera e guarda em cache as tabelas P–T e P–h (líquido monofásico, κ por diferença em p). O `Generate_tables.py` do usuário gera `results/<rótulo>/temperature_<FASE>_<prop>.csv` (FASE = MIXTURE, equivLIQUID, GAS; cabeçalho `pressure/temperature`; Pa × K; SI) para os rótulos do `fluid_catalog.py`, em 0–250 °C × 0,1–200 MPa, 50 × 50. O leitor `wbp:` da P5 aceita esse formato e o do cache, e recusa pontos com fração mássica de gás > 0. Para a bancada, sugerida grade fina de 0–100 °C × 0,1–60 MPa, 51 × 31: com 5,1 K por célula, β a 40 °C erra ~3 %.

O WellboreProps 6.5 tem água, água do mar, salmouras NaCl/CaCl₂, FPBNA (parafina, olefina), FPBA, FCBA, FPC, diesel, black oil, gás seco, hexadeceno e outros. **FPBA_glic e FCBA_glic estão declarados sem equações.** Portanto o etilenoglicol 5 % da bancada não vem do WellboreProps.

**Passos:**
1. `01_comparar_fluidos/comparar_fluidos.py`: β = −(∂ln ρ/∂T)_p, κ = (∂ln ρ/∂p)_T, β/κ e ΔP rígido por bissecção. Fontes:
   - `tabela:`
   - `coolprop:Water`
   - `meg:<φ>`, com ρ = ρ_MEG(T, 1 atm)·ρ_w(T,p)/ρ_w(T, 1 atm). **Hipótese:** compressibilidade da água.
   - `wbp:<cache>`
2. `02_tabela_para_pressao/gerar_tabela_apb.py`: escreve `#APB_WATER_V1` com rho, cp, mu, k. Lido pela UDF (`APB_TABLE_PATH`) e por `pressao_por_fora.py --tabela`.

**Verificado (sem ANSYS):**
- cache WellboreProps sintético, feito da tabela de água: ida e volta idêntica;
- o leitor C da UDF aceita a tabela gerada e dá o mesmo ρ(313,15 K, 100 bar) = 996,515 kg/m³ que o Python;
- ΔP rígido do ensaio 1 (A) = 179,6 bar pelas duas fontes.

**Não testado:** fontes `coolprop:` e `meg:` (sem CoolProp no ambiente de montagem).

**Próximo (só se a P5/01 mostrar diferença relevante):** trocar também as propriedades térmicas dos anulares no Fluent (material por tabela ou perfil), um caso de cada vez.

## S — O que fica no simplificado (Python)

- Pressão com C e D da P2: o `mechanics.py` já tem Halal–Mitchell; falta aceitar matriz C/D externa e a opção de tensão plana para a bancada.
- **`mechanics.py` atual conferido (13/12/2026):** `hoop_strain_coefficients` = Lamé em deformação plana (diferença 2e-16); `api_5ct_ratings` com as constantes P110 da tabela (contínuas em D/t = 12,44 / 20,41 / 26,22). Os erros da versão de 28/09 (sinal do ν² nos coeficientes de pressão externa de `apb_ann_coef`, +2 a +7 % na complacência da bancada; constantes do `Norm_pressure`, colapso 19–36 % alto) estão corrigidos. Histórico em `docs/decisoes.md`.
- **Gás:** o `Dissolved_gas` atual é gás livre de massa constante. Acrescentar solubilidade (Henry) e taxa de dissolução; calibrar com o ensaio P–V repetido.
- **Fluidos e lamas:** PVT (ρ(T,p), cp, k) pelo WellboreProps ou tabelas; reologia entra só no Nu dos anulares. Lamas com tensão limite tendem a suprimir a convecção: usar Nu = 1 (condução) como limite inferior e um critério de início de convecção. CFD de lama (Fluent tem Herschel–Bulkley) só se um caso específico exigir.
- Etilenoglicol 5 % nos anulares (o v1 e o Python usam água).
- Radiação no contorno externo; correlações calibradas da P1.
- Similaridade bancada × poço com Λ, Θ, Γ da P2.

## Futuro — Sedimentação

Dá para fazer no Fluent (modelo de mistura com velocidade de escorregamento, ou euleriano granular, com fluido Herschel–Bulkley), mas o difícil não é o software: é reologia (gel, sedimentação impedida), escalas de horas a dias e difusão numérica da interface. Caminho sensato:
1. Modelo 1D de sedimentação impedida (Richardson–Zaki/Kynch, com critério de gel que segura a partícula) no simplificado.
2. Ensaio de coluna estática com a lama (densidade no topo e no fundo ao longo do tempo).
3. Só então 2–3 casos no Fluent para ver convecção térmica × sedimentação. Inclinado ou com rotação da bancada vira 3D.

## 4. Dados da bancada que faltam (levantar antes de cada pacote)

| Dado | Usado em |
|---|---|
| Posição (centrada?) e diâmetro da porta de entrada/saída do tubo | P0, P1 |
| Profundidade de inserção dos termopares dos anulares | P1 |
| Número, classe e comprimento livre dos tirantes; pré-carga real | P2, P3r, P3 |
| Desenho dos alojamentos das vedações, chapas de retenção e parafusos M5 | P2, P3 |
| Volume das linhas, válvulas, manômetros ligados a cada anular | P2 |
| Volume por curso da bomba manual | P2 |
| Dimensões do enclausuramento, aberturas e vazão do ventilador | P1 |
| Emissividade da manta, flanges e policarbonato (ou adotar com faixa) | P1 |
| Potência real da manta (wattímetro) | P1 |
| Preparo do fluido: desgaseificado ou não; composição exata (TCC diz EG 5 %; arquivo da campanha se chama `Testes_agua`) | P2, P4, P5, S |
| Sentido da vazão e posição dos sensores In/Out no ensaio 32 | P4 |
| Zero dos transdutores de pressão (abertos para a atmosfera) | P2, P4 |
| Modelo e relatório do Sucaria (2025) | P3r, P3 |
| Seu modelo 3D com tirantes e pré-carga: `ds.dat`, materiais, contatos, resultados exportados em texto | P2, P3 |
| ~~Resultados da bancada (CSVs do LabVIEW)~~ recebidos 14/12 (19 arquivos, `dados/ensaios_agua.csv`) | P0, P1, P2, P4 |
| ~~Como o WellboreProps gera as tabelas~~ recebido 14/12 (`Generate_tables.py`, `fluid_catalog.py`); faltam as tabelas geradas | S, P4, P5 |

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
