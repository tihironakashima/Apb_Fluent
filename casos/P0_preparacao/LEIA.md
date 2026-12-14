# Preparação — o pacote roda no seu Fluent?

Um passo só, antes de tudo: compilar a UDF, inicializar e rodar 60 s do exemplo padrão do pacote v1. Se isso funcionar, todos os casos do Fluent das outras perguntas vão funcionar do mesmo jeito.

Também serve para medir quanto tempo um passo de tempo leva na sua máquina, e com isso estimar os casos de horas.

| Passo | O quê | Estado |
|---|---|---|
| `01_fumaca_v1` | 60 s de produção a 50 °C | Pronto |

## Como o APB é calculado nos casos do Fluent

A pressão dos anulares é calculada por uma **UDF**, a cada passo de tempo:
1. O Fluent resolve só a parte térmica (temperaturas e escoamento).
2. No fim de cada passo, a UDF pega a temperatura de cada célula de A, B e C.
3. Ela procura a pressão que mantém a massa de cada anular constante, com a água da tabela IAPWS-95 e o ar livre, se houver.
4. A pressão vai para um CSV e para um campo do Fluent (UDM).

Três hipóteses estão embutidas aí:
- **Volume rígido.** Por isso a pressão da UDF sai alta (ver Pergunta 2).
- **A pressão não volta para o Fluent.** Não muda as propriedades nem as temperaturas: é o "desacoplado".
- **Um P0 só para os três anulares** (limitação do pacote v1).

Por isso cada caso também traz a **pressão calculada por fora** (`comum/pressao_por_fora.py`): mesmas temperaturas do CFD, com P0 de cada anular e o inchamento dos tubos (Lamé).
