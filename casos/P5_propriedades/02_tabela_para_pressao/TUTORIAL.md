# Pergunta 5 · 02 · Usar outro fluido na conta da pressão

**Ideia.** A UDF e o `pressao_por_fora.py` leem o líquido de uma tabela (ρ, cp, μ e k em função de T e p). Este script gera essa tabela a partir do CoolProp, do MEG ou do WellboreProps. Aí é só apontar para ela.

**Testado aqui:**
- uma pasta sintética no formato do cache do modelo Python volta idêntica, número a número;
- uma no formato do `Generate_tables.py` (0–250 °C, com gás acima de 100 °C a 1 bar) é cortada em 95 °C e gera 19 T × 25 p;
- pedindo `--Tmax_C 120`, o script para e explica que a grade passou para o gás;
- o leitor C da UDF aceita a tabela gerada.

## 1. Gerar a tabela (nesta pasta)

```text
python gerar_tabela_apb.py meg:0.05 ../../comum/meg05_TP.csv
python gerar_tabela_apb.py wbp:C:\caminho\results\FCBA_9ppg ../../comum/wbp_fcba9_TP.csv
```

- **Para o WellboreProps,** a pasta é a `results\<rótulo>` que o `Generate_tables.py` cria (ou o cache do `wellbore.py`). Usa a grade que você pediu ao gerar, cortada em `--Tmax_C` (padrão 95 °C) e `--Pmax_bar` (padrão 1000 bar), porque a tabela da UDF só pode ter líquido.
- **A UDF interpola linearmente na grade.** Com a grade padrão de 5 K, gere de preferência a grade fina sugerida no `../LEIA.md`.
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
