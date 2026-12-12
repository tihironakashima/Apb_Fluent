"""APB: escolhe opcoes e prepara SOMENTE a simulacao solicitada (Python 3.9+).

Sem argumentos: abre painel. Alternativa: python preparar.py --config opcoes.json
--abrir abre o Fluent com o unico journal gerado. Nao requer numpy/CoolProp.
"""
from pathlib import Path
import argparse
import bisect
import csv
import gzip
import json
import math
import os
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
DEFAULTS = dict(operacao='producao', Tin_C=50., T0_C=20., vazao_Lmin=.6,
                montagem='ambiente', modelo='laminar', manta_W=0., Tamb_C=20.,
                P0_g_bar=20., ar_volume_pct=.5, passo_s=.1, duracao_s=60.,
                iteracoes_por_passo=30, salvar_cada_passos=100,
                executar=False, nome='',
                fluent_exe=r'C:\PROGRA~1\ANSYSI~1\v150\fluent\ntbin\win64\fluent.exe')
MODE_PRESETS = dict(producao=dict(Tin_C=50,T0_C=20,manta_W=0,passo_s=.1),
                    injecao=dict(Tin_C=20,T0_C=50,manta_W=500,passo_s=.1),
                    congelamento=dict(Tin_C=-15,T0_C=20,manta_W=0,passo_s=.02))


def span(s, start):
    depth = 0
    quoted = escaped = False
    for i in range(start, len(s)):
        c = s[i]
        if quoted:
            if escaped:
                escaped = False
            elif c == '\\':
                escaped = True
            elif c == '"':
                quoted = False
        elif c == '"':
            quoted = True
        elif c == '(':
            depth += 1
        elif c == ')':
            depth -= 1
            if depth == 0:
                return i + 1
    raise ValueError('CAS incompleto: parenteses nao balanceados.')


def expr(s, key, value):
    m = re.search(r'\(' + re.escape(key) + r'\s', s)
    if not m:
        raise ValueError('Campo ausente no CAS: ' + key)
    return s[:m.start()] + value + s[span(s, m.start()):]


def scalar(s, key, value):
    s, n = re.subn(r'^\(' + re.escape(key) + r' [^\n]*\)$',
                   lambda m: '(' + key + ' ' + str(value) + ')', s, flags=re.M)
    if n != 1:
        raise ValueError('Campo escalar ausente/duplicado: ' + key)
    return s


def zone(s, name):
    m = re.search(r'\(39 \(\d+ \S+ ' + re.escape(name) + r' 1\)', s)
    if not m:
        raise ValueError('Zona ausente: ' + name)
    return s[m.start():span(s, m.start())]


def edit_zone(s, name, fn):
    old = zone(s, name)
    return s.replace(old, fn(old), 1)


def constant(s, key, v):
    return expr(s, key, '(%s (constant . %.15g) (profile "" ""))' % (key, v))


def pwl(key, ts, values):
    return '(%s (polynomial piecewise-linear %s))' % (
        key, ' '.join('(%.14g . %.15g)' % (t, v) for t, v in zip(ts, values)))


def interp(xs, ys, x):
    if not (xs[0] <= x <= xs[-1]):
        raise ValueError('Propriedades fora da faixa: %g, limites %g..%g' % (x, xs[0], xs[-1]))
    i = min(max(bisect.bisect_right(xs, x)-1, 0), len(xs)-2)
    f = (x-xs[i])/(xs[i+1]-xs[i])
    return (1-f)*ys[i] + f*ys[i+1]


