"""Gera uma tabela de líquido no formato que a UDF e o pressao_por_fora.py leem.

Formato (igual a casos/comum/agua_TP.csv):
    #APB_WATER_V1,<nT>,<nP>
    #fonte=...
    T_K,Pabs_Pa,rho_kg_m3,cp_J_kgK,mu_Pas,k_W_mK
    (T variando por fora, p por dentro)
O nome "WATER" no cabeçalho é só a versão do formato; o conteúdo pode ser outro líquido.

Uso (nesta pasta):
    python gerar_tabela_apb.py meg:0.05 ../../comum/meg05_TP.csv
    python gerar_tabela_apb.py wbp:<pasta results/Water> ../../comum/wbp_water_TP.csv
    python gerar_tabela_apb.py wbp:<pasta> saida.csv --Tmax_C 95 --Pmax_bar 1000
Para wbp, a grade é a do próprio WellboreProps, cortada em Tmax_C e Pmax_bar (padrão
95 °C e 1000 bar): a tabela da UDF só pode ter líquido. Para meg/coolprop, a grade é a
da tabela de água (10–95 °C, 1–1000 bar).
"""
import argparse
from pathlib import Path
import csv
import sys

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))
from fontes import abrir  # noqa: E402

TAB = AQUI.parents[1] / 'comum' / 'agua_TP.csv'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('fonte')
    ap.add_argument('saida', type=Path)
    ap.add_argument('--Tmax_C', type=float, default=95.0)
    ap.add_argument('--Pmax_bar', type=float, default=1000.0)
    a = ap.parse_args()
    espec, saida = a.fonte, a.saida
    f = abrir(espec, str(TAB))
    if espec.startswith('wbp:'):
        ts = [t for t in f['rho'].ts if t <= a.Tmax_C + 273.15 + 1e-9]
        ps = [p for p in f['rho'].ps if p <= a.Pmax_bar * 1e5 + 1e-6]
        if len(ts) < 3 or len(ps) < 3:
            sys.exit('Grade do WellboreProps pequena demais depois do corte (%d T × %d p).' % (len(ts), len(ps)))
    else:
        agua = abrir('tabela:', str(TAB))
        ts, ps = agua['rho'].ts, agua['rho'].ps
    faltam = [q for q in ('cp', 'mu', 'k') if q not in f]
    if faltam:
        sys.exit('Fonte sem %s: a tabela APB precisa de rho, cp, mu e k.' % ', '.join(faltam))
    try:
        linhas = ['%.17g,%.17g,%s\n' % (t, p, ','.join('%.17g' % f[q](t, p) for q in ('rho', 'cp', 'mu', 'k')))
                  for t in ts for p in ps]
    except ValueError as e:
        sys.exit('%s\nReduza --Tmax_C ou aumente a pressão mínima da grade no Generate_tables.py.' % e)
    with open(saida, 'w', newline='\n', encoding='ascii') as fo:
        fo.write('#APB_WATER_V1,%d,%d\n' % (len(ts), len(ps)))
        fo.write('#fonte=%s;gerado por gerar_tabela_apb.py;SI\n' % f['descricao'].encode('ascii', 'replace').decode())
        fo.write('T_K,Pabs_Pa,rho_kg_m3,cp_J_kgK,mu_Pas,k_W_mK\n')
        fo.writelines(linhas)
    print('Gravado %s (%d T × %d p, %s)' % (saida, len(ts), len(ps), f['descricao']))


if __name__ == '__main__':
    main()
