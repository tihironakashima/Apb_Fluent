"""Pressão dos anulares calculada FORA do Fluent, a partir das temperaturas do CFD.

Lê o CSV do monitor da UDF (temperatura média volumétrica de A, B, C a cada
passo) e calcula, para cada instante:
  - P_rigido: água pura em volume rígido (o mesmo que a UDF v1);
  - P_lame:   água pura + complacência radial dos tubos (Lamé, tensão plana)
              + dilatação térmica radial do aço.
com T0, P0 e ar livre POR ANULAR (a UDF v1 só aceita um valor para os três).

Hipóteses e limites (escritos também no cabeçalho do CSV de saída):
- usa a temperatura MÉDIA de cada anular (não o campo); erro esperado de ~1 %
  por causa da curvatura de rho(T);
- ΔT do aço: das médias do CFD-Post (colunas T_csg1_C..T_csg4_C), se você passar
  --pos; senão, aproximado pelos fluidos vizinhos (como em tools/checar_pressao_ensaios.py);
- tubos: E = 205 GPa, nu = 0,29, alpha = 12e-6 1/K (P110: confirmar);
- sem flanges, tirantes, vedações e volumes mortos (isso vem da P3).

Uso (dentro da pasta do caso):
    python ../../comum/pressao_por_fora.py P1_ens01_monitor.csv --ensaio 1
    python ../../comum/pressao_por_fora.py P1_ens01_monitor.csv --ensaio 1 --pos P1_ens01_termico.csv
    python ../../comum/pressao_por_fora.py P0_fumaca_monitor.csv --T0 20 20 20 --P0 20 20 20 --ar 0.5 0.5 0.5
Saída: <monitor>_pressao_por_fora.csv (+ .png se houver matplotlib).
Requer numpy e scipy.
"""
from pathlib import Path
import argparse
import csv
import sys
import numpy as np

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / 'tools'))
from checar_pressao_ensaios import Agua, rigido, com_estrutura, dT_aco  # noqa: E402


def ler_csv(caminho):
    with open(caminho, encoding='utf-8') as f:
        return list(csv.DictReader(f))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('monitor', type=Path, help='CSV do monitor da UDF (NOME_monitor.csv)')
    ap.add_argument('--ensaio', type=int, help='número do ensaio em dados/ensaios_tcc.csv (T0, P0 por anular)')
    ap.add_argument('--T0', type=float, nargs=3, metavar=('A', 'B', 'C'), help='T inicial [°C] (se não usar --ensaio)')
    ap.add_argument('--P0', type=float, nargs=3, metavar=('A', 'B', 'C'), help='P inicial [bar g] (se não usar --ensaio)')
    ap.add_argument('--ar', type=float, nargs=3, default=[0, 0, 0], metavar=('A', 'B', 'C'), help='ar livre inicial [%% vol]')
    ap.add_argument('--pos', type=Path, help='CSV do CFD-Post com T_csg1_C..T_csg4_C (opcional)')
    ap.add_argument('--tabela', '--agua', dest='agua', type=Path, default=RAIZ / 'casos' / 'comum' / 'agua_TP.csv',
                    help='tabela do líquido no formato APB (padrão: água IAPWS-95); ver P5_propriedades/02')
    ap.add_argument('--cada', type=int, default=10, help='usa 1 de cada N linhas do monitor (padrão 10)')
    a = ap.parse_args()

    if a.ensaio:
        e = {int(r['ensaio']): r for r in ler_csv(RAIZ / 'dados' / 'ensaios_tcc.csv')}[a.ensaio]
        T0 = [float(e['T0_%s_C' % x]) for x in 'ABC']
        P0g = [float(e['P0_%s_bar_g' % x]) for x in 'ABC']
    elif a.T0 and a.P0:
        T0, P0g = a.T0, a.P0
    else:
        sys.exit('Informe --ensaio ou --T0 e --P0.')
    P0 = np.array([p * 1e5 + 101325 for p in P0g])
    agua = Agua(a.agua)
    mon = ler_csv(a.monitor)[::a.cada]
    t_cfd0 = [float(mon[0]['T_%s_C' % x]) for x in 'ABC']
    aco = None
    if a.pos:
        pos = ler_csv(a.pos)
        aco = (np.array([float(r['t_s']) for r in pos]),
               np.array([[float(r['T_csg%d_C' % k]) for k in (1, 2, 3, 4)] for r in pos]))

    saida = a.monitor.with_name(a.monitor.stem + '_pressao_por_fora.csv')
    linhas = []
    for r in mon:
        t = float(r['t_s'])
        # ΔT de cada anular relativo ao início do CFD, somado ao T0 medido daquele anular
        dT = [float(r['T_%s_C' % x]) - t_cfd0[i] for i, x in enumerate('ABC')]
        T0k = [T0[i] + 273.15 for i in range(3)]
        rig = [rigido(agua, T0k[i], P0[i], T0k[i] + dT[i], a.ar[i] / 100) for i in range(3)]
        if aco is not None:
            dts = [float(np.interp(t, aco[0], aco[1][:, k]) - aco[1][0, k]) for k in range(4)]
            fonte_aco = 'CFD-Post'
        else:
            dts = dT_aco(dT)
            fonte_aco = 'aproximado pelos fluidos'
        if any(x != 0 for x in a.ar):
            est = [float('nan')] * 3  # Lamé com gás: ainda não implementado aqui (ver ROTEIRO, S)
        else:
            est = com_estrutura(agua, T0k, P0, dT, dts, 205e9, 0.29, 12e-6)
        linhas.append([t] + [v for i in range(3) for v in (T0[i] + dT[i], (rig[i] - 101325) / 1e5, (est[i] - 101325) / 1e5)])

    cab = ['t_s'] + [c % x for x in 'ABC' for c in ('T_%s_C', 'P_%s_rigido_bar_g', 'P_%s_lame_bar_g')]
    with open(saida, 'w', newline='', encoding='utf-8') as f:
        f.write('# pressao_por_fora.py; T0=%s C; P0=%s bar g; ar=%s %%; aco: %s; E=205 GPa nu=0.29 alpha=12e-6\n'
                % (T0, P0g, a.ar, fonte_aco))
        w = csv.writer(f)
        w.writerow(cab)
        w.writerows(linhas)
    print('Gravado', saida)
    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        arr = np.array(linhas)
        fig, ax = plt.subplots(figsize=(7, 4))
        for i, x in enumerate('ABC'):
            ax.plot(arr[:, 0] / 3600, arr[:, 2 + 3 * i], '--', label='%s rígido' % x)
            ax.plot(arr[:, 0] / 3600, arr[:, 3 + 3 * i], label='%s Lamé + aço' % x)
        ax.set(xlabel='t [h]', ylabel='P [bar g]')
        ax.grid(alpha=.3)
        ax.legend(ncol=2, fontsize=8)
        fig.tight_layout()
        fig.savefig(saida.with_suffix('.png'), dpi=150)
        print('Gravado', saida.with_suffix('.png'))
    except ImportError:
        pass


if __name__ == '__main__':
    main()