class Properties:
    def __init__(self, common):
        with (common/'agua_TP.csv').open(encoding='ascii') as f:
            rows = list(csv.DictReader(line for line in f if not line.startswith('#')))
        self.ts = sorted(set(float(r['T_K']) for r in rows))
        self.ps = sorted(set(float(r['Pabs_Pa']) for r in rows))
        self.fields = ['rho_kg_m3', 'cp_J_kgK', 'mu_Pas', 'k_W_mK']
        self.data = [[float(r[k]) for k in self.fields] for r in rows]
        if len(rows) != len(self.ts)*len(self.ps):
            raise ValueError('Tabela de agua incompleta.')
        with (common/'fluidos_termicos.csv').open(encoding='ascii') as f:
            self.other = list(csv.DictReader(f))

    def water(self, t, p):
        if not (self.ts[0] <= t <= self.ts[-1] and self.ps[0] <= p <= self.ps[-1]):
            raise ValueError('T ou P fora da tabela de agua liquida.')
        i = min(max(bisect.bisect_right(self.ts, t)-1, 0), len(self.ts)-2)
        j = min(max(bisect.bisect_right(self.ps, p)-1, 0), len(self.ps)-2)
        a = (t-self.ts[i])/(self.ts[i+1]-self.ts[i])
        b = (p-self.ps[j])/(self.ps[j+1]-self.ps[j])
        np = len(self.ps)
        return [(1-a)*((1-b)*self.data[i*np+j][k]+b*self.data[i*np+j+1][k]) +
                a*((1-b)*self.data[(i+1)*np+j][k]+b*self.data[(i+1)*np+j+1][k])
                for k in range(4)]

    def fluid(self, name, t):
        rows = [r for r in self.other if r['material'] == name]
        ts = [float(r['T_K']) for r in rows]
        return [interp(ts, [float(r[k]) for r in rows], t) for k in self.fields]

    def mix(self, t, p, yg):
        rho, cp, mu, k = self.water(t, p)
        ra = p/(287.05*t)
        v = (1-yg)/rho + yg/ra
        alpha = yg/ra/v
        ma = 1.716e-5*(t/273.15)**1.5*(273.15+110.4)/(t+110.4)
        return [1/v, (1-yg)*cp+yg*1006.43,
                (1-alpha)*mu+alpha*ma, (1-alpha)*k+alpha*1006.43*ma/.71]


def number_token(v):
    return ('%g' % v).replace('-', 'm').replace('.', 'p')


def check_options(options):
    if set(options)-set(DEFAULTS):
        raise ValueError('Opcoes desconhecidas: ' + ', '.join(sorted(set(options)-set(DEFAULTS))))
    o = dict(DEFAULTS)
    o.update(MODE_PRESETS.get(options.get('operacao','producao'),{}))
    o.update(options)
    for key in ['Tin_C', 'T0_C', 'vazao_Lmin', 'manta_W', 'Tamb_C', 'P0_g_bar',
                'ar_volume_pct', 'passo_s', 'duracao_s']:
        o[key] = float(str(o[key]).replace(',', '.'))
        if not math.isfinite(o[key]):
            raise ValueError(key + ': informe um numero finito.')
    for key in ['iteracoes_por_passo', 'salvar_cada_passos']:
        v = float(o[key])
        if not v.is_integer() or v < 1:
            raise ValueError(key + ': use inteiro positivo.')
        o[key] = int(v)
    if o['operacao'] not in ['producao', 'injecao', 'congelamento']:
        raise ValueError('Operacao invalida.')
    if o['montagem'] not in ['ambiente', 'cavidade'] or o['modelo'] not in ['laminar', 'komega_SST']:
        raise ValueError('Montagem/modelo invalido.')
    if type(o['executar']) is not bool:
        raise ValueError('executar deve ser true ou false no JSON.')
    if not (0 < o['vazao_Lmin'] <= 10 and 0 < o['passo_s'] <= 60 and o['duracao_s'] > 0):
        raise ValueError('Vazao: 0..10 L/min; passo: 0..60 s; duracao positiva.')
    if not (0 <= o['ar_volume_pct'] <= 5 and 0 <= o['manta_W'] <= 1800):
        raise ValueError('Ar inicial: 0..5%; manta: 0..1800 W.')
    if not (1e5 <= o['P0_g_bar']*1e5+101325 <= 1e8):
        raise ValueError('P0 deve estar entre 1 e 1000 bar ABSOLUTOS.')
    if not (10 <= o['Tamb_C'] <= 40):
        raise ValueError('Temperatura ambiente suportada: 10..40 C.')
    cold = o['operacao'] == 'congelamento'
    if cold and o['Tamb_C']>30:
        raise ValueError('No congelamento, a tabela termica da base limita Tamb a 30 C.')
    lower, upper = (-20, 30) if cold else (10, 95)
    if not all(lower <= o[k] <= upper for k in ['Tin_C', 'T0_C']):
        raise ValueError('Tin e T0 devem estar entre %g e %g C neste modo.' % (lower, upper))
    if cold and not (o['Tin_C'] < 0 < o['T0_C']):
        raise ValueError('Congelamento: use Tin negativa e T0 positiva.')
    if cold and o['manta_W'] != 0:
        raise ValueError('Nesta versao, congelamento usa manta desligada.')
    if o['operacao'] == 'producao' and o['manta_W'] != 0:
        raise ValueError('Producao usa manta desligada; para manta use injecao.')
    if not o['nome'].strip():
        o['nome'] = '%s_T%s_T0%s_Q%s_%s_%s_M%s' % (
            o['operacao'], number_token(o['Tin_C']), number_token(o['T0_C']),
            number_token(o['vazao_Lmin']), o['montagem'],
            'SST' if o['modelo'] == 'komega_SST' else 'lam',
            number_token(o['manta_W']))
        if not cold:
            o['nome'] += '_P%s_ar%s' % (number_token(o['P0_g_bar']),number_token(o['ar_volume_pct']))
    name = o['nome'].strip()
    reserved = {'CON', 'PRN', 'AUX', 'NUL'} | {'COM%d' % i for i in range(1,10)} | {'LPT%d' % i for i in range(1,10)}
    if not re.fullmatch('[A-Za-z0-9][A-Za-z0-9_-]{0,89}', name) or name.upper() in reserved:
        raise ValueError('Nome: ate 90 letras ASCII/numeros, _ ou -, comecando por letra/numero.')
    o['nome'] = name
    return o


