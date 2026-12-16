# Revisão do pacote v1 (`legacy/APB_Desacoplado`)

Data: 12/12/2026. Escopo: arquivos do pacote, comparados com o TCC (seção de testes, Tabelas 2 e 9–14) e com o modelo Python do projeto (versão de 28/09/2026 disponível no projeto do claude.ai). **Nada foi executado no Fluent.** Os números marcados "estimativa" vêm de contas fora do ANSYS (`tools/`).

Cada item tem um código (R#) usado no `ROTEIRO_tecnico.md`.

## O que foi conferido e está correto

| Item | Como foi conferido | Resultado |
|---|---|---|
| Geometria | `tools/inspecionar_cas.py` × TCC Tab. 2 | Diâmetros, espessuras, 300 mm úteis, volumes 0,262 / 1,365 / 3,903 / 7,032 L e flanges Ø390 × 87 mm conferem |
| Orientação | Coordenadas das zonas e `gravity/x = 9.81` | x = 0 no teto, x cresce para baixo; gravidade +x coerente; sinal do empuxo em `gelo_x` coerente |
| Núcleo de pressão | Compilado em C89 e comparado com bissecção independente em Python (mesma tabela) | Diferença < 1e-6 relativo em campo uniforme e não uniforme; `tests/mock_fluent/rodar_mock.py` reproduz |
| Volume axisimétrico | Manual de UDF: `C_VOLUME` = volume/2π em axisimétrico | Multiplicação por 2π no CSV está correta |
| Numérica | Leitura do `.cas` | PISO, PRESTO!, 2ª ordem em momento/energia, 2ª ordem implícita no tempo |
| Gerador | `preparar.py` rodado em 4 combinações | Gera CAS/UDF/journal sem erro; UDFs compilam no Fluent simulado |
| Hooks e UDM | Fluent simulado | Inicialização, monitor, CSV, UDM e fontes de gelo executam; status 2 aparece quando não há raiz ≥ 1 bar |

## Problemas que mudam o resultado

### R1 — Volume rígido (crítico)
A UDF supõe anulares rígidos. Com as temperaturas medidas do TCC (estimativa, `tools/checar_pressao_ensaios.py`):

| Ensaio | Anular | ΔP medido | Água rígida | + Lamé + dilatação do aço |
|---|---|---|---|---|
| 1 (prod. 50 °C, 0,6) | A / B / C | 137 / 119 / 86 | 180 / 148 / 132 | 158 / 125 / 89 |
| 6 (prod. 80 °C, 1,2) | A / B / C | 365 / 272 / 184 | 455 / 335 / 284 | 396 / 286 / 193 |
| 7 (inj. 0,6) | A / B / C | −145 / −111 / −77 | < 1 bar / −140 / −118 | −158 / −121 / −82 |

Complacência radial (Lamé, estado plano de tensões, E = 205 GPa): equivale a 29 / 57 / 78 % da compressibilidade da água em A / B / C. É o principal termo faltante. Restam 5–15 % de diferença em A (gás, EG 5 %, termopar × média volumétrica, flanges/tirantes, volumes mortos).

### R2 — Hipóteses padrão diferentes dos ensaios (crítico)
- P0 = 20 bar g igual nos três anulares; nos ensaios: 0,05–10,8 bar g (produção) e 154–187 bar g (injeção), diferentes por anular.
- Ar livre padrão 0,5 % vol. Com P0 = 2,6 bar abs, 0,5 % reduz o ΔP rígido de A de 180 para 67 bar. O `default_config.json` do Python usa 0,15 / 0,04 / 0,04 %.
- Fluido dos anulares: água pura; ensaios: etilenoglicol 5 % vol.
- Vazão nominal; medida: 0,64–1,36 L/min. Tamb padrão 20 °C; medida 20,8–26 °C.
- Manta 500 W na injeção; TCC estima 193–262 W, T da manta medida 60–66 °C.
- T0 única para todo o domínio e degrau em Tin; o CSV do LabVIEW tem Tin(t), Q(t), flanges, superfície de C, manta e ambiente.

### R3 — Sem radiação (crítico para perda externa)
Manta de silicone (ε ≈ 0,9) a 50 °C em sala a 20 °C: h_rad ≈ 6,0 W/m²K contra h_conv ≈ 4,7 W/m²K (placa vertical laminar, Nu = 0,59 Ra^{1/4}, H = 0,3 m). O modelo Python do projeto (`external.py`, `boundaries.py`) também não tem radiação; a calibração atual absorve esse termo.

### R4 — Malha sem refino de parede (crítico para Nu)
- Anulares: 22 / 24 / 24 células radiais uniformes (0,95 / 1,30 / 1,46 mm) × 80 axiais de 3,75 mm. Camada limite térmica ≈ 1 mm (Ra_H ~ 10⁹–10¹⁰) → ~1 célula.
- Tubo interno: porta com 6 × 0,5 mm; furo com 0,96 mm junto à parede; 3,75 mm axial.
- Ar: 2,85 mm junto à manta.
- Sem estudo de independência (o próprio LEIA_ME diz).

### R5 — Boussinesq com β constante
β da água: 2,2 × 10⁻⁴ (20 °C), 4,6 × 10⁻⁴ (50 °C), 6,3 × 10⁻⁴ K⁻¹ (80 °C). Com Tref = 35 °C (ou 50 °C nos ensaios a 80 °C) o empuxo erra até ~2× nos extremos → ~20 % em Nu. O mesmo vale para o MEG 10 % no tubo.

### R6 — Sem aquecimento por compressão
cp − cv = Tvβ²/κ: 0,8 % de cp (20 °C), 3,8 % (50 °C), 7,7 % (80 °C). Em anular rígido, ΔT e ΔP ficam subestimados nessa proporção.

## Problemas operacionais

| Código | Problema | Consequência |
|---|---|---|
| R7 | `#error` em paralelo; só serial | Ensaios de 2,7–5,9 h → 97 mil a 210 mil passos com dt = 0,1 s |
| R8 | Contato tubo–flange perfeito (`d = 0`, sem resistência) | Flanges são a maior capacidade térmica do modelo (84 kJ/K × 51 kJ/K dos líquidos × 18,5 kJ/K dos tubos); perdas axiais superestimadas |
| R9 | Flange modelado como disco maciço: 167 kg no modelo × ~140 kg (2 × 70 kg) no TCC | Inércia térmica axial ~20 % maior |
| R10 | Definições de h/Nu do `analisar.py` ≠ do modelo Python (T de referência interna = média volumétrica; externa = média do ar da cavidade; anulares parede–seio em vez de k_ef entre paredes) | Coeficientes extraídos não servem direto para calibrar o Python |
| R11 | IDs 34/35/36/66 fixos no C | Quebra ao trocar a malha |
| R12 | `air_port_cap` com T fixa 300 K | Pequeno, mas arbitrário |
| R13 | Sensores na pós em posição provisória (15 mm da tampa, meio do gap) | Comparação com termopar depende da profundidade real de inserção |
| R14 | Saída do tubo com backflow a Tin | Pequeno |
| R15 | Journal, compilação e associação de hooks não testados no Fluent 15 | Teste de fumaça obrigatório (Fase 0). 14/12/2026: compilação e carga da `libapb` verificadas no Fluent 15 (P0/01); associação dos hooks aceita; inicialização parou no R17 |
| R16 | `iniciar.jou` do `preparar.py` lê o caso real depois de compilar e carregar a UDF, sem responder `OK to discard?` | No Fluent 15 a pergunta gasta o resto do journal e cancela a leitura do caso (14/12/2026). Corrigido nos journals de `casos/P0_preparacao/01_fumaca_v1` com `ok` e `/file/confirm-overwrite? no` (`docs/decisoes.md`, 14/12); demais casos e o `preparar.py` pendentes. Num Fluent recém-aberto a pergunta não veio; o `ok` sobra como `invalid command [ok]`, sem parar o journal |
| R17 | `apb_record` (`comum/monitor.c.in`) retorna sem gravar se `Data_Valid_P()` for 0, e é chamado no `DEFINE_INIT`, onde o Fluent 15 ainda responde 0 | `initialize-flow` para com `APB: campo termico ainda indisponivel na inicializacao` (14/12/2026). Corrigido nas 6 UDFs de `casos/` (checagem só nos passos); `preparar.py` pendente. O Fluent simulado agora reproduz o comportamento |

## Ordens de grandeza úteis (estimativas)

- Tubo interno, início do transiente: Re na porta 3.400–8.800 (jato turbulento), Re no tubo 600–1.600, Ri = Gr/Re² entre 14 e 44 → convecção mista dominada por empuxo.
- Produção: jato quente descendo é uma fonte (fountain); penetração livre estimada por Turner (1966), z ≈ 2,46 M^{3/4} B^{−1/2}: 0,15–0,27 m num tubo de 0,30 m.
- Correlações calibradas do Python: Nu ≈ 53 (config: 0,1669 Re^0,8 Pr^0,4) e ≈ 23 (TCC: 0,1753 Re^0,657 Pr^0,417) em Re = 600, Pr = 5, contra 3,66–4,36 do laminar desenvolvido.
- Deslocamentos radiais a ~365 bar: 10–125 µm; folgas 21–35 mm → deformação irrelevante para o escoamento.
- Solubilidade do ar em água a 20 °C ≈ 25 mg/L por bar (Henry, Sander 2023). Capacidade de dissolução ≫ gás livre de 0,15 %; bolhas de 0,5–2 mm dissolvem em 1–13 h por difusão pura.
- Curva de fusão do gelo Ih (IAPWS R14-08): −1 °C ↔ 132 bar; −2 °C ↔ 257 bar; −5 °C ↔ 600 bar; −10 °C ↔ 1100 bar.
