# fluent/ (v2 — a criar)

Pacotes B0, P1 e P2 do `docs/ROTEIRO.md`. Estrutura prevista:

```text
malha/        gerador de malha 2D axisimétrica (.msh ASCII) com refino de parede
udf/          fontes .c.in (pressão, empuxo β(T), perfis medidos, gelo)
preparar/     gerador de casos v2 (edita o modelo .cas salvo pela interface)
journals/     .jou de preparação, rodada e exportação
pos/          sessões CFD-Post e scripts de extração de h/Nu
verificacao/  casos de verificação (cavidade de de Vahl Davis, tubo com Nu = 3,66, Kowalewski & Rebow)
rodadas/      .trn e CSV de monitor das rodadas que você fizer no ANSYS (pequenos)
```