def thermal_materials(text, prop, o):
    p = o['P0_g_bar']*1e5+101325
    t0 = o['T0_C']+273.15
    a = o['ar_volume_pct']/100
    rw0 = prop.water(t0, p)[0]
    ra0 = p/(287.05*t0)
    yg = a*ra0/((1-a)*rw0+a*ra0)
    ref = (o['T0_C']+o['Tin_C'])/2+273.15
    def bouss(name, fn, ts):
        vals = [fn(t) for t in ts]
        rho = fn(ref)[0]
        delta = .001
        lo, hi = max(ts[0], ref-delta), min(ts[-1], ref+delta)
        beta = -(fn(hi)[0]-fn(lo)[0])/(hi-lo)/rho
        mat = '(%s fluid (density (boussinesq . %.15g)) (therm-exp-coeff (constant . %.15g)) %s)' % (
            name, rho, beta, ' '.join(pwl(key, ts, [v[k] for v in vals])
            for k, key in [(1,'specific-heat'),(2,'viscosity'),(3,'thermal-conductivity')]))
        return mat
    for name, fn in [('agua_ar_ref', lambda t: prop.mix(t,p,yg)), ('meg10', lambda t: prop.fluid('meg10',t))]:
        new = bouss(name, fn, prop.ts)
        text = expr(text, name, new)
    return text, yg


def turbulence_bc(block, k, omega, diameter):
    block = expr(block, 'ke-spec', '(ke-spec . 0)')
    block = constant(block, 'k', k)
    block = constant(block, 'o', omega)
    for key, val in [('turb-intensity',.05),('turb-hydraulic-diam',diameter),
                     ('turb-length-scale',.07*diameter)]:
        block = expr(block, key, '(%s . %.15g)' % (key,val))
    return block


