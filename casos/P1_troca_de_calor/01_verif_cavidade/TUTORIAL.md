# Pergunta 1 · 01 · Verificação: convecção natural numa cavidade (de Vahl Davis)

## Para que serve

Antes de confiar no Fluent na bancada, vale checar se ele, montado por nós, acerta um problema com resposta conhecida. Aqui o problema é uma **caixa quadrada cheia de ar**: parede da esquerda quente, da direita fria, topo e fundo isolados. O ar sobe na parede quente, desce na fria e forma uma célula girando. O calor que atravessa a caixa e as velocidades estão tabelados desde 1983 (de Vahl Davis). Se o Fluent bater com a tabela, a montagem de convecção natural está certa.

O caso tem duas partes:
- **Parte A — o Fluent calcula sozinho (nativo).** É a verificação principal. **Faça esta.**
- **Parte B — o mesmo, mas com o empuxo calculado por uma UDF.** Opcional, só se formos usar a UDF na bancada (explicação no fim).

**Referência** (de Vahl Davis, 1983; Pr = 0,71, Ra = 10⁶): Nusselt médio = 8,800.

**Testado fora do ANSYS:** a malha (100 × 100, mais fina perto das paredes) foi conferida e segue a convenção do Fluent 15; a UDF da Parte B compila e dá o valor certo.

## Arquivos

`cavidade.msh` (2D plano, metros; x horizontal, y vertical), `empuxo_cavidade.c` (só Parte B), `abrir_fluent_aqui.cmd`.

## Parte A — Fluent nativo (Boussinesq)

1. Abra pelo `abrir_fluent_aqui.cmd` (2D, Double Precision, Serial). **File → Read → Mesh → `cavidade.msh`.** Mesh → Check.
2. **General:** Pressure-Based, **Steady**, **Planar**; **Gravity ligada**, Y = −9,81 m/s².
3. **Models:** Energy **On**; Viscous **Laminar**.
4. **Materials** → edite o `air`:

   | Propriedade | Valor |
   |---|---|
   | Density | **boussinesq**, 1,177 kg/m³ |
   | Thermal Expansion Coefficient | **3,5407e-3 1/K** |
   | cp | 1006,43 J/(kg K) |
   | k | 0,0262 W/(m K) |
   | Viscosity | 1,8483e-5 kg/(m s) |

   Esses valores foram escolhidos para dar Pr = 0,710 e Ra = gβΔT L³/(να) = 1,000 × 10⁶, com L = 0,1 m e ΔT = 10 K.
5. **Operating Conditions** (botão em Cell Zone Conditions ou Boundary Conditions): **Operating Temperature = 300 K**. É a temperatura de referência do Boussinesq.
6. **Boundary Conditions:** `parede_quente` T = 305 K; `parede_fria` T = 295 K; `parede_cima` e `parede_baixo` Heat Flux = 0.
7. **Solution Methods:** SIMPLE (ou Coupled); Pressure **Body Force Weighted** ou **PRESTO!**; Momentum e Energy **Second Order Upwind**.
8. **Monitors → Residuals:** continuity, x, y 1e-6; energy 1e-9.
9. **Initialization:** Standard, T = 300 K, velocidade 0. **Run Calculation:** até 5000 iterações (para antes se convergir).

### O que conferir

| Grandeza | Onde | Esperado |
|---|---|---|
| Calor na parede quente | Reports → Fluxes → Total Heat Transfer Rate → `parede_quente` | **2,306 W** por metro de profundidade (= Nu 8,800 × k × ΔT) |
| Balanço | mesma tela, as 4 paredes | soma ≈ 0 |
| Velocidade horizontal máxima na vertical do meio | Surface → Line/Rake em x = 0,05 m (y de 0 a 0,1) → XY Plot de X Velocity | **0,01430 m/s** em y ≈ 0,085 m |
| Velocidade vertical máxima na horizontal do meio | Line em y = 0,05 m → XY Plot de Y Velocity | **0,04852 m/s** em x ≈ 0,0038 m |

Passou: calor dentro de 1 %, velocidades dentro de 2 %.

## Parte B — o mesmo com UDF de empuxo (opcional)

**Por que existiria.** O Boussinesq do Fluent usa **um único β**, ou seja, a densidade cai em linha reta com a temperatura. Na água isso não é verdade: β vale 2,1 × 10⁻⁴ a 20 °C e 6,4 × 10⁻⁴ 1/K a 80 °C, três vezes mais. Com um β só, o "empurrão" que movimenta a água nos anulares fica errado nas pontas da faixa de temperatura (até ~2×). A UDF troca a linha reta pela curva real da água.

Aqui, na cavidade, a UDF usa de propósito a **mesma linha reta** do Boussinesq. Então a Parte B tem que dar **o mesmo resultado da Parte A**. Se der, sabemos que o jeito de colocar o empuxo pela UDF não estraga nada.

**Vamos precisar dela?** Ainda não sabemos. Antes de adotar na bancada, rodamos um ensaio com o Boussinesq nativo e o mesmo com a UDF. Se a diferença nas temperaturas for pequena perto do erro contra o termopar, ficamos com o nativo, que é mais simples.

**Montagem:** igual à Parte A, com quatro diferenças:
1. **Gravity desligada.** O empuxo vem todo da UDF.
2. Densidade **constant** 1,177 kg/m³ (não Boussinesq).
3. **Define → User-Defined → Functions → Interpreted** → `empuxo_cavidade.c` → Interpret.
4. **Cell Zone Conditions → `ar` → Source Terms → Y Momentum → `empuxo_y`.**

**Passou:** mesmos números da Parte A, com diferença < 0,1 %.

## Me mande

Os números da tabela (Parte A; e B, se fizer), um print dos contornos de temperatura e o `.trn` (File → Start Transcript antes de rodar).
