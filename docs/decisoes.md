# Registro de decisões

Uma entrada por decisão de modelagem ou de método. Mais recente no topo.

Modelo:

```text
## AAAA-MM-DD — título curto
Pacote: B0 | P1 | P2 | P3 | P4 | S
Decisão: o que foi escolhido.
Alternativas: o que mais foi considerado.
Motivo: números, referências, resultados que justificam.
Consequência: o que muda nos arquivos / o que fica pendente.
```

## 2026-12-12 — Escopo reduzido a quatro pacotes ANSYS
Pacote: todos
Decisão: ANSYS só para (P1) troca de calor, (P2) congelamento, (P3) complacência, (P4) segurança; o resto no simplificado.
Alternativas: roteiro com 12 fases (acoplamento completo, fluidos customizados no Fluent, gás no Fluent, 3D externo).
Motivo: evitar abandono no meio; cada pacote entrega um número útil sozinho.
Consequência: acoplamento completo no Fluent (líquido compressível/FSI) fora do escopo; deformações de 10–125 µm não afetam o escoamento.

## 2026-12-12 — Pressão dos anulares por balanço de massa com complacência, não por líquido compressível no Fluent
Pacote: P3, P4
Decisão: manter a pressão calculada pela UDF (ou em Python) com matriz de complacência C e dilatação D.
Alternativas: UDRGM/densidade compressível no Fluent + System Coupling.
Motivo: pressão praticamente uniforme por anular (tempo acústico ~0,2 ms ≪ passo); volume rígido superestima ΔP em 25–55 % e Lamé + dilatação traz para 4–15 % (estimativa em `docs/revisao_v1.md`, R1).
Consequência: C e D vêm da P3 (analítico, APDL e ensaio P–V).
