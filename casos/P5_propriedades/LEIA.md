# Pergunta 5 — Que propriedades entram, e quanto o fluido muda o APB?

## O que entra hoje nos casos do Fluent (pacote v1)

| Onde | Fluido | De onde vem | O que falta |
|---|---|---|---|
| Anulares A, B, C: pressão (UDF) | Água pura | CoolProp 8.1.0, HEOS (IAPWS-95): ρ(T, p) de 10 a 95 °C e de 1 a 1000 bar (`comum/agua_TP.csv`) | A bancada usa **etilenoglicol 5 %** |
| Anulares: temperatura (Fluent) | Água pura | Mesma tabela, avaliada na pressão inicial; empuxo por Boussinesq com um β só | β varia ~3× entre 20 e 80 °C |
| Ar dentro dos anulares | Ar livre | Gás ideal (R = 287,05 J/(kg K)), misturado à água na temperatura de cada célula, com a massa fixa no início (`ar_volume_pct`) | Não dissolve; não sobe para o topo como bolha |
| Tubo central | MEG 10 % (MEG 50 % no congelamento) | CoolProp INCOMP::MEG a 1 atm (`comum/fluidos_termicos.csv`) | – |
| Ar em volta da bancada | Ar | Densidade de gás ideal no Fluent; cp, k, μ do CoolProp a 1 atm | **Radiação** |
| Aço, flanges, manta | Sólidos | Constantes no caso do Fluent | Resistência de contato |

## E o WellboreProps?

Ainda não entra nos casos do Fluent. O que existe:

- **O modelo Python já usa.** O `wellbore.py` gera, valida e guarda as tabelas do WellboreProps (P–T e P–h, só líquido; a compressibilidade sai da derivada de ρ em p).
- **Como vocês geram as tabelas.** O `Generate_tables.py` chama `WellboreFluid(nome, parâmetros).generate_tables(...)` para um rótulo do `fluid_catalog.py` e grava em `results/<rótulo>/`:
  - um CSV por propriedade e fase, como `temperature_MIXTURE_density.csv` e `temperature_GAS_mass_fraction.csv`;
  - linhas = pressão [Pa], colunas = temperatura [K], cabeçalho `pressure/temperature`, SI;
  - grade padrão: 0–250 °C × 0,1–200 MPa, 50 × 50.

  Os scripts desta pergunta leem essa pasta direto (`wbp:<pasta>\results\<rótulo>`) e recusam pontos com gás.
- **O catálogo** tem:

  | Grupo | Rótulos |
  |---|---|
  | Fluidos de perfuração não aquosos | FPBNA parafínico 9 e 12 ppg; olefínico com NaCl 8,4 ppg e com CaCl₂ 9,2 ppg |
  | Fluidos aquosos | FCBA 9 ppg; FPBA 9 ppg com barita |
  | Água | Água; água do mar 8,34 ppg |
  | Óleos e gases | Diesel; hexadeceno; black oil (3 variantes); gás seco; SCN |
  | Completação | FPC |

- **Grade e resolução.** Para comparar com a bancada (10–80 °C, até ~400 bar), a grade padrão é grossa: 5,1 K e 41 bar por célula. Num teste com água, o β a 40 °C sai ~3 % diferente do valor exato; o ΔP rígido, só 0,2 bar. Para a bancada, vale gerar também uma grade fina:

  ```text
  T_MIN_C = 0, T_MAX_C = 100, N_T = 51
  P_MIN_MPa = 0.1, P_MAX_MPa = 60, N_P = 31
  ```
- **Glicol não está no WellboreProps 6.5.** Os fluidos com glicol aparecem declarados, mas não têm equações. O etilenoglicol 5 % da bancada sai do CoolProp (só a 1 atm) com uma hipótese para a compressibilidade, ou de medida.

## Passos

| Passo | O quê | Estado |
|---|---|---|
| `01_comparar_fluidos` | β, κ e β/κ de cada fluido, e o ΔP rígido de um ensaio | Pronto |
| `02_tabela_para_pressao` | Converter CoolProp, MEG ou WellboreProps para a tabela que a UDF e o `pressao_por_fora.py` leem | Pronto |

O caminho mais simples para trocar o fluido é na **pressão calculada por fora**: o Fluent dá as temperaturas, e a conta de pressão usa a tabela do fluido que você escolher. Trocar também as propriedades térmicas dentro do Fluent é um passo seguinte, um caso de cada vez.

## Gás dissolvido

Fica no Python. O "gás" do modelo Python hoje é uma bolha de massa fixa, que nunca dissolve. Pelas contas:
- o ar dissolve na água a ~25 mg/L por bar (Henry, Sander 2023);
- uma bolha de 0,5–2 mm some em 1–13 h só por difusão, a mesma escala dos ensaios.

O ensaio P–V repetido (Pergunta 2, passo 02) mostra se isso acontece na bancada.
