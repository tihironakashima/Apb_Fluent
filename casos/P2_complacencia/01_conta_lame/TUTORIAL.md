# Pergunta 2 · 01 · A conta de Lamé com as temperaturas do TCC

**Para que serve.** Ver, sem ANSYS, quanto o inchamento dos tubos muda a pressão. Para cada um dos 9 ensaios do TCC, com o ΔT medido de cada anular:

| Coluna | O que é |
|---|---|
| medido | ΔP do ensaio (Tabelas 11 e 14 do TCC) |
| rígido | água pura em volume rígido (o que a UDF do Fluent faz) |
| rígido+ar | idem, com ar livre (padrão 0,5 %) |
| Lamé+dilatação | água + inchamento dos tubos + dilatação do aço |

## Rodar (na raiz do repositório)

```text
python tools/checar_pressao_ensaios.py
python tools/checar_pressao_ensaios.py --ar 0.15 0.04 0.04
```

O segundo comando usa as frações de ar do modelo Python.

## O que esperar

- **Rígido:** 25–55 % acima do medido.
- **Lamé + dilatação:** 4–15 % acima.
- **Ar 0,5 %** com P0 baixo: derruba muito a pressão (A do ensaio 1: de 180 para 67 bar). Por isso 0,5 % não pode ser o ar real da bancada, que foi enchida com vácuo.
- **No fim**, a matriz de complacência dos tubos (1/Pa).

## Limites (está no topo do script)

- Usa o ΔT de dois termopares como se fosse a média do anular.
- Água pura, não etilenoglicol 5 %.
- ΔT do aço estimado pelos fluidos vizinhos.
- Sem flanges, tirantes e vedações. É isso que os passos 02 e 03 acrescentam.

## Me mande

Nada, a não ser que algo pareça estranho. É para você ver a ordem de grandeza.
