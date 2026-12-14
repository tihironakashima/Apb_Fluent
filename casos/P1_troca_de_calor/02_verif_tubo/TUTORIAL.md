# Pergunta 1 · 02 · Verificação: tubo axisimétrico (Nu = 3,66)

**Pergunta.** O Fluent 2D axisimétrico, com a mesma escala do tubo da bancada (D = 33,02 mm), dá o Nusselt laminar desenvolvido de parede a temperatura constante?

**Referência.** Problema de Graetz, escoamento desenvolvido, parede a T constante: Nu = 3,657 longe da entrada (Incropera, cap. 8).

**Testado fora do ANSYS.** Malha 400 × 30 (axial uniforme 3,3 mm; radial refinada na parede, 1ª célula 0,09 mm) conferida com `tools/inspecionar_cas.py`. O perfil de entrada integra exatamente a vazão U·πR² no Fluent simulado.

## Arquivos

`tubo.msh` (x axial 0 a 1,3208 m = 40 D, y radial, eixo em y = 0), `perfil_entrada.c` (UDF), `abrir_fluent_aqui.cmd`.

## Montagem

1. Abra pelo `abrir_fluent_aqui.cmd`. **File → Read → Mesh → `tubo.msh`.** Mesh → Check.
2. **General:** Steady, **Axisymmetric**, **Gravity desligada**.
3. **Models:** Energy On; Laminar.
4. **Define → User-Defined → Functions → Interpreted** → `perfil_entrada.c` → Interpret.
5. **Material** "liquido-verificacao": ρ = 1000 kg/m³, cp = 4000 J/(kg K), k = 0,8 W/(m K), μ = 0,001 kg/(m s) → Pr = 5. Atribua à zona `liquido`.
6. **Boundary Conditions:**
   - `entrada` (velocity-inlet): Magnitude, Normal to Boundary, valor **`perfil_parabolico`** (UDF); T = 300 K. Dá Re = 100 com U médio = 3,02847e-3 m/s.
   - `parede`: T = 310 K.
   - `saida` (pressure-outlet): 0 Pa; Backflow T = 310 K.
   - `eixo`: axis.
7. **Methods:** SIMPLE ou Coupled; Second Order nas três equações. **Residuals:** energy 1e-10; os outros 1e-8.
8. Initialize (Standard, T = 300 K) e rode até convergir.

## O que conferir

1. **Surface → Line/Rake**: duas linhas radiais de y = 0 a y = 0,01651 m, em **x = 0,99060 m (30 D)** e **x = 1,25476 m (38 D)**.
2. **Reports → Surface Integrals → Mass Flow Rate** nas duas linhas: precisa dar o mesmo da `entrada` (≈ 2,5934e-3 kg/s, ou o mesmo valor dividido por 2π se o Fluent reportar por radiano). Isso confirma que a média ponderada inclui o raio.
3. **Surface Integrals → Mass-Weighted Average → Static Temperature** nas duas linhas: Tb1 e Tb2.
4. Calcule: **Nu = 15,625 · ln[(310 − Tb1)/(310 − Tb2)]** (vem de Nu = Re·Pr·D/(4 Δx) · ln(θ1/θ2), com Δx = 8 D).
5. Balanço: Reports → Fluxes → Total Heat Transfer Rate (entrada + saída + parede ≈ 0).

Aceitação: Nu entre 3,59 e 3,73 (±2 %).

## Me mande

Tb1, Tb2, o Nu calculado, os valores de vazão das linhas e o `.trn`.
