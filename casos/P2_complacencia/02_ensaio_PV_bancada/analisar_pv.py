"""Ensaio P–V isotérmico: compressibilidade efetiva e complacência da bancada.

Entrada: CSV no formato de modelo_registro_pv.csv (uma linha por leitura estável):
    anular_injetado, volume_injetado_mL (acumulado na série), P_A_bar_g, P_B_bar_g,
    P_C_bar_g, T_A_C, T_B_C, T_C_C
Cada série = linhas com o mesmo anular_injetado, começando da leitura sem injeção.

Contas (todas lineares; SI):
- em cada série X, para cada anular j (o injetado e os vizinhos fechados):
      κ_ef,j ΔP_j + Σ_{k≠j} C_jk ΔP_k = ΔV_inj/V_X se j = X, senão 0
  κ_ef inclui líquido, gás, aço, vedações e linhas ligadas ao anular.
- com as três séries: 9 equações para 3 κ_ef e 6 complacências cruzadas.
- κ da água pura (tabela) é subtraído para mostrar a parte "não líquido".

Uso: python analisar_pv.py registro.csv [--V_linhas_mL 30 25 25]
"""
from pathlib import Path
import argparse
import csv
import math
import sys
import numpy as np

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ / 'tools'))
from checar_pressao_ensaios import Agua  # noqa: E402

V_ANULAR = {'A': 1.3648e-3, 'B': 3.9035e-3, 'C': 7.0324e-3}  # m3, 300 mm úteis (TCC, Tab. 2)


def kappa_agua(agua, T, p):
    return (math.log(agua(T, p + 1e5)) - math.log(agua(T, p - 1e5))) / 2e5


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('registro', type=Path)
    ap.add_argument('--V_linhas_mL', type=float, nargs=3, default=[0, 0, 0], metavar=('A', 'B', 'C'),
                    help='volume de líquido nas linhas/válvulas/manômetros de cada anular')
    ap.add_argument('--agua', type=Path, default=RAIZ / 'casos' / 'comum' / 'agua_TP.csv')
    a = ap.parse_args()
    agua = Agua(a.agua)
    V = {x: V_ANULAR[x] + a.V_linhas_mL[i] * 1e-6 for i, x in enumerate('ABC')}
    linhas = list(csv.DictReader(open(a.registro, encoding='utf-8')))
    series = {x: [r for r in linhas if r['anular_injetado'].strip() == x] for x in 'ABC'}
    g, incl, cond = {}, {}, {}
    for X, rs in series.items():
        if len(rs) < 3:
            continue
        dV = np.array([float(r['volume_injetado_mL']) for r in rs]) * 1e-6
        P = {x: np.array([float(r['P_%s_bar_g' % x]) for r in rs]) * 1e5 for x in 'ABC'}
        dP = {x: P[x] - P[x][0] for x in 'ABC'}
        g[X] = np.polyfit(dP[X], dV, 1)[0] / V[X]          # (ΔV/V)/ΔP aparente
        incl[X] = {x: np.polyfit(dP[X], dP[x], 1)[0] for x in 'ABC'}
        cond[X] = (np.mean([float(r['T_%s_C' % X]) for r in rs]) + 273.15, np.mean(P[X]) + 101325)
        print('Série %s: compressibilidade aparente = %.3e 1/Pa; ΔP_vizinho/ΔP_%s: %s' % (
            X, g[X], X, '  '.join('%s %.3f' % (x, incl[X][x]) for x in 'ABC' if x != X)))
    if len(incl) < 3:
        print('Com menos de três séries só dá a compressibilidade aparente (inclui o efeito dos vizinhos).')
        return
    # Incógnitas: κ_ef,A κ_ef,B κ_ef,C e as 6 cruzadas C_jk (j != k)
    cruz = [(j, k) for j in 'ABC' for k in 'ABC' if j != k]
    idx = {('k', x): i for i, x in enumerate('ABC')}
    idx.update({c: 3 + i for i, c in enumerate(cruz)})
    M, rhs = [], []
    for X in 'ABC':
        for j in 'ABC':        # balanço de volume do anular j na série X
            linha = [0.0] * 9
            linha[idx[('k', j)]] = incl[X][j]
            for k in 'ABC':
                if k != j:
                    linha[idx[(j, k)]] = incl[X][k]
            M.append(linha)
            rhs.append(g[X] if j == X else 0.0)
    sol = np.linalg.solve(np.array(M), np.array(rhs))
    print('\nκ_ef (líquido + gás + aço + vedações + linhas) e a parte que não é água pura:')
    for x in 'ABC':
        kw = kappa_agua(agua, *cond[x])
        ke = sol[idx[('k', x)]]
        print('  %s: κ_ef = %.3e 1/Pa | água pura a %.1f °C, %.0f bar: %.3e | resto = %.3e (%.0f %% da água)' % (
            x, ke, cond[x][0] - 273.15, cond[x][1] / 1e5, kw, ke - kw, 100 * (ke / kw - 1)))
    print('Complacências cruzadas C_jk [1/Pa] (j muda de volume, k pressurizado):')
    for c in cruz:
        print('  C_%s%s = %+.3e' % (c[0], c[1], sol[idx[c]]))
    print('Compare com Lamé: python tools/checar_pressao_ensaios.py (matriz no fim da saída).')


if __name__ == '__main__':
    main()
