"""Opcional: regenera CSVs com CoolProp. Nao e necessario para preparar/rodar casos.

python -m pip install CoolProp numpy
python comum/gerar_propriedades.py
"""
from pathlib import Path
import csv
import json
import numpy as np
import CoolProp
from CoolProp.CoolProp import PropsSI

ROOT = Path(__file__).resolve().parent


def generate(root=ROOT):
    root = Path(root)
    ts = np.arange(283.15, 368.151, 1.)
    ps = np.unique(np.r_[np.geomspace(1e5, 1e8, 161), 101325., 2101325.])
    water = CoolProp.AbstractState('HEOS', 'Water')
    with (root / 'agua_TP.csv').open('w', newline='', encoding='ascii') as f:
        f.write('#APB_WATER_V1,%d,%d\n' % (len(ts), len(ps)))
        f.write('#CoolProp=%s;HEOS::Water;bilinear;SI\n' % CoolProp.__version__)
        w = csv.writer(f)
        w.writerow(['T_K', 'Pabs_Pa', 'rho_kg_m3', 'cp_J_kgK', 'mu_Pas', 'k_W_mK'])
        for t in ts:
            for p in ps:
                water.update(CoolProp.PT_INPUTS, p, t)
                assert water.phase() in (CoolProp.iphase_liquid, CoolProp.iphase_supercritical_liquid)
                w.writerow([format(v, '.17g') for v in
                            [t, p, water.rhomass(), water.cpmass(),
                             water.viscosity(), water.conductivity()]])
    rho_w = PropsSI('D', 'T', 293.15, 'P', 101325., 'Water')
    with (root / 'fluidos_termicos.csv').open('w', newline='', encoding='ascii') as f:
        w = csv.writer(f)
        w.writerow(['material', 'fracao_volume_EG', 'fracao_massa_EG', 'T_K',
                    'rho_kg_m3', 'cp_J_kgK', 'mu_Pas', 'k_W_mK'])
        for name, phi in [('meg10', .1), ('meg50', .5), ('air', 0)]:
            y = phi * 1113.5 / (phi * 1113.5 + (1-phi)*rho_w)
            fluid = 'INCOMP::MEG[%.15g]' % y if phi else 'Air'
            temps = np.arange(253.15, 368.151, 1.) if phi != .1 else np.arange(283.15, 368.151, 1.)
            for t in temps:
                w.writerow([name, phi, y, format(t, '.17g'),
                            *[format(PropsSI(q, 'T', t, 'P', 101325., fluid), '.17g')
                              for q in ['D', 'C', 'V', 'L']]])
    meta = dict(CoolProp=CoolProp.__version__, agua='HEOS::Water (IAPWS-95)',
                ar_APB='ideal, R=287.05 J/(kg K)',
                alpha0='fracao volumetrica no estado T0 e P0 ja pressurizado',
                referencia_EG='volume a 20 C; rho EG puro=1113.5 kg/m3',
                pressao='Pa absolutos; tabela liquida sem gelo/cavitacao',
                deformacao='volume rigido nesta versao')
    (root / 'origem_propriedades.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')


if __name__ == '__main__':
    generate()
