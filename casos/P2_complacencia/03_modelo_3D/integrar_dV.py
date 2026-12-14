"""ΔV de cada anular a partir de deformações exportadas do Mechanical.

Para cada caso de carga (pasta) e para o caso de referência (só pré-carga),
espera 12 arquivos de texto exportados do Mechanical (botão direito no
resultado -> Export -> Export Text File):

    A_int.txt  A_ext.txt  A_sup.txt  A_inf.txt   (idem para B e C)

  *_int / *_ext : Directional Deformation RADIAL (eixo X de um sistema de
                  coordenadas CILÍNDRICO alinhado aos tubos) nas faces molhadas
                  interna e externa do anular;
  *_sup / *_inf : Directional Deformation AXIAL (eixo Z do mesmo sistema) nas
                  faces das tampas (flanges) em contato com o anular.

Conta (média simples dos nós; malha aproximadamente uniforme nas faces):
    ΔV = 2π L (R_ext ū_ext − R_int ū_int) + A_anular (ū_z,face de maior z − ū_z,face de menor z)
O termo axial usa a coordenada z exportada para saber qual face está "em cima"
no sistema que você usou; só precisa que o arquivo traga a coluna Z.

Uso:
    python integrar_dV.py --ref ref/ --caso A=carga_A/ --caso B=carga_B/ --caso C=carga_C/ --dp_bar 100
Imprime ΔV/V por anular, a matriz de complacência C [1/Pa] e a comparação com Lamé.
"""
from pathlib import Path
import argparse
import math
import sys

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ / 'tools'))
from checar_pressao_ensaios import dV_rel  # noqa: E402

L = 0.300  # m, comprimento útil (TCC, Tab. 2)
RAIOS = {'A': (0.02413, 0.04506), 'B': (0.05080, 0.08199), 'C': (0.08890, 0.123955)}  # m (int, ext)


def ler(caminho):
    """Lê export do Mechanical: devolve listas (z, valor). Tolera tab ou ';'."""
    zs, vs = [], []
    linhas = Path(caminho).read_text(encoding='latin1').splitlines()
    cab = linhas[0].replace(';', '\t').split('\t')
    iz = next((i for i, c in enumerate(cab) if c.strip().lower().startswith('z location')), None)
    for l in linhas[1:]:
        p = l.replace(';', '\t').replace(',', '.').split('\t')
        if len(p) < 2:
            continue
        try:
            vs.append(float(p[-1]))
            zs.append(float(p[iz]) if iz is not None else float('nan'))
        except ValueError:
            continue
    if not vs:
        raise ValueError('sem valores em %s' % caminho)
    return zs, vs


def media(v):
    return sum(v) / len(v)


def dV(pasta):
    out = {}
    for x, (ri, re) in RAIOS.items():
        _, ui = ler(Path(pasta) / ('%s_int.txt' % x))
        _, ue = ler(Path(pasta) / ('%s_ext.txt' % x))
        zs, us = ler(Path(pasta) / ('%s_sup.txt' % x))
        zi, ui_ = ler(Path(pasta) / ('%s_inf.txt' % x))
        if media(zs) >= media(zi):
            dLz = media(us) - media(ui_)
        else:
            dLz = media(ui_) - media(us)
        area = math.pi * (re ** 2 - ri ** 2)
        out[x] = 2 * math.pi * L * (re * media(ue) - ri * media(ui)) + area * dLz
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--ref', type=Path, required=True, help='pasta do caso só com pré-carga')
    ap.add_argument('--caso', action='append', required=True, help='X=pasta, X em A, B, C ou tubo')
    ap.add_argument('--dp_bar', type=float, default=100.0, help='pressão aplicada no caso [bar]')
    a = ap.parse_args()
    ref = dV(a.ref)
    V = {x: math.pi * (re ** 2 - ri ** 2) * L for x, (ri, re) in RAIOS.items()}
    dp = a.dp_bar * 1e5
    colunas = {}
    for item in a.caso:
        nome, pasta = item.split('=', 1)
        d = dV(pasta)
        colunas[nome] = {x: (d[x] - ref[x]) / V[x] / dp for x in 'ABC'}
        print('Carga em %-4s: ΔV/V = %s' % (nome, '  '.join('%s %.3e' % (x, (d[x] - ref[x]) / V[x]) for x in 'ABC')))
    print('\nC [1/Pa] (linha = anular que muda de volume; coluna = onde está a pressão):')
    nomes = [n for n in ('A', 'B', 'C', 'tubo') if n in colunas]
    print('      ' + ''.join('%11s' % n for n in nomes))
    for x in 'ABC':
        print('%5s ' % x + ''.join('%11.3e' % colunas[n][x] for n in nomes))
    lame = [dV_rel([1e5 if j == k else 0 for j in range(3)], [0, 0, 0, 0], 205e9, 0.29, 12e-6) for k in range(3)]
    print('\nLamé (tensão plana, só tubos) para comparar:')
    for i, x in enumerate('ABC'):
        print('%5s ' % x + ''.join('%11.3e' % (lame[k][i] / 1e5) for k in range(3)))


if __name__ == '__main__':
    main()
