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
