# Pergunta 3 — Dá para operar com segurança?

**Em palavras simples.** A pressão dos anulares empurra os flanges para fora (quem segura são os tirantes) e aperta ou estufa os tubos. Queremos a margem de cada peça nos piores casos.

## O que as contas já mostram (passo 01)

- **Força nos flanges.** ~1 MN no fim do ensaio 6 (cerca de 100 toneladas-força); ~1,6 MN com 400 bar nos três anulares (o ajuste das válvulas de alívio). Isso é mais que a pré-carga de 200 N·m segura: a junta abre e os tirantes levam a carga toda. **Falta saber quantos tirantes são e de que classe.**
- **Revestimento 2.** Com C a 400 bar e B vazio, a fórmula de colapso da norma API dá ~205 bar: fator ≈ 0,5. A norma é para tubo longo, e o tubo curto preso nas pontas aguenta mais. Até conferir no 3D, **não pressurize C com B vazio.**
- **Revestimento 3** a 400 bar por dentro: ruptura pela API em 611 bar (fator ≈ 1,5).

## Passos

| Passo | O quê | Estado |
|---|---|---|
| `01_contas_rapidas` | Tirantes (força, junta), tubos (von Mises e API 5C3) | Pronto; preencher nº e classe dos tirantes |
| `02_tensoes_3D` | Seu modelo 3D com os casos de carga LC1–LC6 | Aguarda seu modelo |

O caso LC6 (congelamento) vem da Pergunta 4.
