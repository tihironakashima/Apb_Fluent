# Pergunta 2 · 04 · Bancada × poço: pressão adimensional

**Para que serve.** Pôr a bancada e um trecho do poço na mesma régua. Para cada um, calcula:
- **Λ = C/κ:** quanto os tubos cedem, comparado com a compressibilidade da água;
- **Π:** quanto da pressão "rígida" aparece de verdade, para o mesmo ΔT em todos os anulares.

Π = 1 é volume rígido. Π menor é mais complacente.

**Testado aqui:** com os raios da bancada em tensão plana, a matriz C é idêntica à de `tools/checar_pressao_ensaios.py`.

## Arquivos

| Arquivo | O que é |
|---|---|
| `bancada.json` | Raios do TCC (Tab. 2), tensão plana (tubos deslizam nas gaxetas), κ da água a ~30 °C e ~100 bar |
| `poco.json` | Modelo para o trecho do poço na profundidade equivalente do TCC (13,95 m, seção 5.4.3). **Os raios estão em branco:** o TCC só traz a geometria do poço em figura. Precisam vir do Martins (2022) ou do simulador do POLO |
| `comparar_bancada_poco.py` | A conta |

## Rodar (nesta pasta)

```text
python comparar_bancada_poco.py bancada.json
python comparar_bancada_poco.py bancada.json poco.json
python comparar_bancada_poco.py bancada.json --como_mechanics_28set
```

O terceiro compara com os coeficientes da versão antiga do `mechanics.py` (28/09), que tinha um erro de sinal já corrigido no ApbModel atual (ver `../LEIA.md`). Para reproduzir o ApbModel atual, basta `"estado": "deformacao_plana"`.

## Resultado já conhecido para a bancada

| | A | B | C |
|---|---|---|---|
| Λ (diagonal) | 0,29 | 0,56 | 0,76 |
| Π | 0,98 | 0,92 | 0,71 |

## Limites

- **Tubo externo do poço:** a conta põe pressão fixa do lado de fora. No poço, cimento e formação seguram o revestimento, e o Λ real do anular externo é menor.
- **Mesmo ΔT em todos os anulares:** é uma régua para comparar, não a previsão de um ensaio.
- **Sem flanges e tirantes:** isso vem do passo 03 (seu 3D) e do 02 (ensaio).

## Me mande

Os raios do poço (preenchidos no `poco.json`) e a saída.
