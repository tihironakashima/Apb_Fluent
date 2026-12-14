"""Complacência dos anulares e pressão adimensional: bancada × trecho de poço.

Para N tubos concêntricos (N-1 anulares), calcula pela solução de Lamé:
    C_ij = (1/V_i) dV_i/dp_j     [1/Pa]   (anular i muda de volume, pressão no anular j)
    Λ = C / κ                    (complacência relativa à compressibilidade do fluido)
    Π = (I + Λ)^-1 · 1           (pressão adimensional: Π_i = κ Δp_i / (β ΔT), para o
                                  mesmo ΔT em todos os anulares, sem dilatação do aço)
Π = 1 é volume rígido. Π < 1 diz quanto da pressão "rígida" aparece de verdade.

Estados de tensão no aço:
  tensao_plana     — tubo curto deslizando nas gaxetas (bancada)
  deformacao_plana — tubo longo, sem deformação axial (hipótese de tubo longo do poço)
O tubo mais externo vê pressão externa fixa (atmosfera na bancada). No poço cimentado,
cimento e formação endurecem o tubo externo: este script não inclui isso (C sai maior
que a real no anular mais externo).

Uso:
    python comparar_bancada_poco.py bancada.json            # só a bancada
    python comparar_bancada_poco.py bancada.json poco.json  # lado a lado
    python comparar_bancada_poco.py bancada.json --como_mechanics_28set
        (repete a conta com os coeficientes da versão ANTIGA do mechanics.py
         (28/09), que tinha o sinal do termo em nu^2 trocado nas pressões externas.
         O ApbModel atual (hoop_strain_coefficients) já está correto e é igual a
         "estado": "deformacao_plana" deste script.)
"""
from pathlib import Path
import argparse
import json
import numpy as np


def u_lame(a, b, pi, pe, r, E, nu, estado):
    """Deslocamento radial [m] de um tubo a < r < b com pressões pi, pe [Pa]."""
    A = (pi * a * a - pe * b * b) / (b * b - a * a)
    B = (pi - pe) * a * a * b * b / (b * b - a * a)
    if estado == 'tensao_plana':
        return r / E * ((1 - nu) * A + (1 + nu) * B / r ** 2)
    if estado == 'deformacao_plana':
        return r * (1 + nu) / E * ((1 - 2 * nu) * A + B / r ** 2)
    raise ValueError(estado)


def u_mechanics_28set(a, b, pi, pe, r, E, nu):
    """Mesmo deslocamento com os coeficientes de mechanics.apb_ann_coef (versão de 28/09)."""
    i2, o2, d = a * a, b * b, b * b - a * a
    if abs(r - b) < 1e-12:   # face externa ("casing oeste" do anular de fora)
        c_i = (2 * i2 / d - 2 * nu ** 2 * i2 / d) / E
        c_o = (-(o2 + i2) / d + nu - 2 * nu ** 2 * o2 / d) / E
    else:                    # face interna ("casing leste" do anular de dentro)
        c_i = ((i2 + o2) / d + nu - 2 * nu ** 2 * i2 / d) / E
        c_o = (-2 * o2 / d - 2 * nu ** 2 * o2 / d) / E
    return r * (c_i * pi + c_o * pe)


def complacencia(cfg, mech=False):
    tubos = cfg['tubos_raios_m']
    E, nu, estado = cfg['E_Pa'], cfg['nu'], cfg['estado']
    n = len(tubos) - 1
    C = np.zeros((n, n))
    for j in range(n):
        p = np.zeros(n)
        p[j] = 1.0
        pin = [0.0] + list(p)          # pressão dentro de cada tubo (tubo central: 0)
        pout = list(p) + [0.0]         # pressão fora de cada tubo (externo: 0)
        u = []
        for k, (a, b) in enumerate(tubos):
            f = (lambda r: u_mechanics_28set(a, b, pin[k], pout[k], r, E, nu)) if mech else \
                (lambda r: u_lame(a, b, pin[k], pout[k], r, E, nu, estado))
            u.append((f(a), f(b)))
        for i in range(n):
            Ri, Ro = tubos[i][1], tubos[i + 1][0]
            C[i, j] = 2 * (Ro * u[i + 1][0] - Ri * u[i][1]) / (Ro ** 2 - Ri ** 2)
    return C


def resumo(cfg, mech=False):
    C = complacencia(cfg, mech)
    lam = C / cfg['kappa_fluido_1_Pa']
    pi = np.linalg.solve(np.eye(len(C)) + lam, np.ones(len(C)))
    return C, lam, pi


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('arquivos', nargs='+', type=Path)
    ap.add_argument('--como_mechanics_28set', action='store_true')
    a = ap.parse_args()
    for arq in a.arquivos:
        cfg = json.loads(arq.read_text(encoding='utf-8'))
        if any(v is None for par in cfg['tubos_raios_m'] for v in par):
            print('%s: faltam raios (null). Preencha tubos_raios_m.' % arq.name)
            continue
        C, lam, pi = resumo(cfg)
        nomes = cfg.get('nomes_anulares') or ['%d' % (i + 1) for i in range(len(C))]
        print('\n== %s (%s; κ = %.3g 1/Pa) ==' % (cfg['nome'], cfg['estado'], cfg['kappa_fluido_1_Pa']))
        print('Λ = C/κ (linha: anular que cede; coluna: anular pressurizado)')
        print('       ' + ''.join('%9s' % x for x in nomes))
        for i, x in enumerate(nomes):
            print('%6s ' % x + ''.join('%9.3f' % v for v in lam[i]))
        print('Π (pressão real / pressão rígida, mesmo ΔT em todos): ' + '  '.join('%s %.2f' % (x, v) for x, v in zip(nomes, pi)))
        if a.como_mechanics_28set:
            C2, lam2, pi2 = resumo(cfg, mech=True)
            print('Com os coeficientes do mechanics.py (28/09): diagonal de Λ ' + '  '.join(
                '%s %.3f (%+.0f %%)' % (x, lam2[i, i], 100 * (lam2[i, i] / lam[i, i] - 1)) for i, x in enumerate(nomes))
                  + ' | Π ' + '  '.join('%s %.2f' % (x, v) for x, v in zip(nomes, pi2)))
            if cfg['estado'] != 'deformacao_plana':
                print('  (atenção: a comparação justa com o mechanics.py é em deformacao_plana)')


if __name__ == '__main__':
    main()
