# Pergunta 1 · 06 · Perda externa na bancada: aberto, enclausurado, com exaustão

**Pergunta.** Quantos W/K a bancada perde para o ambiente em cada configuração? É o número que o CFD externo e o modelo simplificado têm que reproduzir. Com isso, o modelo 2D pode trocar a zona de ar por uma condição de contorno calibrada.

## Dois jeitos (comece pelo 1)

### 1. Resfriamento (uma noite por configuração)

1. Aqueça a seção (circulação quente e/ou manta) até ~50 °C e desligue tudo. Feche as válvulas do tubo central: sem vazão.
2. Deixe esfriando de um dia para o outro, registrando no LabVIEW como sempre.
3. Monte um CSV com `t_s`, `T_media_C` (média dos 6 termopares dos anulares) e `T_amb_C` (média sup/inf).
4. Rode:
   ```text
   python analisar_perda_externa.py --resfriamento serie.csv --C_total_kJ_K 150 --descartar_h 1
   ```
   O script ajusta a parte final do resfriamento, dá a constante de tempo τ e UA = C_total/τ. C_total ≈ 150 kJ/K é estimativa: aço ~200 kg × ~0,48 kJ/(kg K), mais ~12,3 L de fluido. Refinamos com as massas reais.
5. Repita para aberto, enclausurado e enclausurado com exaustão. Tamb deve ficar o mais estável possível.

### 2. Regime permanente (mais longo: τ ≈ 8 h, então ~1 dia)

Sem vazão, manta a potência constante **medida com wattímetro** (ex.: 100 W) até as temperaturas pararem de subir. Preencha `modelo_regime_permanente.csv` e rode:

```text
python analisar_perda_externa.py registro.csv --eps_manta 0.9 --eps_flange 0.3
```

Sai UA, h total e a separação aproximada em radiação e convecção. As emissividades são hipóteses: silicone ~0,9; inox usinado ~0,1–0,3. Se puder, meça com um termômetro infravermelho com ε ajustável contra um termopar.

Ambos os modos foram testados com dados sintéticos.

## Anote também

Dimensões do enclausuramento, área das aberturas, modelo e vazão do ventilador (se tiver anemômetro, a velocidade na saída), distâncias da seção até as paredes.

## Me mande

Os CSVs e a saída do script, por configuração, mais as dimensões acima.
