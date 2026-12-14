# Pergunta 2 · 03 · Complacência pelo seu modelo 3D

**Pergunta.** Quanto o volume de cada anular muda por bar de pressão em cada anular, com tirantes, pré-carga e flanges? Isso é a matriz de complacência C, que corrige a pressão (volume rígido superestima de 25 a 55 %) e permite comparar com o poço (Λ = C/κ).

**Status.** Aguardando o seu modelo 3D. O `integrar_dV.py` está pronto e foi testado com deformações sintéticas (recupera o ΔV exato).

## Antes de montar, confira no modelo

- **Contato tubo–flange:** sem atrito (as gaxetas K20-R/S20-R são de êmbolo e haste e deixam o tubo deslizar) ou colado? Se não tiver certeza, rode os dois: muda C.
- **Pré-carga:** Bolt Pretension nos tirantes (200 N·m ≈ 50 kN por tirante com K = 0,2).
- **Material:** P110 nos tubos (E ≈ 205 GPa, ν ≈ 0,29); AISI 304 nos flanges.

## Montagem no Mechanical

1. **Sistema de coordenadas cilíndrico** com o eixo Z no eixo dos tubos. Neste sistema, X é radial e Z é axial.
2. **Named Selections** das faces molhadas, 12 no total. Os mesmos nomes viram os arquivos:

   | Nome | Face |
   |---|---|
   | `A_int` | externa do tubo central |
   | `A_ext` | interna do revestimento 1 |
   | `A_sup` / `A_inf` | faces dos flanges (ou chapas) que fecham A em cima e embaixo |
   | `B_int`, `B_ext`, `B_sup`, `B_inf` | idem para B |
   | `C_int`, `C_ext`, `C_sup`, `C_inf` | idem para C |

3. **Passos de carga** (Analysis Settings → Number of Steps = 5):

   | Passo | Pré-carga | Pressão (aplicada em todas as faces do anular) |
   |---|---|---|
   | 1 | Load | nenhuma (referência) |
   | 2 | Lock | 100 bar em A |
   | 3 | Lock | 100 bar em B (A volta a 0) |
   | 4 | Lock | 100 bar em C |
   | 5 | Lock | 100 bar no tubo central |

   As pressões entram por tabela de passos (Tabular Data), uma carga de pressão por anular.
4. Resolva.

## Exportação (a parte tediosa)

Para cada passo, numa pasta própria (`ref` = passo 1, `carga_A`, `carga_B`, `carga_C`, `carga_tubo`):
- **Directional Deformation, eixo X do sistema cilíndrico**, escopo `A_int` → Display Time no fim do passo → botão direito → **Export → Export Text File** → `A_int.txt`. Repita para `A_ext`, `B_int`, `B_ext`, `C_int`, `C_ext`.
- **Directional Deformation, eixo Z**, em `A_sup`, `A_inf`, `B_sup`, `B_inf`, `C_sup`, `C_inf` → `A_sup.txt` etc.

São 12 arquivos por passo, 60 no total. Se der muito clique, me mande o `ds.dat` (Tools → Write Input File): escrevo um bloco de comandos APDL que exporta tudo de uma vez.

## Conta

```text
python integrar_dV.py --ref ref --caso A=carga_A --caso B=carga_B --caso C=carga_C --caso tubo=carga_tubo --dp_bar 100
```

A saída tem a matriz C [1/Pa] e, ao lado, a de Lamé (só tubos). Referência de Lamé, a diagonal: A 1,28e-10, B 2,50e-10, C 3,39e-10 1/Pa. Com flanges e tirantes deve sair maior.

## Me mande

A saída do script e a pasta de exportações (ou o `ds.dat`).
