# Pergunta 2 — Quanto a bancada cede? E como comparar com o poço?

**Em palavras simples.** A água é muito dura: para comprimir 1 %, precisa de ~220 bar. Então qualquer folga que apareça derruba a pressão:
- os tubos incham alguns micrômetros;
- os flanges se afastam;
- os tirantes esticam;
- tem uma bolha de ar.

"Complacência" é quanto o volume de cada anular aumenta por bar.

**Por que importa.** Com as temperaturas medidas no TCC, a conta de volume rígido dá 25–55 % mais pressão do que a medida. Incluindo o inchamento dos tubos (Lamé), a diferença cai para 4–15 %.

## Passos

| Passo | O quê | Estado |
|---|---|---|
| `01_conta_lame` | Fórmula de Lamé com as temperaturas do TCC: rígido × com tubos × medido | Pronto (roda já) |
| `02_ensaio_PV_bancada` | Injetar volume conhecido e ler as três pressões | Pronto (procedimento + script) |
| `03_modelo_3D` | Seu modelo com tirantes e pré-carga: 100 bar num anular de cada vez | Aguarda seu modelo |
| `04_bancada_x_poco` | Pressão adimensional da bancada e de um trecho do poço | Pronto; aguarda os raios do poço |

Os três jeitos de medir a complacência (fórmula, 3D e ensaio) servem para um conferir o outro.

## Pressão adimensional (para comparar com o poço)

Se a bancada fosse rígida, a subida de pressão seria β·ΔT/κ. Define-se:

**Π = pressão real / pressão rígida = κ·Δp / (β·ΔT)**

Π depende só de quanto os tubos cedem em relação à compressibilidade da água, Λ = C/κ. Bancada e poço com o mesmo Π respondem igual em pressão.

Na bancada, com Lamé e o mesmo ΔT nos três anulares: **Π ≈ 0,98 (A), 0,92 (B), 0,71 (C)**. O anular C é o que mais "perde" pressão, porque o revestimento externo só tem ar do lado de fora.

## Duas observações sobre as fórmulas

- **Bancada × poço.** No poço, tubo longo e sem deformação axial: deformação plana, a hipótese do Halal–Mitchell. Na bancada, os tubos deslizam nas gaxetas: tensão plana. A tensão plana dá a bancada ~8 % mais flexível. O modelo Python usa deformação plana também para a bancada.
- **ApbModel atual confere com Lamé.** `hoop_strain_coefficients` (em `mechanics.py`) bate com Lamé em deformação plana até o arredondamento da máquina (2 × 10⁻¹⁶), para pressão interna e externa, nas duas faces. Conferido em 13/12/2026.
  - A versão antiga (`apb_ann_coef`, 28/09) tinha o termo em ν² com sinal trocado nos coeficientes de pressão externa: +2 a +7 % na complacência da bancada. A opção `--como_mechanics_28set` do passo 04 ainda mostra essa diferença, só para referência.
  - Para reproduzir o ApbModel atual neste repositório, use `"estado": "deformacao_plana"` no `bancada.json`. O que falta no ApbModel é a opção de tensão plana para a bancada.
