# Pergunta 3 · 01 · Segurança: contas rápidas (sem ANSYS)

**Pergunta.** Antes de qualquer simulação: tirantes e tubos aguentam os casos de carga da bancada?

**O que o script faz** (`seguranca_rapida.py`, só biblioteca padrão do Python):
1. Força axial das pressões nos flanges: F = Σ A_fluido · p.
2. Força e tensão por tirante: pré-carga T/(K·d) mais phi·F/n (phi = 1, conservador), e diz se a junta abre (F > n × pré-carga).
3. Tubos: von Mises por Lamé (extremidades livres) e ruptura/colapso pela API 5C3 com a pressão diferencial, P110. As constantes da API foram conferidas pela continuidade das fórmulas entre os regimes.

**Não cobre:** flexão dos flanges, chapas de retenção e parafusos M5, roscas 1/4" NPT, vedações. Isso precisa do desenho ou do seu modelo 3D (`02_tensoes_3D`).

## Passo a passo

1. Abra `entradas.json` e preencha:
   - `tirantes.n` (quantos tirantes);
   - `tirantes.limite_escoamento_MPa` (ISO 898-1: classe 8.8 acima de M16 → 660 MPa; 10.9 → 940 MPa; confirme a do seu tirante — barra roscada pode ter outro material);
   - se souber, troque `fator_aperto_K` (0,2 é o valor típico para rosca seca) e `area_resistente_mm2` (M20 grossa = 245 mm²).
2. Rode na pasta: `python seguranca_rapida.py`.
3. Para outro caso de carga, acrescente uma linha em `casos_de_carga_bar_g` (pressões manométricas em bar).

## O que já aparece hoje (com n e classe desconhecidos)

- **400 bar nos três anulares:** ~1,64 MN nos flanges. A junta abre com 8, 12 ou 16 tirantes (pré-carga ~50 kN cada). Com 12 tirantes, ~760 MPa por tirante.
- **Revestimento 2 com C a 400 bar e B vazio:** pressão diferencial de 400 bar contra um colapso API de ~205 bar → **FS ≈ 0,5**. A API vale para tubo longo; tubo de 300 mm preso nas pontas resiste mais. Mesmo assim, é o caso a checar no modelo 3D, e vale como regra de operação: não pressurizar C com B despressurizado.
- **Revestimento 3** a 400 bar internos: ruptura API 611 bar, FS ≈ 1,5.

## Conferência com o modelo Python

O ApbModel atual tem `api_5ct_ratings` e `api_5ct_wall_utilization` em `mechanics.py`, conferidos em 13/12/2026:
- **Constantes P110 corretas:** C = 2852 psi, F = 2,066, G = 0,0532. As fórmulas ficam contínuas em D/t = 12,44, 20,41 e 26,22.
- **Mesmos números deste script:** revestimento 1 colapso 545 bar; revestimento 2 ruptura 516 e colapso 205 bar; revestimento 3 ruptura 611 bar.
- **Pressão dos dois lados (Eq. 7.6 da API):** o colapso admissível cai 2·p_i/(D/t). Este script passou a fazer o mesmo. Exemplo: no LC5, o colapso do revestimento 1 cai de 545 para 525 bar.

A versão antiga (`Norm_pressure`, 28/09) tinha C = 2,852 psi, F = 1,990 e G = 0,0418, que davam colapso 19–36 % maior. Só importa se alguém ainda usar aquela versão.

## Me mande

A saída do script com `n` e a classe preenchidos.
