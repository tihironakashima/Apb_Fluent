# Pergunta 1 · 07 · Malha refinada e estudo de independência

**Pergunta.** A partir de que malha os resultados que interessam (calor na parede do tubo, temperatura de A, pressão de A) deixam de mudar?

**Status.** Você faz as malhas (ANSYS Meshing, a partir do `legacy/APB_Desacoplado/comum/geometria.step`). Aqui estão os requisitos, a conferência e o cálculo do GCI. O caso que usa a malha nova (com radiação e, se fizer diferença, β variável) é montado depois, um de cada vez.

## Requisitos da malha fina

**Nomes de zona iguais aos do v1** (as UDFs procuram por eles): `fluid_internal`, `fluid_a`, `fluid_b`, `fluid_c`, `csg1`…`csg4`, `flange`, `manta`, `air_cavity`, `top_port`, `bottom_port`, `wi`, `wa_in`, `wa_out`, `wb_in`, `wb_out`, `wc_in`, `wc_out`, `ext_manta`, `ext_flange`, `cav_teto`, `cav_lateral`, `cav_abertura` e os eixos.

| Região | Requisito |
|---|---|
| Anulares A, B, C | inflation nas duas paredes: 1ª camada ≤ 0,1 mm, crescimento ≤ 1,15, ≥ 15 camadas; ≥ 40 células no gap; axial ~2 mm, mais fino perto das tampas |
| Tubo central (furo) | inflation: 1ª camada ~0,1 mm; ≥ 30 células radiais; axial ~0,5 mm nos 30 mm abaixo da entrada |
| Portas de 6 mm | ≥ 12 células no raio, com refino na parede |
| Ar | 1ª camada 0,5 mm na manta e nos flanges |
| Variante "sem ar" | mesma malha sem a zona de ar (para o modo de contorno medido) |

Malhas média e grossa: mesmos critérios com os tamanhos multiplicados por ~1,4 e ~2 (razão de refino ≥ 1,3 entre níveis).

## Conferência

Exporte em Fluent ASCII (**File → Export → Fluent Input File (.msh)**) e rode:

```text
python tools/inspecionar_cas.py malha_fina.msh
```

Confira volumes (A 1,3648 L; B 3,9035 L; C 7,0324 L; tubo 0,2618 L) e os tamanhos de célula da tabela acima.

## Estudo de independência (quando o caso v2 existir)

1. Rodar o ensaio 6, primeiros 30 min, nas três malhas, com o mesmo passo de tempo.
2. Anotar em `t = 10 min` e `t = 30 min`: calor na `wi` (W), T média de A (°C), P de A pelo `pressao_por_fora.py` (bar).
3. Preencher um CSV assim e rodar `python gci.py malhas.csv`:

   ```text
   grandeza,N1,N2,N3,phi1,phi2,phi3
   Q_wi_10min_W,<células fina>,<média>,<grossa>,<valor fina>,<média>,<grossa>
   ```

4. Aceitação: GCI da malha fina < 5 % nas três grandezas. Depois, o mesmo com passo de tempo (metade e dobro).

`gci.py` foi conferido com o exemplo publicado em Celik et al. (2008): reproduz p = 1,53, φ_ext = 6,1685 e GCI = 2,2 %.

## Me mande

A saída do `inspecionar_cas.py` das três malhas (antes de rodar qualquer coisa).