def configure_case(template, prop, o):
    text = gzip.decompress(template.read_bytes()).decode('latin1')
    cut = text.index('(0 "Grid:")')
    head, body = text[:cut], text[cut:]
    cold = o['operacao'] == 'congelamento'
    sst = o['modelo'] == 'komega_SST'
    ref = 275.65 if cold else (o['Tin_C']+o['T0_C'])/2+273.15
    info = {}
    for key,val in [('temperature/default',o['T0_C']+273.15),('operating-temperature',ref),
                    ('operating-pressure',101325),('initial-operating-pressure',101325),
                    ('operating-density',prop.fluid('air',o['Tamb_C']+273.15)[0]),
                    ('floating-operating-pressure?','#f'),('use-operating-density?','#t'),
                    ('kw-sst-on?','#t' if sst else '#f'),('kw-low-re-mod?','#f'),
                    ('kw/buoyancy-production-in-tke?','#t' if sst else '#f'),
                    ('kw/buoyancy-full-model?','#f'),('k/default',1e-6),('omega/default',1.),
                    ('k/scheme',1 if sst else 0),('omega/scheme',1 if sst else 0),
                    ('udm/n-udm',3),('flow-time',0),('time-step',0),
                    ('physical-time-step',o['passo_s']),('physical-time-step-m1',o['passo_s']),
                    ('number-of-time-steps',math.ceil(o['duracao_s']/o['passo_s'])),
                    ('autosave/filename',json.dumps(o['nome']+'_auto')),
                    ('autosave/frequency/data',o['salvar_cada_passos']),
                    ('autosave/frequency/case',0),('energy/pressure-work?','#f'),
                    ('user-real-gas?','#f'),('user-real-gas-multi-component?','#f'),
                    ('title',json.dumps('APB desacoplado '+o['nome']))]:
        head = scalar(head, key, val)
    for key, val in [('rp-kw?',sst),('rp-turb?',sst),('rp-lam?',not sst),('sg-udm?',True)]:
        head,n = re.subn(r'\('+re.escape(key)+r' \. #[tf]\)',
                        '(%s . %s)' % (key, '#t' if val else '#f'),head)
        if n != 1:
            raise ValueError('Flag ausente/duplicada: '+key)
    # Hook references resolve after the library is compiled/loaded by the journal.
    for key, vals in [('udf/init-fcns',['apb_inicializar::libapb']),
                      ('udf/execute-at-end-fcns',['apb_monitor::libapb']),
                      ('udf/adjust-fcns',[])]:
        head = expr(head,key,'(%s (%s))' % (key,' '.join(json.dumps(v) for v in vals)))
    head = expr(head,'udf/libname','(udf/libname ("libapb"))')
    if not cold:
        head, info['fracao_massa_ar'] = thermal_materials(head,prop,o)
    fluid = 'meg50' if cold else 'meg10'
    rho, cp, mu, k = prop.fluid(fluid,o['Tin_C']+273.15)
    mdot = rho*o['vazao_Lmin']/60000
    u = o['vazao_Lmin']/60000/(math.pi*.003**2)
    kin = 1.5*(.05*u)**2
    omega = math.sqrt(kin)/(.09**.25*.07*.006)
    for name in ['top_port','bottom_port']:
        def change(b, name=name):
            b = constant(b,'t0',o['Tin_C']+273.15)
            if name == 'top_port':
                b = constant(b,'mass-flow',mdot)
            return turbulence_bc(b,kin,omega,.006)
        body = edit_zone(body,name,change)
    for name in ['cav_abertura','cav_teto','cav_lateral']:
        def change(b):
            if re.match(r'\(39 \(\d+ pressure-outlet ',b):
                return turbulence_bc(constant(b,'t0',o['Tamb_C']+273.15),1e-6,1.,1.2)
            return constant(b,'tinf',o['Tamb_C']+273.15)
        body = edit_zone(body,name,change)
    heater_volume = math.pi*((.136525+.0014)**2-.136525**2)*.3
    def heater(b):
        b = expr(b,'sources?','(sources? . %s)' % ('#t' if o['manta_W'] else '#f'))
        return expr(b,'source-terms','(source-terms (energy ((constant . %.15g) (inactive . #f) (profile "" ""))))' % (o['manta_W']/heater_volume))
    body = edit_zone(body,'manta',heater)
    if cold:
        for name in ['fluid_a','fluid_b','fluid_c']:
            def ice(b):
                b = expr(b,'laminar?','(laminar? . #t)')
                b = expr(b,'sources?','(sources? . #t)')
                return expr(b,'source-terms',
                    '(source-terms (x-momentum ((constant . 0) (inactive . #f) (profile "udf" "gelo_x::libapb"))) '
                    '(y-momentum ((constant . 0) (inactive . #f) (profile "udf" "gelo_y::libapb"))))')
            body = edit_zone(body,name,ice)
    info.update(mdot_kg_s=mdot,Re_porta_6mm=rho*u*.006/mu,
                Re_tubo_33p02mm=4*mdot/(math.pi*.03302*mu),
                k_entrada=kin,omega_entrada=omega,Tref_Boussinesq_C=ref-273.15,
                passos=math.ceil(o['duracao_s']/o['passo_s']),
                pressao_APB='indisponivel_no_congelamento' if cold else 'balanco_massa_desacoplado',
                native_ANSYS_executed=False)
    return head+body, info


