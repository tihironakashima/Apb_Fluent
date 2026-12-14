# Pergunta 2 · 02 · Ensaio P–V na bancada (complacência medida)

**Pergunta.** Quanto a bancada "cede" de verdade, somando aço, flanges, tirantes, vedações, linhas, manômetros e ar? É o número que fecha a pressão, e serve para conferir o modelo 3D.

**Ideia.** Com tudo em temperatura constante, injetar volumes conhecidos num anular com a bomba manual e ler as três pressões. O anular injetado dá a compressibilidade efetiva; os vizinhos, fechados, mostram o acoplamento pelos revestimentos.

## Segurança

- Pressão máxima do ensaio: **100–150 bar**, bem abaixo das válvulas de alívio (400 bar).
- Lembre do colapso do revestimento 2 (`P3_seguranca/01_contas_rapidas`): **não deixe C muito acima de B**. Com B a 0, mantenha C abaixo de ~100 bar.
- Siga os procedimentos do laboratório para pressurização.

## Preparação

1. **Volume por curso da bomba:** bombeie 10 cursos num béquer sobre a balança e divida (mL/curso). Repita três vezes.
2. **Volume das linhas** de cada anular (tubos 1/4", válvulas, manômetro, transdutores): estime pelo desenho ou encha e meça. Entra como `--V_linhas_mL`.
3. Bancada parada há horas, sem vazão, manta desligada: as temperaturas de A, B e C devem variar menos de 0,2 °C durante o ensaio.

## Procedimento (para A; depois B; depois C)

1. Os três anulares cheios, fechados, a uma pressão inicial baixa e conhecida (ex.: 5–10 bar). Anote P_A, P_B, P_C e as temperaturas.
2. Injete N cursos em A (ex.: o que der ~10 bar), espere estabilizar (2–5 min) e anote o volume acumulado e as três pressões e temperaturas.
3. Repita até ~100 bar em A (6–10 pontos).
4. Volte A à pressão inicial (drenagem controlada) antes de passar para B.
5. **Repetição para gás dissolvido:** num dos anulares, deixe a ~100 bar por 2–4 h com volume constante e anote a pressão a cada 15 min. Se a pressão cair sem variar a temperatura, é gás dissolvendo (ou vazamento: confira as vedações).

Registre em `modelo_registro_pv.csv`, uma linha por leitura estável, começando por volume 0 em cada série.

## Conta

```text
python analisar_pv.py registro.csv --V_linhas_mL <A> <B> <C>
```

Sai, por anular:
- a compressibilidade efetiva κ_ef;
- quanto dela não é água pura;
- as seis complacências cruzadas, que dá para comparar com Lamé e com o seu modelo 3D.

O script foi testado com dados sintéticos gerados a partir de uma matriz conhecida: recupera κ_ef e C exatos.

## Me mande

O CSV preenchido e a saída do script.
