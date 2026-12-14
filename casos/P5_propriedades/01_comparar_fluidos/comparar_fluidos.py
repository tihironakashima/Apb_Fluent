"""Quanto o fluido do anular muda o APB?

Para cada fonte de propriedades calcula, entre 10 e 90 °C e em 1, 100 e 300 bar:
  β = -(∂ ln ρ/∂T)_p [1/K]      expansão térmica
  κ = (∂ ln ρ/∂p)_T [1/Pa]      compressibilidade
  β/κ [bar/K]                   subida de pressão por grau em volume rígido
e o ΔP em volume rígido de um cenário (padrão: anular A do ensaio 1: 20,77 °C,
1,61 bar g, +23,91 °C).

Uso (nesta pasta):
    python comparar_fluidos.py tabela: meg:0.05 coolprop:Water wbp:<pasta_do_cache>
Fontes: ver ../fontes.py. Saída: comparar_fluidos.csv e .png (se houver matplotlib).
"""
from pathlib import Path
import argparse
import csv
import math
import sys

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))
from fontes import abrir  # noqa: E402

TAB = AQUI.parents[1] / 'comum' / 'agua_TP.csv'


def derivadas(rho, t, p):
    dt, dp = 0.5, 2e5
    b = -(math.log(rho(t + dt, p)) - math.log(rho(t - dt, p))) / (2 * dt)
    pl = max(p - dp, 1.0e5)
    k = (math.log(rho(t, p + dp)) - math.log(rho(t, pl))) / (p + dp - pl)
    return b, k


def rigido(rho, T0, P0, T1, pmax):
    alvo = rho(T0, P0)
    lo, hi = 1.0e5, pmax
    if rho(T1, lo) > alvo or rho(T1, hi) < alvo:
        return float('nan')
    for _ in range(100):
        mid = 0.5 * (lo + hi)
        if rho(T1, mid) > alvo:
            hi = mid
        else:
            lo = mid
    return 0.5 * (lo + hi)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('fontes', nargs='+')
    ap.add_argument('--T0_C', type=float, default=20.77)
    ap.add_argument('--P0_bar_g', type=float, default=1.61)
    ap.add_argument('--dT', type=float, default=23.91)
    a = ap.parse_args()
    linhas, curvas = [], {}
    T0, P0 = a.T0_C + 273.15, a.P0_bar_g * 1e5 + 101325
    print('%-62s %8s %8s %8s | ΔP rígido do cenário' % ('fonte', 'β·1e4', 'κ·1e10', 'β/κ'))
    print('%-62s %26s |' % ('', '(a 40 °C, 100 bar)'))
    for espec in a.fontes:
        f = abrir(espec, str(TAB))
        rho, (tmin, tmax, pmin, pmax) = f['rho'], f['faixa']
        curva = []
        for pbar in (1.0, 100.0, 300.0):
            for tc in range(10, 91, 5):
                t, p = tc + 273.15, max(pbar * 1e5, 1.0e5 + 2e5) if pbar == 1.0 else pbar * 1e5
                try:
                    b, k = derivadas(rho, t, p)
                except ValueError:
                    continue
                linhas.append(dict(fonte=f['descricao'], p_bar=pbar, T_C=tc, rho=rho(t, p), beta=b, kappa=k, beta_kappa_bar_K=b / k / 1e5))
                if pbar == 100.0:
                    curva.append((tc, b / k / 1e5))
        curvas[f['descricao']] = curva
        b, k = derivadas(rho, 313.15, 100e5)
        try:
            dp = (rigido(rho, T0, P0, T0 + a.dT, pmax) - P0) / 1e5
        except ValueError:
            dp = float('nan')
        print('%-62s %8.3f %8.3f %8.2f | %.1f bar' % (f['descricao'][:62], b * 1e4, k * 1e10, b / k / 1e5, dp))
    with open(AQUI / 'comparar_fluidos.csv', 'w', newline='', encoding='utf-8') as fo:
        w = csv.DictWriter(fo, fieldnames=list(linhas[0]))
        w.writeheader()
        w.writerows(linhas)
    print('Gravado comparar_fluidos.csv')
    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(7, 4))
        for nome, c in curvas.items():
            ax.plot([x for x, _ in c], [y for _, y in c], label=nome[:50])
        ax.set(xlabel='T [°C]', ylabel='β/κ [bar/K] a 100 bar', title='Subida de pressão por grau, volume rígido')
        ax.grid(alpha=.3)
        ax.legend(fontsize=7)
        fig.tight_layout()
        fig.savefig(AQUI / 'comparar_fluidos.png', dpi=150)
        print('Gravado comparar_fluidos.png')
    except ImportError:
        pass


if __name__ == '__main__':
    main()
