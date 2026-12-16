"""Recorta um ensaio do LabVIEW e grava as séries que os casos usam (condições e sensores).

Uso (na raiz do repositório):
    python tools/extrair_ensaio.py --tcc 6 --pasta <pasta com os Test_XX.csv>
    python tools/extrair_ensaio.py <arquivo Test_XX.csv> --inicio 2607 --duracao_h 2.68
    python tools/extrair_ensaio.py <arquivo Test_32.csv> --inicio 0 --duracao_h 26 --passo 60

--tcc N usa dados/mapa_tcc.csv (arquivo e instante inicial de cada ensaio do TCC).
Saída: ensaio_<nome>.csv, com t_s contado a partir do início do recorte, reamostrado a cada
--passo segundos (média no intervalo), e um resumo no console (T0, P0 por anular etc.).
Pressões em bar manométrico; temperaturas em °C; vazão em L/min. Nada é corrigido: offsets
de transdutor e termopar ficam como estão (ver dados/README.md).
"""
from pathlib import Path
import argparse
import sys

import numpy as np
import pandas as pd

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
from ler_labview import ler, medias  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('arquivo', nargs='?', type=Path)
    ap.add_argument('--tcc', type=int)
    ap.add_argument('--pasta', type=Path, default=AQUI.parent / 'ensaios' / 'brutos')
    ap.add_argument('--inicio', type=float, help='s desde o começo do arquivo')
    ap.add_argument('--duracao_h', type=float)
    ap.add_argument('--passo', type=float, default=10.0, help='s')
    ap.add_argument('--saida', type=Path)
    a = ap.parse_args()
    if a.tcc is not None:
        m = pd.read_csv(AQUI.parent / 'dados' / 'mapa_tcc.csv').set_index('ensaio_tcc').loc[a.tcc]
        arquivo = a.pasta / m['arquivo']
        inicio, dur = float(m['inicio_s']), float(m['janela_h'])
        nome = 'tcc%02d' % a.tcc
    else:
        if a.arquivo is None or a.inicio is None or a.duracao_h is None:
            ap.error('dê --tcc N, ou o arquivo com --inicio e --duracao_h')
        arquivo, inicio, dur = a.arquivo, a.inicio, a.duracao_h
        nome = arquivo.stem.split('__')[0]
    if not arquivo.exists():
        sys.exit('Não achei %s (use --pasta).' % arquivo)
    _, df = ler(arquivo)
    s = medias(df)
    s = s[(s.t_s >= inicio) & (s.t_s <= inicio + dur * 3600)].copy()
    s['t_s'] -= inicio
    s['bin'] = np.floor(s.t_s / a.passo) * a.passo
    r = s.groupby('bin').mean(numeric_only=True).drop(columns='t_s').rename_axis('t_s').reset_index()
    saida = a.saida or Path('ensaio_%s.csv' % nome)
    r.to_csv(saida, index=False, float_format='%.4f')
    p0 = s.iloc[0]
    print('%s: %s, de %.0f s a %.0f s (%.2f h), %d linhas a cada %g s -> %s' % (
        nome, arquivo.name, inicio, inicio + dur * 3600, dur, len(r), a.passo, saida))
    print('  no início: T0 A/B/C = %.2f / %.2f / %.2f °C;  P0 A/B/C = %.2f / %.2f / %.2f bar g' % (
        p0.T_A_C, p0.T_B_C, p0.T_C_C, p0.P_A_bar_g, p0.P_B_bar_g, p0.P_C_bar_g))
    q = s.Q_Lmin[s.Q_Lmin > 0.2]
    ta = (s.Tamb_sup_C + s.Tamb_inf_C) / 2
    print('  medianas: Q = %.2f L/min (com vazão), Tin = %.2f °C, Tamb = %.2f °C (sup %.2f, inf %.2f)%s' % (
        q.median() if len(q) else 0.0, s.Tin_C.median(), ta.median(), s.Tamb_sup_C.median(), s.Tamb_inf_C.median(),
        ', Tmanta = %.1f °C' % s.Tmanta_C.median() if 'Tmanta_C' in s else ''))
    fim = s.iloc[-1]
    print('  no fim: ΔT A/B/C = %.2f / %.2f / %.2f °C;  ΔP A/B/C = %.1f / %.1f / %.1f bar' % (
        fim.T_A_C - p0.T_A_C, fim.T_B_C - p0.T_B_C, fim.T_C_C - p0.T_C_C,
        fim.P_A_bar_g - p0.P_A_bar_g, fim.P_B_bar_g - p0.P_B_bar_g, fim.P_C_bar_g - p0.P_C_bar_g))


if __name__ == '__main__':
    main()
