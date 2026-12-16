# Pergunta 5 · 01 · Quanto o fluido muda o APB?

**Ideia.** Em volume rígido, a pressão sobe β/κ bar por grau. β é a expansão térmica e κ a compressibilidade. Fluidos com β/κ diferente dão APB diferente para o mesmo aquecimento. O script compara fontes de propriedades lado a lado.

**Testado aqui:**
- com a tabela de água, o ΔP rígido do ensaio 1 (anular A) dá 179,6 bar, o mesmo das outras contas;
- uma pasta sintética no formato de saída do `Generate_tables.py`, feita da mesma tabela na grade padrão (50 × 50, 0–250 °C), dá ΔP rígido de 179,8 bar e β a 40 °C 3 % menor: é o efeito da grade grossa (ver `../LEIA.md`);
- pontos com gás nessa pasta (acima de 100 °C a 1 bar) são recusados;
- o CoolProp não está instalado aqui, então as fontes `coolprop:` e `meg:` ainda não foram testadas.

## Fontes possíveis

| Escreva | O que usa |
|---|---|
| `tabela:` | A água do pacote (`comum/agua_TP.csv`) |
| `coolprop:Water` | CoolProp direto (IAPWS-95) |
| `meg:0.05` | Etilenoglicol 5 % vol. Ver a hipótese abaixo |
| `wbp:<pasta>` | Saída do `Generate_tables.py` (`results\<rótulo>`), ou o cache do `wellbore.py` do modelo Python |

**Hipótese do `meg:`.** O CoolProp dá a densidade do MEG só a 1 atm. A variação com a pressão é emprestada da água:

ρ(T, p) = ρ_MEG(T, 1 atm) · ρ_água(T, p) / ρ_água(T, 1 atm)

Para 5 % deve ser razoável, mas é hipótese: o ideal é medir β e κ da mistura (o ensaio P–V da Pergunta 2 dá κ).

## Gerar as tabelas do WellboreProps (no seu ambiente, com o WellboreProps instalado)

No `Generate_tables.py`, troque a linha do laço pelos rótulos que quer, por exemplo:

```python
for label in ["Water", "FCBA_9ppg", "Seawater_8.34ppg"]:
```

Para a bancada, use também a grade fina do `../LEIA.md`. Cada rótulo vira uma pasta `results\<rótulo>`. Comece por `Water`: comparar `wbp:...\Water` com `tabela:` (IAPWS-95) confere o próprio WellboreProps.

## Rodar (nesta pasta)

```text
python comparar_fluidos.py tabela: coolprop:Water meg:0.05
python comparar_fluidos.py tabela: wbp:C:\caminho\results\Water wbp:C:\caminho\results\FCBA_9ppg
python comparar_fluidos.py tabela: meg:0.05 --T0_C 19.96 --P0_bar_g 0.92 --dT 47.49
```

O último comando usa o cenário do ensaio 6, anular A.

**Saída:** uma tabela no console (β, κ e β/κ a 40 °C e 100 bar, mais o ΔP rígido do cenário), `comparar_fluidos.csv` e um gráfico `comparar_fluidos.png` de β/κ × T.

## Me mande

A saída do console com `tabela: coolprop:Water meg:0.05`. A diferença entre água e MEG 5 % diz se vale a pena trocar o fluido nas outras contas.
