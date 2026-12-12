"""Checagem rápida do modelo de pressão com as temperaturas MEDIDAS do TCC.

Para cada ensaio de dados/ensaios_tcc.csv calcula o ΔP de três formas:
  1) água pura em volume rígido (o que a UDF v1 faz);
  2) idem com ar livre inicial (fração volumétrica em T0/P0);
  3) água + complacência radial dos tubos (Lamé, estado plano de tensões,
     extremidades livres) + dilatação térmica radial do aço.
e compara com o ΔP medido.

LIMITAÇÕES (é uma estimativa de ordem de grandeza, não validação):
- usa ΔT de dois termopares como se fosse a média volumétrica do anular;
- água pura, não etilenoglicol 5 %;
- ΔT do aço ARBITRADO a partir dos ΔT dos fluidos vizinhos (ver dT_aco);
- não inclui flanges, tirantes, vedações nem volumes mortos das linhas;
- E e nu típicos de aço (P110: confirmar).

Uso (na raiz):
    python tools/checar_pressao_ensaios.py
    python tools/checar_pressao_ensaios.py --ar 0.15 0.04 0.04 --saida resultados/checagem.csv
Requer numpy e scipy.
"""
from pathlib import Path
import argparse
import csv
import numpy as np
from scipy.interpolate import RegularGridInterpolator
from scipy.optimize import brentq, fsolve

RAIZ = Path(__file__).resolve().parents[1]
R_AR = 287.05
# Raios [m]: (interno, externo) do tubo central e dos revestimentos 1, 2, 3 (TCC, Tab. 2)
TUBOS = [(16.51e-3, 24.13e-3), (45.06e-3, 50.80e-3), (81.99e-3, 88.90e-3), (123.95e-3, 136.53e-3)]


class Agua:
    def __init__(self, caminho):
        linhas = [l for l in open(caminho, encoding='ascii') if not l.startswith('#')]
        d = np.array([[float(v) for v in l.split(',')] for l in linhas[1:]])
        self.T, self.P = np.unique(d[:, 0]), np.unique(d[:, 1])
        self.f = RegularGridInterpolator((self.T, self.P), d[:, 2].reshape(len(self.T), len(self.P)))

    def __call__(self, t, p):
        pc = min(max(p, self.P[0]), self.P[-1])
        # fora da tabela: extensão linear com kappa ~ 4.5e-10 1/Pa só para o
        # solver não quebrar; resultados fora de 1..1000 bar são marcados.
        return float(self.f([[t, pc]])[0]) * (1 + 4.5e-10 * (p - pc))


def rigido(agua, T0, P0, T1, a0=0.0):
    rw0, ra0 = agua(T0, P0), P0 / (R_AR * T0)
    yg = a0 * ra0 / ((1 - a0) * rw0 + a0 * ra0)
    rho0 = (1 - a0) * rw0 + a0 * ra0
    f = lambda p: 1 / ((1 - yg) / agua(T1, p) + yg * R_AR * T1 / p) - rho0
    try:
        return brentq(f, 1e5, 999e5)
    except ValueError:
        return float('nan')  # sem raiz entre 1 e 1000 bar (ex.: cairia abaixo de 1 bar)


def u_lame(a, b, pi, pe, r, E, nu):
    """Deslocamento radial, estado plano de tensões (sigma_z = 0)."""
    A = (pi * a * a - pe * b * b) / (b * b - a * a)
    B = (pi - pe) * a * a * b * b / (b * b - a * a)
    return r / E * ((1 - nu) * A + (1 + nu) * B / r ** 2)


def dV_rel(dp, dT_aco, E, nu, alpha):
    """dV/V dos três anulares para Δp=[A,B,C] (Pa) e ΔT dos 4 tubos (K)."""
    pin = [0.0, dp[0], dp[1], dp[2]]
    pout = [dp[0], dp[1], dp[2], 0.0]
    out = []
    for k in range(3):
        Ri, Ro = TUBOS[k][1], TUBOS[k + 1][0]
        ui = u_lame(*TUBOS[k], pin[k], pout[k], Ri, E, nu) + alpha * dT_aco[k] * Ri
        uo = u_lame(*TUBOS[k + 1], pin[k + 1], pout[k + 1], Ro, E, nu) + alpha * dT_aco[k + 1] * Ro
        out.append(2 * (Ro * uo - Ri * ui) / (Ro ** 2 - Ri ** 2))
    return np.array(out)