def source_code(common, o):
    macros = dict(APB_T0=o['T0_C']+273.15,APB_TAMB=o['Tamb_C']+273.15,
                  APB_P0=o['P0_g_bar']*1e5+101325,APB_ALPHA0=o['ar_volume_pct']/100,
                  APB_FREEZING=int(o['operacao']=='congelamento'))
    # Floating literals also protect varargs (printf/Message with %g).
    config = '\n'.join('#define %s %s' % (k, str(int(v)) if k=='APB_FREEZING' else repr(float(v)))
                       for k,v in macros.items())
    config += '\n#define APB_TABLE_PATH "../../comum/agua_TP.csv"'
    config += '\n#define APB_CSV_PATH "%s_monitor.csv"' % o['nome']
    s = (common/'pressao_core.c.in').read_text(encoding='utf-8').replace('@CONFIG@',config)
    if o['operacao']=='congelamento':
        s += '\n' + (common/'gelo_funcoes.c.in').read_text(encoding='utf-8')
    else:
        s += '\nstatic double apb_liquid_fraction(double t){return 1.;}\n'
        s += 'static void apb_reset_ice_sources(void){}\nstatic void apb_check_ice_sources(void){}\n'
    s += '\n' + (common/'monitor.c.in').read_text(encoding='utf-8')
    return s


def make_journal(o, template):
    name = o['nome']
    lines = ['; APB Fluent 15, 2ddp SERIAL. NOVO ensaio: inicializa e reinicia CSV.',
             '; Working Directory = pasta deste journal; nao usar para retomar DAT.',
             '/file/start-transcript "%s_console.trn"' % name,
             '/file/read-case "../../comum/%s"' % template.name,
             '/define/user-defined/compiled-functions compile "libapb" yes "%s.c" "" ""' % name,
             '/define/user-defined/compiled-functions load "libapb"',
             '/file/read-case "%s.cas"' % name,
             '/mesh/check',
             '(rpsetvar \'udf/init-fcns (list "apb_inicializar::libapb"))',
             '(rpsetvar \'udf/execute-at-end-fcns (list "apb_monitor::libapb"))',
             '/solve/initialize/initialize-flow',
             '/define/user-defined/execute-on-demand "apb_verificar::libapb"',
             '/file/write-case-data "%s_inicial.cas.gz"' % name]
    if o['executar']:
        lines += ['/solve/dual-time-iterate %d %d' % (
            math.ceil(o['duracao_s']/o['passo_s']),o['iteracoes_por_passo']),
            '/file/write-case-data "%s_final.cas.gz"' % name]
    if o['executar']:
        lines += ['/file/stop-transcript']
    else:
        lines += ['; Transcript permanece ativo para registrar tambem o calculo manual.']
    lines += ['; Fluent permanece aberto para inspecao.']
    return '\n'.join(lines)+'\n'


