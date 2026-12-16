"""Testa UDFs geradas no Fluent SIMULADO (sem ANSYS).

Para cada cenário: copia o pacote para uma pasta temporária, gera o caso com o
preparar.py da versão escolhida, compila a UDF com tests/mock_fluent/driver.c,
roda N passos com um campo de temperatura prescrito e confere a pressão do
monitor contra um cálculo independente em Python (mesma tabela de água).

Uso (na raiz do repositório):
    python tests/mock_fluent/rodar_mock.py
    python tests/mock_fluent/rodar_mock.py --pacote legacy/APB_Desacoplado --manter

Requer gcc no PATH (Linux/WSL/MinGW). Só biblioteca padrão do Python.
Sai com código 1 se algum critério falhar.
"""
from pathlib import Path
import argparse
import bisect
import csv
import json
import math
import shutil
import subprocess
import sys
import tempfile

RAIZ = Path(__file__).resolve().parents[2]
MOCK = Path(__file__).resolve().parent
R_AR = 287.05
# O v1 congelado chama Data_Valid_P() dentro do DEFINE_INIT, o que para a
# inicialização no Fluent 15 real (docs/revisao_v1.md, R17; legacy/ é só leitura).
# Para continuar testando o núcleo de pressão do v1, só esse pacote é
# compilado com dados válidos na inicialização. Outro pacote usa o padrão real.
V1_CONGELADO = (RAIZ / 'legacy' / 'APB_Desacoplado').resolve()

CENARIOS = [
    dict(nome='producao_ar05', opcoes=dict(operacao='producao', Tin_C=50, T0_C=20, P0_g_bar=20,
         ar_volume_pct=0.5), dT=(30.0, 25.0, 20.0), passos=20, dt=1.0, grad=0.5),
    dict(nome='producao_sem_ar', opcoes=dict(operacao='producao', Tin_C=80, T0_C=20, P0_g_bar=2,
         ar_volume_pct=0.0), dT=(25.0, 20.0, 15.0), passos=20, dt=1.0, grad=0.3),
    dict(nome='injecao', opcoes=dict(operacao='injecao', Tin_C=20, T0_C=50, P0_g_bar=175,
         ar_volume_pct=0.0, manta_W=250), dT=(-20.0, -15.0, -12.0), passos=20, dt=1.0, grad=0.3),
    dict(nome='congelamento', opcoes=dict(operacao='congelamento'), dT=(-25.0, -25.0, -25.0),
         passos=50, dt=0.02, grad=0.4),
]


class Agua:
    """Interpolação bilinear rho(T, p) da mesma tabela lida pela UDF."""

    def __init__(self, caminho):
        with open(caminho, encoding='ascii') as f:
            linhas = [l for l in f if not l.startswith('#')]
        dados = list(csv.DictReader(linhas))
        self.ts = sorted({float(r['T_K']) for r in dados})
        self.ps = sorted({float(r['Pabs_Pa']) for r in dados})
        self.rho = {(float(r['T_K']), float(r['Pabs_Pa'])): float(r['rho_kg_m3']) for r in dados}

    def __call__(self, t, p):
        i = min(max(bisect.bisect_right(self.ts, t) - 1, 0), len(self.ts) - 2)
        j = min(max(bisect.bisect_right(self.ps, p) - 1, 0), len(self.ps) - 2)
        t0, t1, p0, p1 = self.ts[i], self.ts[i + 1], self.ps[j], self.ps[j + 1]
        u, w = (t - t0) / (t1 - t0), (p - p0) / (p1 - p0)
        r = self.rho
        return ((1 - u) * ((1 - w) * r[t0, p0] + w * r[t0, p1]) +
                u * ((1 - w) * r[t1, p0] + w * r[t1, p1]))


def pressao_referencia(agua, campo, T0, P0, a0):
    """Raiz de sum(rho_eq V) = m0 por bissecção (implementação independente)."""
    rw0 = agua(T0, P0)
    ra0 = P0 / (R_AR * T0)
    yg = a0 * ra0 / ((1 - a0) * rw0 + a0 * ra0)
    vol = sum(v for v, _ in campo)
    m0 = ((1 - a0) * rw0 + a0 * ra0) * vol

    def massa(p):
        return sum(v / ((1 - yg) / agua(t, p) + yg * R_AR * t / p) for v, t in campo)

    lo, hi = agua.ps[0], agua.ps[-1]
    if massa(lo) > m0 or massa(hi) < m0:
        return float('nan')
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if massa(mid) > m0:
            hi = mid
        else:
            lo = mid
        if hi - lo < 1e-3:
            break
    return 0.5 * (lo + hi)


