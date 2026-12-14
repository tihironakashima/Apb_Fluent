"""Incerteza de discretização (GCI) pelo procedimento de Celik et al. (2008),
J. Fluids Eng. 130, 078001. Três malhas: 1 = fina, 2 = média, 3 = grossa.

Entrada: CSV com colunas
    grandeza, N1, N2, N3, phi1, phi2, phi3
N = número de células (2D); h = (A/N)^(1/2) com A da zona (a área cancela nas razões).
Uso: python gci.py resultados_malhas.csv
"""
import csv
import math
import sys


def gci(N1, N2, N3, f1, f2, f3, Fs=1.25):
    h1, h2, h3 = (1 / N1) ** 0.5, (1 / N2) ** 0.5, (1 / N3) ** 0.5
    r21, r32 = h2 / h1, h3 / h2
    e21, e32 = f2 - f1, f3 - f2
    if e21 == 0 or e32 == 0:
        return dict(p=float('nan'), obs='diferença nula entre malhas: não dá para estimar ordem')
    s = math.copysign(1, e32 / e21)
    p = 2.0
    for _ in range(200):  # ponto fixo da eq. (5) de Celik et al.
        q = math.log((r21 ** p - s) / (r32 ** p - s))
        p_novo = abs(math.log(abs(e32 / e21)) + q) / math.log(r21)
        if abs(p_novo - p) < 1e-10:
            break
        p = p_novo
    fext = (r21 ** p * f1 - f2) / (r21 ** p - 1)
    ea = abs((f1 - f2) / f1)
    eext = abs((fext - f1) / fext)
    return dict(r21=r21, r32=r32, p=p, phi_ext=fext, e_a=ea, e_ext=eext,
                GCI_fina=Fs * ea / (r21 ** p - 1),
                obs='oscilatória' if s < 0 else 'monotônica')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    for row in csv.DictReader(open(sys.argv[1], encoding='utf-8')):
        g = gci(*(float(row[k]) for k in ('N1', 'N2', 'N3', 'phi1', 'phi2', 'phi3')))
        if math.isnan(g['p']):
            print(row['grandeza'], g['obs'])
            continue
        print('%-28s p=%.2f  phi_ext=%.6g  e_a=%.2f%%  GCI_fina=%.2f%%  (%s)' % (
            row['grandeza'], g['p'], g['phi_ext'], 100 * g['e_a'], 100 * g['GCI_fina'], g['obs']))