def prepare(options, root=ROOT):
    root = Path(root)
    if not str(root.resolve()).isascii():
        raise ValueError('Fluent 15: extraia o pacote em caminho sem acentos, por exemplo C:\\APB.')
    o = check_options(options)
    parent = root/'simulacoes'
    name = o['nome']
    version = 1
    while (parent/o['nome']).exists():
        version += 1
        o['nome'] = name+'_v%02d' % version
    common = root/'comum'
    kind = 'congelamento' if o['operacao']=='congelamento' else 'termico'
    template = common/('%s_%s.cas.gz' % (kind,o['montagem']))
    prop = Properties(common)
    text,info = configure_case(template,prop,o)
    source = source_code(common,o)
    journal = make_journal(o,template)
    out = parent/o['nome']
    if len(str(out.resolve()/'libapb/win64/2ddp/libudf.dll'))>240:
        raise ValueError('Caminho muito longo para Fluent 15. Use uma raiz curta, como C:\\APB, ou um nome menor.')
    out.mkdir(parents=True,exist_ok=False)
    try:
        (out/(o['nome']+'.cas')).write_bytes(text.encode('latin1'))
        (out/(o['nome']+'.c')).write_text(source,encoding='ascii')
        (out/'iniciar.jou').write_text(journal,encoding='ascii')
        (out/'opcoes.json').write_text(json.dumps(o,indent=2),encoding='utf-8')
        post=(common/'pos.cse').read_text(encoding='utf-8')
        post=post.replace("$saida = 'resumo_cfd.csv'", "$saida = '%s_termico.csv'" % o['nome'])
        (out/(o['nome']+'_pos.cse')).write_text(post,encoding='utf-8')
        with (out/(o['nome']+'_propriedades.csv')).open('w',newline='',encoding='ascii') as f:
            w=csv.writer(f);w.writerow(['material','T_K',*prop.fields])
            for name,ts in [('meg50' if kind=='congelamento' else 'meg10',
                             [253.15+i for i in range(51)] if kind=='congelamento' else prop.ts),
                            ('air',prop.ts)]:
                for t in ts:w.writerow([name,t,*prop.fluid(name,t)])
            if kind!='congelamento':
                for t in prop.ts:w.writerow(['agua_ar_ref',t,*prop.mix(t,o['P0_g_bar']*1e5+101325,info['fracao_massa_ar'])])
            else:
                # Reuse exactly the phase-change table of the configured CAS.
                start=text.index('(agua_fase fluid ')
                material=text[start:span(text,start)]
                fields=[]
                for field in ['specific-heat','viscosity','thermal-conductivity']:
                    a=material.index('('+field+' ')
                    pairs=re.findall(r'\(([-+0-9.eE]+) \. ([-+0-9.eE]+)\)',material[a:span(material,a)])
                    fields.append([(float(t),float(v)) for t,v in pairs])
                for i,(t,cp) in enumerate(fields[0]):
                    w.writerow(['agua_fase',t,998.206,cp,fields[1][i][1],fields[2][i][1]])
        info['opcoes']=o
        (out/(o['nome']+'_resumo.json')).write_text(json.dumps(info,indent=2),encoding='utf-8')
    except Exception:
        shutil.rmtree(out)
        raise
    return out,info


def launch(out, o):
    exe = Path(o['fluent_exe'])
    if os.name != 'nt' or not exe.is_file():
        raise ValueError('Executavel Fluent nao encontrado: '+str(exe))
    if not (shutil.which('nmake') and shutil.which('cl')):
        raise ValueError('Abra o painel usando Iniciar.cmd para preparar o compilador.')
    # -i supplies the journal as an argument; no command string or shell quoting.
    return subprocess.Popen([str(exe),'2ddp','-i','iniciar.jou'],cwd=out)


