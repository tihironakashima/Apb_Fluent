"""Fontes de propriedades de líquido usadas pelos scripts da Pergunta 5.

Cada fonte devolve uma função rho(T [K], p [Pa abs]) e, quando existir, cp, mu, k.
Especificação por texto:
  tabela:<arquivo>   tabela no formato APB (#APB_WATER_V1), como casos/comum/agua_TP.csv
  coolprop:Water     CoolProp HEOS (IAPWS-95) — precisa do CoolProp instalado
  meg:<fração vol.>  etilenoglicol em água, ex. meg:0.05. HIPÓTESE: rho(T, 1 atm) e cp, mu, k
                     do CoolProp INCOMP::MEG; a variação com a pressão é emprestada da água:
                     rho(T,p) = rho_MEG(T,1 atm) * rho_água(T,p)/rho_água(T,1 atm).
                     O CoolProp INCOMP não tem compressibilidade. Conferir com medida.
  wbp:<pasta>        pasta de tabelas do WellboreProps gerada pelo wellbore.py do modelo
                     Python (arquivos temperature_density.csv, temperature_cp.csv,
                     temperature_viscosity.csv, temperature_conductivity.csv;
                     linhas = pressão [Pa], colunas = temperatura [K]).
Fluidos com glicol NÃO existem no WellboreProps 6.5 (declarados, sem equações).
"""
from pathlib import Path
import bisect
import csv

RHO_EG_20C = 1113.5   # kg/m3, EG puro a 20 °C (mesma referência do gerar_propriedades.py do v1)


class Grade:
    """Interpolação bilinear numa grade regular T × p."""

    def __init__(self, ts, ps, valores):  # valores[i][j] com i em T, j em p
        self.ts, self.ps, self.v = ts, ps, valores

    def __call__(self, t, p):
        ts, ps = self.ts, self.ps
        if not (ts[0] <= t <= ts[-1] and ps[0] <= p <= ps[-1]):
            raise ValueError('fora da tabela: T=%.2f K, p=%.0f Pa' % (t, p))
        i = min(max(bisect.bisect_right(ts, t) - 1, 0), len(ts) - 2)
        j = min(max(bisect.bisect_right(ps, p) - 1, 0), len(ps) - 2)
        u = (t - ts[i]) / (ts[i + 1] - ts[i])
        w = (p - ps[j]) / (ps[j + 1] - ps[j])
        v = self.v
        return ((1 - u) * ((1 - w) * v[i][j] + w * v[i][j + 1]) + u * ((1 - w) * v[i + 1][j] + w * v[i + 1][j + 1]))


def _tabela_apb(caminho):
    linhas = [l for l in open(caminho, encoding='ascii') if not l.startswith('#')]
    dados = list(csv.DictReader(linhas))
    ts = sorted({float(r['T_K']) for r in dados})
    ps = sorted({float(r['Pabs_Pa']) for r in dados})
    idx = {(float(r['T_K']), float(r['Pabs_Pa'])): r for r in dados}
    props = {}
    for col, nome in (('rho_kg_m3', 'rho'), ('cp_J_kgK', 'cp'), ('mu_Pas', 'mu'), ('k_W_mK', 'k')):
        props[nome] = Grade(ts, ps, [[float(idx[t, p][col]) for p in ps] for t in ts])
    props['faixa'] = (ts[0], ts[-1], ps[0], ps[-1])
    props['descricao'] = 'tabela APB %s' % Path(caminho).name
    return props


def _wbp(pasta):
    pasta = Path(pasta)
    props = {}
    for arq, nome in (('density', 'rho'), ('cp', 'cp'), ('viscosity', 'mu'), ('conductivity', 'k')):
        f = pasta / ('temperature_%s.csv' % arq)
        if not f.exists():
            if nome == 'rho':
                raise FileNotFoundError('falta %s' % f)
            continue
        linhas = list(csv.reader(open(f, encoding='utf-8')))
        ts = [float(x) for x in linhas[0][1:]]
        ps = [float(l[0]) for l in linhas[1:]]
        m = [[float(x) for x in l[1:]] for l in linhas[1:]]       # m[j em p][i em T]
        props[nome] = Grade(ts, ps, [[m[j][i] for j in range(len(ps))] for i in range(len(ts))])
        props['faixa'] = (ts[0], ts[-1], ps[0], ps[-1])
    props['descricao'] = 'WellboreProps (%s)' % pasta.name
    return props


def _coolprop_agua():
    from CoolProp.CoolProp import PropsSI
    f = lambda q: (lambda t, p: PropsSI(q, 'T', t, 'P', p, 'Water'))
    return dict(rho=f('D'), cp=f('C'), mu=f('V'), k=f('L'), faixa=(273.16, 373.15, 1e5, 1e8),
                descricao='CoolProp HEOS::Water')


def _meg(frac_vol, agua):
    from CoolProp.CoolProp import PropsSI
    rho_w20 = agua['rho'](293.15, 101325.0)
    y = frac_vol * RHO_EG_20C / (frac_vol * RHO_EG_20C + (1 - frac_vol) * rho_w20)
    nome = 'INCOMP::MEG[%.6f]' % y
    atm = 101325.0
    f = lambda q: (lambda t, p: PropsSI(q, 'T', t, 'P', atm, nome))
    return dict(rho=lambda t, p: PropsSI('D', 'T', t, 'P', atm, nome) * agua['rho'](t, p) / agua['rho'](t, atm),
                cp=f('C'), mu=f('V'), k=f('L'), faixa=agua['faixa'],
                descricao='MEG %.0f %% vol (fração mássica %.3f), compressibilidade da água (hipótese)' % (100 * frac_vol, y))


def abrir(espec, tabela_agua):
    tipo, _, arg = espec.partition(':')
    if tipo == 'tabela':
        return _tabela_apb(arg or tabela_agua)
    if tipo == 'wbp':
        return _wbp(arg)
    if tipo in ('coolprop', 'meg'):
        try:
            import CoolProp  # noqa: F401
        except ImportError:
            raise SystemExit('CoolProp não instalado (pip install CoolProp). Fonte pedida: ' + espec)
        if tipo == 'coolprop':
            if arg != 'Water':
                raise SystemExit('Só coolprop:Water está previsto aqui.')
            return _coolprop_agua()
        return _meg(float(arg), _tabela_apb(tabela_agua))
    raise SystemExit('Fonte desconhecida: ' + espec)
