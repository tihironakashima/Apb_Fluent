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
- **O WellboreProps 6.5 tem** água, água do mar, salmouras de NaCl e CaCl₂, fluidos de perfuração aquosos e não aquosos, fluido de completação, diesel, black oil, gás seco e outros.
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