def gui():
    import tkinter as tk
    from tkinter import ttk,messagebox,filedialog
    win=tk.Tk();win.title('APB - preparar simulacao');win.resizable(False,False)
    frame=ttk.Frame(win,padding=15);frame.grid()
    vals={}
    def field(row,label,key,choices=None):
        ttk.Label(frame,text=label).grid(row=row,column=0,sticky='w',padx=(0,14),pady=3)
        v=tk.StringVar(value=str(DEFAULTS[key]));vals[key]=v
        w=ttk.Combobox(frame,textvariable=v,values=choices,state='readonly',width=36) if choices else ttk.Entry(frame,textvariable=v,width=39)
        w.grid(row=row,column=1,sticky='ew',pady=3)
        return w
    operation=field(0,'Operacao','operacao',['producao','injecao','congelamento'])
    field(1,'Entrada [C]','Tin_C');field(2,'Temperatura inicial [C]','T0_C')
    field(3,'Vazao [L/min]','vazao_Lmin')
    field(4,'Montagem','montagem',['ambiente','cavidade'])
    field(5,'Modelo viscoso','modelo',['laminar','komega_SST'])
    field(6,'Manta [W]','manta_W');field(7,'Ambiente [C]','Tamb_C')
    field(8,'Pressao inicial anulares [bar g]','P0_g_bar')
    field(9,'Ar inicial no estado T0/P0 [% vol]','ar_volume_pct')
    field(10,'Passo de tempo [s]','passo_s');field(11,'Duracao [s]','duracao_s')
    field(12,'Iteracoes maximas por passo','iteracoes_por_passo')
    field(13,'Autosave a cada N passos','salvar_cada_passos')
    field(14,'Nome (vazio = automatico)','nome')
    field(15,'Executavel Fluent 15','fluent_exe')
    run=tk.BooleanVar(value=False)
    ttk.Checkbutton(frame,text='Executar os passos e salvar o resultado final',variable=run).grid(row=16,column=0,columnspan=2,sticky='w',pady=6)
    hint=tk.StringVar(value='Producao/injecao: pressao desacoplada. Volumes rigidos.')
    ttk.Label(frame,textvariable=hint,wraplength=570).grid(row=17,column=0,columnspan=2,sticky='w',pady=5)
    status=tk.StringVar(value='Somente o caso escolhido sera gerado. Nomes existentes recebem _v02, _v03...')
    ttk.Label(frame,textvariable=status,wraplength=570).grid(row=19,column=0,columnspan=2,sticky='w',pady=8)
    buttons=ttk.Frame(frame);buttons.grid(row=18,column=0,columnspan=2,sticky='ew')
    active=[]
    def presets(event=None):
        mode=vals['operacao'].get()
        for key,v in MODE_PRESETS[mode].items():
            vals[key].set(str(v))
        hint.set('Congelamento termico: MEG 50% no circuito; pressao APB indisponivel.' if mode=='congelamento'
                 else 'Producao/injecao: MEG 10% no circuito, agua/ar nos anulares; volumes rigidos.')
    operation.bind('<<ComboboxSelected>>',presets)
    def execute(open_fluent=False):
        try:
            if any(p.poll() is None for p in active):
                raise ValueError('Feche o Fluent aberto por este painel antes de preparar outro caso.')
            o={k:v.get() for k,v in vals.items()};o['executar']=run.get()
            out,info=prepare(o)
            status.set('Preparado: '+str(out))
            if open_fluent:
                active.append(launch(out,info['opcoes']))
            else:
                messagebox.showinfo('Caso preparado','Pasta:\n'+str(out)+'\n\nNo Fluent 2ddp SERIAL, use essa pasta como Working Directory e leia iniciar.jou.',parent=win)
        except Exception as exc:
            messagebox.showerror('APB',str(exc),parent=win)
    def load_options():
        path=filedialog.askopenfilename(title='Carregar opcoes',filetypes=[('Opcoes JSON','*.json')])
        if not path:return
        try:
            o=check_options(json.loads(Path(path).read_text(encoding='utf-8-sig')))
            for k,v in vals.items():v.set(str(o[k]))
            run.set(o['executar'])
        except Exception as exc:messagebox.showerror('APB',str(exc),parent=win)
    ttk.Button(buttons,text='Preparar e abrir Fluent',command=lambda:execute(True)).pack(side='left',padx=(0,8))
    ttk.Button(buttons,text='Somente preparar',command=execute).pack(side='left',padx=(0,8))
    ttk.Button(buttons,text='Carregar opcoes',command=load_options).pack(side='left')
    win.mainloop()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config',type=Path,help='JSON com as opcoes; prepara sem GUI')
    p.add_argument('--abrir',action='store_true',help='Abre Fluent apos preparar --config')
    a=p.parse_args()
    if not a.config:
        gui();return
    out,info=prepare(json.loads(a.config.read_text(encoding='utf-8-sig')))
    print('Preparado:',out)
    print(json.dumps(info,indent=2))
    if a.abrir:launch(out,info['opcoes'])


if __name__=='__main__':
    main()
