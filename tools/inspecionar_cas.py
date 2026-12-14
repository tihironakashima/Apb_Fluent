"""Inspeciona malha 2D de um caso/malha Fluent em ASCII (.cas, .cas.gz, .msh).

Lista zonas de células (células, extensão, volume 360°, tamanhos de célula) e
zonas de face (tipo, extensão, área 360°). Não usa ANSYS; lê o texto do arquivo.
Supõe 2D axisimétrico (x axial, y radial) e faces lineares de 2 nós, como na
malha v1. Malha binária (seções 2010/3010...) não é suportada.

Uso:
    python tools/inspecionar_cas.py legacy/APB_Desacoplado/comum/termico_ambiente.cas.gz
    python tools/inspecionar_cas.py caso.cas --json resumo.json
"""
from pathlib import Path
from collections import defaultdict
import argparse
import gzip
import json
import math
import re
import statistics


def ler(caminho):
    dados = Path(caminho).read_bytes()
    if dados[:2] == b'\x1f\x8b':
        dados = gzip.decompress(dados)
    return dados.decode('latin1')


def secao(texto, inicio):
    fim = texto.index('))', inicio)
    return texto[inicio:fim].strip().split('\n')


def inspecionar(texto):
    if re.search(r'^\((2010|3010|2012|2013|3012|3013) ', texto, re.M):
        raise ValueError('Malha binária: exporte em ASCII para inspecionar.')
    nomes = {int(m.group(1)): (m.group(2), m.group(3))
             for m in re.finditer(r'\(39 \((\d+) (\S+) (\S+) 1\)', texto)}
    nomes.update({int(m.group(1)): (m.group(2), m.group(3))
                  for m in re.finditer(r'\(45 \((\d+) (\S+) ([^\s()]+)\)', texto)})
    m = re.search(r'\(10 \(1 1 ([0-9a-f]+) 1 2\)\(\n', texto)
    if not m:
        raise ValueError('Seção de nós 2D ASCII não encontrada.')
    xy = [tuple(map(float, l.split())) for l in secao(texto, m.end())]
    celulas = {}
    for m in re.finditer(r'\(12 \(([0-9a-f]+) ([0-9a-f]+) ([0-9a-f]+) ([0-9a-f]+) ([0-9a-f]+)\)\)', texto):
        z, a, b = (int(m.group(i), 16) for i in (1, 2, 3))
        if z:
            celulas[z] = (a, b)
    ncel = max(b for _, b in celulas.values())
    area = [0.0] * (ncel + 1)
    yA = [0.0] * (ncel + 1)
    nos = defaultdict(set)
    faces = {}
    for m in re.finditer(r'\(13 \(([0-9a-f]+) ([0-9a-f]+) ([0-9a-f]+) ([0-9a-f]+) ([0-9a-f]+)\)\(\n', texto):
        z = int(m.group(1), 16)
        comp = comp_y = 0.0
        xs, ys = [], []
        linhas = secao(texto, m.end())
        for l in linhas:
            p = [int(v, 16) for v in l.split()]
            if len(p) == 5:
                p = p[1:]
            n0, n1, c0, c1 = p
            (x0, y0), (x1, y1) = xy[n0 - 1], xy[n1 - 1]
            cr = x0 * y1 - x1 * y0
            for c, s in ((c0, 1), (c1, -1)):
                if c:
                    area[c] += s * cr / 2
                    yA[c] += s * cr * (y0 + y1) / 6
                    nos[c].update((n0, n1))
            L = math.hypot(x1 - x0, y1 - y0)
            comp += L
            comp_y += L * (y0 + y1) / 2
            xs += [x0, x1]
            ys += [y0, y1]
        nome, tipo = nomes.get(z, ('?', '?'))[1], nomes.get(z, ('?', '?'))[0]
        faces[z] = dict(nome=nome, tipo=tipo, faces=len(linhas), x=[min(xs), max(xs)],
                        r=[min(ys), max(ys)], comprimento_m=comp, area_360_m2=2 * math.pi * comp_y)
    zonas = {}
    for z, (a, b) in sorted(celulas.items()):
        dx, dy, xc, yc = [], [], [], []
        for c in range(a, b + 1):
            X = [xy[n - 1][0] for n in nos[c]]
            Y = [xy[n - 1][1] for n in nos[c]]
            dx.append(max(X) - min(X))
            dy.append(max(Y) - min(Y))
            xc.append(round(sum(X) / len(X), 6))
            yc.append(round(sum(Y) / len(Y), 6))
        nome, tipo = nomes.get(z, ('?', '?'))[1], nomes.get(z, ('?', '?'))[0]
        zonas[z] = dict(
            nome=nome, tipo=tipo, celulas=b - a + 1,
            x=[min(xc) - dx[xc.index(min(xc))] / 2, max(xc) + dx[xc.index(max(xc))] / 2],
            r=[min(yc) - dy[yc.index(min(yc))] / 2, max(yc) + dy[yc.index(max(yc))] / 2],
            volume_360_m3=2 * math.pi * sum(abs(v) for v in yA[a:b + 1]),
            dx_mm=[1e3 * min(dx), 1e3 * statistics.median(dx), 1e3 * max(dx)],
            dr_mm=[1e3 * min(dy), 1e3 * statistics.median(dy), 1e3 * max(dy)],
            camadas_axiais=len(set(xc)), camadas_radiais=len(set(yc)))
    return zonas, faces


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('arquivo', type=Path)
    ap.add_argument('--json', type=Path, help='grava o resumo em JSON')
    a = ap.parse_args()
    zonas, faces = inspecionar(ler(a.arquivo))
    total = sum(z['celulas'] for z in zonas.values())
    print('ZONAS DE CÉLULAS (total %d células)' % total)
    print('%4s %-16s %-6s %7s %17s %19s %11s %21s %21s %9s' % (
        'id', 'nome', 'tipo', 'células', 'x [m]', 'r [m]', 'V360 [L]', 'dx min/med/max [mm]',
        'dr min/med/max [mm]', 'camadas'))
    for z, d in zonas.items():
        print('%4d %-16s %-6s %7d %8.4f..%-7.4f %9.5f..%-8.5f %11.4f %6.2f/%6.2f/%6.2f %6.2f/%6.2f/%6.2f %4dx%-4d' % (
            z, d['nome'], d['tipo'], d['celulas'], d['x'][0], d['x'][1], d['r'][0], d['r'][1],
            1e3 * d['volume_360_m3'], *d['dx_mm'], *d['dr_mm'], d['camadas_axiais'], d['camadas_radiais']))
    print('\nZONAS DE FACE (sem interior/shadow)')
    for z, d in sorted(faces.items()):
        if d['tipo'] == 'interior' or d['nome'].endswith('_shadow'):
            continue
        print('%4d %-24s %-18s %5d faces  x=%.4f..%.4f  r=%.5f..%.5f  A360=%.4e m2' % (
            z, d['nome'], d['tipo'], d['faces'], d['x'][0], d['x'][1], d['r'][0], d['r'][1], d['area_360_m2']))
    print('\nObs.: "camadas" conta centroides distintos; em zonas não retangulares é só indicativo.')
    if a.json:
        a.json.write_text(json.dumps(dict(zonas=zonas, faces=faces), indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