def com_estrutura(agua, T0, P0, dT, dT_aco, E, nu, alpha):
    def res(pbar):
        p = np.asarray(pbar) * 1e5
        dv = dV_rel(p - P0, dT_aco, E, nu, alpha)
        return [agua(T0[i] + dT[i], p[i]) * (1 + dv[i]) / agua(T0[i], P0[i]) - 1 for i in range(3)]
    chute = [P0[i] / 1e5 + 6.0 * dT[i] for i in range(3)]
    return np.array(fsolve(res, chute, xtol=1e-12)) * 1e5


def dT_aco(dT):
    """Hipótese grosseira para o ΔT médio de cada tubo (substituir por médias do CFD)."""
    return [1.05 * dT[0], 0.5 * (dT[0] + dT[1]), 0.5 * (dT[1] + dT[2]), 0.9 * dT[2]]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--ensaios', type=Path, default=RAIZ / 'dados' / 'ensaios_tcc.csv')
    ap.add_argument('--agua', type=Path, default=RAIZ / 'legacy' / 'APB_Desacoplado' / 'comum' / 'agua_TP.csv')
    ap.add_argument('--ar', type=float, nargs=3, default=[0.5, 0.5, 0.5], metavar=('A', 'B', 'C'),
                    help='ar livre inicial em %% vol para a coluna "rígido+ar" (padrão: 0,5 da v1)')
    ap.add_argument('--E', type=float, default=205e9, help='módulo de Young [Pa]')
    ap.add_argument('--nu', type=float, default=0.29)
    ap.add_argument('--alpha', type=float, default=12e-6, help='dilatação linear do aço [1/K]')
    ap.add_argument('--saida', type=Path)
    a = ap.parse_args()
    agua = Agua(a.agua)
    linhas = []
    print('ΔP [bar]: medido | rígido | rígido+ar | Lamé+dilatação   (estimativa; ver limitações no topo)')
    for e in csv.DictReader(open(a.ensaios, encoding='utf-8')):
        T0 = [float(e['T0_%s_C' % x]) + 273.15 for x in 'ABC']
        P0 = np.array([float(e['P0_%s_bar_g' % x]) * 1e5 + 101325 for x in 'ABC'])
        dT = [float(e['dT_%s_C' % x]) for x in 'ABC']
        med = [float(e['dP_%s_bar' % x]) for x in 'ABC']
        rig = [(rigido(agua, T0[i], P0[i], T0[i] + dT[i]) - P0[i]) / 1e5 for i in range(3)]
        ar = [(rigido(agua, T0[i], P0[i], T0[i] + dT[i], a.ar[i] / 100) - P0[i]) / 1e5 for i in range(3)]
        est = (com_estrutura(agua, T0, P0, dT, dT_aco(dT), a.E, a.nu, a.alpha) - P0) / 1e5
        txt = ' | '.join('%s %7.1f %7.1f %7.1f %7.1f' % (x, med[i], rig[i], ar[i], est[i]) for i, x in enumerate('ABC'))
        print('ensaio %s (%s %s °C, %s L/min): %s' % (e['ensaio'], e['operacao'], e['Tin_nom_C'], e['Q_nom_Lmin'], txt))
        for i, x in enumerate('ABC'):
            linhas.append(dict(ensaio=e['ensaio'], anular=x, dP_medido_bar=med[i], dP_rigido_bar=rig[i],
                               dP_rigido_ar_bar=ar[i], dP_lame_bar=est[i]))
    # Complacência para referência
    C = np.array([dV_rel(np.eye(3)[j] * 1e5, [0, 0, 0, 0], a.E, a.nu, a.alpha) / 1e5 for j in range(3)]).T
    print('\nMatriz de complacência radial dV_i/V_i por dp_j [1/Pa] (Lamé, estado plano de tensões):')
    print(np.array2string(C, formatter={'float': lambda v: '%9.2e' % v}))
    print('"nan" = sem raiz entre 1 e 1000 bar (o líquido rígido cairia abaixo de 1 bar).')
    if a.saida:
        a.saida.parent.mkdir(parents=True, exist_ok=True)
        with open(a.saida, 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=list(linhas[0]))
            w.writeheader()
            w.writerows(linhas)


if __name__ == '__main__':
    main()
