# Pergunta 3 · 02 · Tensões e fatores de segurança no seu modelo 3D

**Pergunta.** Com pré-carga, pressões e temperaturas reais, onde está o ponto crítico da bancada e qual a margem?

**Status.** Aguardando o seu modelo. O primeiro filtro é o `01_contas_rapidas`: ele aponta tirantes e o colapso do revestimento 2 como candidatos.

## Casos de carga (pressões manométricas)

| Caso | Tubo | A | B | C | Temperatura | Por quê |
|---|---|---|---|---|---|---|
| LC1 | 1,6 | 400 | 400 | 400 | ambiente | ajuste das válvulas de alívio |
| LC2 | 1,6 | 400 | 0 | 0 | ambiente | máximo diferencial no revestimento 1 |
| LC3 | 1,6 | 0 | 0 | 400 | ambiente | colapso do revestimento 2 (FS ≈ 0,5 pela API) |
| LC4 | 1,6 | 366 | 279 | 194 | fim do ensaio 6 | maior pressão medida |
| LC5 | 1,6 | 175 | 187 | 155 | 50 °C uniforme | início da injeção |
| LC6 | – | até 400 | P0 | P0 | congelamento | vem da Pergunta 4 |

Em todos: passo 1 com a pré-carga (Load) e passo 2 com Lock mais as pressões em todas as faces molhadas de cada anular (as Named Selections de `P2_complacencia/03_modelo_3D`).

Temperatura de LC4 e LC5: primeiro como uniforme (ΔT medido do TCC em cada corpo). Depois, importada do Fluent: o caso `P1_troca_de_calor/03_ensaio06_base` (ensaio 6) dá o campo, e montamos a importação juntos.

## O que tirar de cada caso

1. von Mises máximo por corpo (tubos, revestimentos, flanges, tirantes, chapas), com o print do ponto crítico.
2. Força nos tirantes (Bolt Pretension → Working Load ou probe de força).
3. Status do contato flange–tubo e flange–flange: a junta abre? (Contact Tool → Status/Gap.)
4. Para LC3: rode também um **linear buckling** do revestimento 2 sob pressão externa. Isso substitui a API, que é para tubo longo.

## Critério

Defina com o responsável pela segurança do laboratório. Sugestão de referência: análise por projeto do ASME VIII-2, parte 5. Para os tubos, mantenha a comparação com a API 5C3.

## Me mande

A tabela "corpo × caso × von Mises × limite × FS", a força por tirante e os prints dos pontos críticos.