def rodar(cenario, pacote, gcc, manter):
    falhas = []
    tmp = Path(tempfile.mkdtemp(prefix='apb_mock_'))
    try:
        copia = tmp / 'pacote'
        shutil.copytree(pacote, copia, ignore=shutil.ignore_patterns('simulacoes'))
        cfg = tmp / 'opcoes.json'
        cfg.write_text(json.dumps(dict(cenario['opcoes'], nome='mock_' + cenario['nome'])), encoding='utf-8')
        r = subprocess.run([sys.executable, '-I', str(copia / 'preparar.py'), '--config', str(cfg)],
                           capture_output=True, text=True)
        if r.returncode:
            return ['preparar.py falhou: ' + r.stderr[-400:]]
        sim = copia / 'simulacoes' / ('mock_' + cenario['nome'])
        fonte = sim / ('mock_' + cenario['nome'] + '.c')
        exe = tmp / 'mock_apb'
        cmd = [gcc, '-std=c89', '-pedantic', '-Wall', '-Wextra', '-O2', '-I', str(MOCK),
               '-DAPB_SRC="%s"' % fonte.as_posix(), str(MOCK / 'driver.c'), '-lm', '-o', str(exe)]
        if pacote == V1_CONGELADO:
            cmd.insert(1, '-DMOCK_DADOS_VALIDOS_NA_INIT=1')
        r = subprocess.run(cmd, capture_output=True, text=True)
        avisos = [l for l in r.stderr.splitlines() if 'warning' in l]
        if r.returncode:
            return ['compilação falhou:\n' + r.stderr[-1500:]]
        dTA, dTB, dTC = cenario['dT']
        r = subprocess.run([str(exe), str(dTA), str(dTB), str(dTC), str(cenario['passos']),
                            str(cenario['dt']), str(cenario['grad'])], cwd=sim, capture_output=True, text=True)
        if r.returncode:
            return ['execução falhou:\n' + r.stdout[-800:] + r.stderr[-800:]]
        with open(sim / ('mock_' + cenario['nome'] + '_monitor.csv')) as f:
            mon = list(csv.DictReader(f))
        if len(mon) != cenario['passos'] + 1:
            falhas.append('monitor com %d linhas, esperado %d' % (len(mon), cenario['passos'] + 1))
        o = json.loads((sim / 'opcoes.json').read_text(encoding='utf-8'))
        frio = o['operacao'] == 'congelamento'
        T0, P0, a0 = o['T0_C'] + 273.15, o['P0_g_bar'] * 1e5 + 101325, o['ar_volume_pct'] / 100
        campo = {34: [], 35: [], 36: []}
        with open(sim / 'mock_campo_final.csv') as f:
            for row in csv.DictReader(f):
                campo[int(row['zona'])].append((float(row['V_m3']), float(row['T_K'])))
        agua = Agua(copia / 'comum' / 'agua_TP.csv')
        resumo = []
        for k, (zona, letra) in enumerate(zip((34, 35, 36), 'ABC')):
            ini, fim = mon[0], mon[-1]
            V = sum(v for v, _ in campo[zona])
            if abs(float(fim['V_%s_m3' % letra]) / V - 1) > 1e-9:
                falhas.append('%s: volume 360 graus difere' % letra)
            if frio:
                fl = [float(m['fliq_%s' % letra]) for m in mon]
                if not (fl[0] == 1.0 and all(0 <= x <= 1 for x in fl) and fl[-1] < fl[0]):
                    falhas.append('%s: fração líquida inconsistente %s' % (letra, fl[:3] + fl[-3:]))
                if fim['status_%s' % letra] != '10':
                    falhas.append('%s: status esperado 10 no congelamento' % letra)
                resumo.append('%s fliq_final=%.3f' % (letra, fl[-1]))
                continue
            # Tolerância de 1 Pa: o critério de parada da UDF é resíduo de massa 1e-12,
            # que no líquido sem ar equivale a ~2e-3 Pa.
            if ini['status_%s' % letra] != '0' or abs(float(ini['P_%s_abs_bar' % letra]) * 1e5 - P0) > 1.0:
                falhas.append('%s: estado inicial não reproduz P0' % letra)
            pref = pressao_referencia(agua, campo[zona], T0, P0, a0)
            pudf = float(fim['P_%s_abs_bar' % letra]) * 1e5 if fim['status_%s' % letra] == '0' else float('nan')
            if math.isnan(pref) != math.isnan(pudf) or (not math.isnan(pref) and abs(pudf / pref - 1) > 1e-6):
                falhas.append('%s: P UDF=%.6g Pa, referência=%.6g Pa' % (letra, pudf, pref))
            resumo.append('%s %.2f bar abs (ref %.2f)' % (letra, pudf / 1e5, pref / 1e5))
        print('  ' + '; '.join(resumo))
        if avisos:
            print('  avisos do compilador: %d (ex.: %s)' % (len(avisos), avisos[0].strip()[:120]))
        return falhas
    finally:
        if manter:
            print('  arquivos mantidos em', tmp)
        else:
            shutil.rmtree(tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--pacote', type=Path, default=RAIZ / 'legacy' / 'APB_Desacoplado')
    ap.add_argument('--gcc', default='gcc')
    ap.add_argument('--manter', action='store_true', help='não apaga a pasta temporária')
    a = ap.parse_args()
    if not shutil.which(a.gcc):
        sys.exit('gcc não encontrado; instale MinGW/WSL ou ajuste --gcc')
    total = 0
    if a.pacote.resolve() == V1_CONGELADO:
        print('Aviso: v1 congelado testado com Data_Valid_P() = 1 na inicialização (R17).')
    for c in CENARIOS:
        print('Cenário', c['nome'])
        falhas = rodar(c, a.pacote.resolve(), a.gcc, a.manter)
        for f in falhas:
            print('  FALHA:', f)
        print('  ' + ('OK' if not falhas else 'REPROVADO'))
        total += len(falhas)
    sys.exit(1 if total else 0)


if __name__ == '__main__':
    main()
