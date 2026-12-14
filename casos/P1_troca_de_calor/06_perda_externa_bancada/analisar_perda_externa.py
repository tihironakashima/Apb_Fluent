"""Ensaio de perda externa em regime permanente (sem vazão, manta ligada).

Em regime permanente, toda a potência da manta sai pelas superfícies externas
(manta + flanges). Para cada configuração (aberto, enclausurado, exaustão):
    UA = P_manta / (T_sup_media − T_amb)                  [W/K]
    T_sup_media = média ponderada por área: manta 0,260 m², flanges 0,571 m²
                  (áreas da malha v1: ext_manta e ext_flange)
    h_total = UA / A_total;  h_rad = ε σ (T_s² + T_a²)(T_s + T_a)  (cada superfície)
    h_conv ≈ h_total − h_rad_medio
Hipóteses: perda pelas mangueiras e conexões desprezada; T_amb = média sup/inf.
ε são entradas (padrão: silicone 0,9; inox usinado 0,3 — CONFIRMAR).

Entrada: CSV no formato de modelo_regime_permanente.csv.
Uso: python analisar_perda_externa.py registro.csv [--eps_manta 0.9 --eps_flange 0.3]

Modo resfriamento (mais rápido que esperar o regime permanente, que leva ~1 dia):
    python analisar_perda_externa.py --resfriamento serie.csv --C_total_kJ_K 150
serie.csv com colunas t_s, T_media_C, T_amb_C (T_media = média dos 6 termopares
dos anulares, por exemplo). Ajusta ln(T − T_amb) = a − t/τ na parte final
(depois de --descartar_h horas) e dá UA = C_total/τ. C_total é a capacidade
térmica da seção (aço + fluidos), estimada à parte (~150 kJ/K pelas massas).
"""
import argparse
import csv

SIGMA = 5.670374e-8
A_MANTA, A_FLANGE = 0.260, 0.571  # m2


def hrad(eps, Ts, Ta):
    return eps * SIGMA * (Ts ** 2 + Ta ** 2) * (Ts + Ta)


ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('registro', nargs='?')
ap.add_argument('--resfriamento', help='CSV com t_s, T_media_C, T_amb_C')
ap.add_argument('--C_total_kJ_K', type=float, default=150.0)
ap.add_argument('--descartar_h', type=float, default=1.0, help='horas iniciais ignoradas no ajuste')
ap.add_argument('--eps_manta', type=float, default=0.9)
ap.add_argument('--eps_flange', type=float, default=0.3)
a = ap.parse_args()
if a.resfriamento:
    import math
    ts, ys = [], []
    for r in csv.DictReader(open(a.resfriamento, encoding='utf-8')):
        t, dT = float(r['t_s']), float(r['T_media_C']) - float(r['T_amb_C'])
        if t >= a.descartar_h * 3600 and dT > 0.5:
            ts.append(t)
            ys.append(math.log(dT))
    n = len(ts)
    if n < 10:
        raise SystemExit('Poucos pontos depois do descarte (precisa > 10 com ΔT > 0,5 K).')
    mt, my = sum(ts) / n, sum(ys) / n
    incl = sum((t - mt) * (y - my) for t, y in zip(ts, ys)) / sum((t - mt) ** 2 for t in ts)
    tau = -1 / incl
    print('τ = %.0f s (%.2f h); UA = C_total/τ = %.2f W/K (C_total = %.0f kJ/K)' % (tau, tau / 3600, a.C_total_kJ_K * 1e3 / tau, a.C_total_kJ_K))
    raise SystemExit
if not a.registro:
    raise SystemExit('Informe o CSV de regime permanente ou --resfriamento.')
print('%-22s %7s %8s %8s %8s %8s %8s' % ('configuração', 'P [W]', 'UA [W/K]', 'h_tot', 'h_rad', 'h_conv', '[W/m²K]'))
for r in csv.DictReader(open(a.registro, encoding='utf-8')):
    P = float(r['P_manta_W'])
    Tm = float(r['T_manta_C']) + 273.15
    Tf = 0.5 * (float(r['T_flange_sup_C']) + float(r['T_flange_inf_C'])) + 273.15
    Ta = float(r['T_amb_C']) + 273.15
    Ts = (A_MANTA * Tm + A_FLANGE * Tf) / (A_MANTA + A_FLANGE)
    UA = P / (Ts - Ta)
    htot = UA / (A_MANTA + A_FLANGE)
    hr = (A_MANTA * hrad(a.eps_manta, Tm, Ta) + A_FLANGE * hrad(a.eps_flange, Tf, Ta)) / (A_MANTA + A_FLANGE)
    print('%-22s %7.1f %8.2f %8.2f %8.2f %8.2f' % (r['configuracao'], P, UA, htot, hr, htot - hr))
