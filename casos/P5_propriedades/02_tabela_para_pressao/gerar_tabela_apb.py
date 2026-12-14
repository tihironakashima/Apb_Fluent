"""Gera uma tabela de líquido no formato que a UDF e o pressao_por_fora.py leem.

Formato (igual a casos/comum/agua_TP.csv):
    #APB_WATER_V1,<nT>,<nP>
    #fonte=...
    T_K,Pabs_Pa,rho_kg_m3,cp_J_kgK,mu_Pas,k_W_mK
    (T variando por fora, p por dentro)
O nome "WATER" no cabeçalho é só a versão do formato; o conteúdo pode ser outro líquido.

Uso (nesta pasta):
    python gerar_tabela_apb.py meg:0.05 ../../comum/meg05_TP.csv
    python gerar_tabela_apb.py wbp:<pasta_do_cache> ../../comum/wbp_<nome>_TP.csv
Para wbp, a grade é a do próprio WellboreProps; para meg/coolprop, a grade é a da
tabela de água (10–95 °C, 1–1000 bar).
"""
from pathlib import Path
import csv
import sys

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))
from fontes import abrir  # noqa: E402

TAB = AQUI.parents[1] / 'comum' / 'agua_TP.csv'


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    espec, saida = sys.argv[1], Path(sys.argv[2])
    f = abrir(espec, str(TAB))
    if espec.startswith('wbp:'):
        ts, ps = f['rho'].ts, f['rho'].ps
    else:
        agua = abrir('tabela:', str(TAB))
        ts, ps = agua['rho'].ts, agua['rho'].ps
    faltam = [q for q in ('cp', 'mu', 'k') if q not in f]
    if faltam:
        sys.exit('Fonte sem %s: a tabela APB precisa de rho, cp, mu e k.' % ', '.join(faltam))
    with open(saida, 'w', newline='\n', encoding='ascii') as fo:
        fo.write('#APB_WATER_V1,%d,%d\n' % (len(ts), len(ps)))
        fo.write('#fonte=%s;gerado por gerar_tabela_apb.py;SI\n' % f['descricao'].encode('ascii', 'replace').decode())
        fo.write('T_K,Pabs_Pa,rho_kg_m3,cp_J_kgK,mu_Pas,k_W_mK\n')
        for t in ts:
            for p in ps:
                fo.write('%.17g,%.17g,%s\n' % (t, p, ','.join('%.17g' % f[q](t, p) for q in ('rho', 'cp', 'mu', 'k'))))
    print('Gravado %s (%d T × %d p, %s)' % (saida, len(ts), len(ps), f['descricao']))


if __name__ == '__main__':
    main()
