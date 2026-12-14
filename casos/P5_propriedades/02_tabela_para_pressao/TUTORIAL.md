# Pergunta 5 · 02 · Usar outro fluido na conta da pressão

**Ideia.** A UDF e o `pressao_por_fora.py` leem o líquido de uma tabela (ρ, cp, μ e k em função de T e p). Este script gera essa tabela a partir do CoolProp, do MEG ou do WellboreProps. Aí é só apontar para ela.

**Testado aqui:** uma pasta sintética no formato do WellboreProps, feita da tabela de água, volta idêntica, número a número.

## 1. Gerar a tabela (nesta pasta)

```text
python gerar_tabela_apb.py meg:0.05 ../../comum/meg05_TP.csv
python gerar_tabela_apb.py wbp:C:\caminho\do\cache\<hash> ../../comum/wbp_fcba_TP.csv
```

- Para o WellboreProps, a pasta é a que o `wellbore.py` do modelo Python cria (um subdiretório com nome de hash, com `temperature_density.csv` etc.). A grade de T e p é a que você pediu ao gerar. O `wellbore.py` só aceita líquido monofásico.
- Para `meg:` e `coolprop:`, a grade é a da água do pacote: 10–95 °C, 1–1000 bar.

## 2. Usar na pressão calculada por fora (o mais simples)

Na pasta de um caso do Fluent já rodado:

```text
python ../../comum/pressao_por_fora.py P1_ens06_monitor.csv --ensaio 6 --tabela ../../comum/meg05_TP.csv
```

As temperaturas continuam as do CFD (calculadas com água). Para um fluido parecido com água, como o MEG 5 %, a diferença nas temperaturas é pequena. Para uma lama, não: aí entra o passo seguinte.

## 3. Usar dentro da UDF (um caso de cada vez)

No `.c` do caso, troque a linha `#define APB_TABLE_PATH "../../comum/agua_TP.csv"` pelo novo arquivo e leia o `iniciar.jou` de novo (ele recompila).

**Atenção:** isso muda só a pressão da UDF. As propriedades térmicas que o Fluent usa nos anulares continuam as da água. Trocar essas também é o passo seguinte: me peça quando chegar lá.

## Me mande

O nome do fluido e os parâmetros que você usou no WellboreProps, para eu registrar a origem da tabela em `docs/decisoes.md`.
