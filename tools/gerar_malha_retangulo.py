"""Gera malha 2D estruturada de um retângulo em formato Fluent ASCII (.msh).

Usada só nos casos de verificação (cavidade plana, tubo axisimétrico). A malha
da bancada é feita por você no ANSYS Meshing.

Convenção conferida num .cas gravado pelo Fluent 15: em cada face, a célula
c0 fica à ESQUERDA do sentido nó n0 -> nó n1.

Uso:
    python tools/gerar_malha_retangulo.py cavidade saida.msh
    python tools/gerar_malha_retangulo.py tubo saida.msh
Depois confira com: python tools/inspecionar_cas.py saida.msh
"""
from pathlib import Path
import math
import sys

TIPOS = {'interior': 2, 'wall': 3, 'pressure-outlet': 5, 'symmetry': 7,
         'velocity-inlet': 10, 'mass-flow-inlet': 20, 'axis': 37}


def distribuicao(n, beta, lado):
    """Coordenadas adimensionais 0..1 com n células.
    lado='ambos' agrupa nas duas pontas; 'fim' agrupa perto de 1; beta=0 é uniforme."""
    if beta == 0:
        return [k / n for k in range(n + 1)]
    out = []
    for k in range(n + 1):
        xi = k / n
        if lado == 'ambos':
            s = 0.5 * (1 + math.tanh(beta * (xi - 0.5)) / math.tanh(beta / 2))
        elif lado == 'fim':
            s = 1 + math.tanh(beta * (xi - 1)) / math.tanh(beta)
        else:
            raise ValueError(lado)
        out.append(s)
    out[0], out[-1] = 0.0, 1.0
    return out


def gerar(caminho, x0, x1, y0, y1, sx, sy, nomes, tipos, fluido, titulo):
    """sx, sy: listas 0..1; nomes/tipos: dict com 'baixo' (y=y0), 'cima' (y=y1),
    'esq' (x=x0), 'dir' (x=x1)."""
    nx, ny = len(sx) - 1, len(sy) - 1
    xs = [x0 + (x1 - x0) * s for s in sx]
    ys = [y0 + (y1 - y0) * s for s in sy]
    no = lambda i, j: j * (nx + 1) + i + 1
    cel = lambda i, j: j * nx + i + 1
    interior, borda = [], {k: [] for k in ('baixo', 'cima', 'esq', 'dir')}
    for j in range(ny):                       # faces verticais (x = const)
        for i in range(nx + 1):
            if i == 0:
                borda['esq'].append((no(0, j + 1), no(0, j), cel(0, j), 0))
            elif i == nx:
                borda['dir'].append((no(nx, j), no(nx, j + 1), cel(nx - 1, j), 0))
            else:
                interior.append((no(i, j), no(i, j + 1), cel(i - 1, j), cel(i, j)))
    for j in range(ny + 1):                   # faces horizontais (y = const)
        for i in range(nx):
            if j == 0:
                borda['baixo'].append((no(i, 0), no(i + 1, 0), cel(i, 0), 0))
            elif j == ny:
                borda['cima'].append((no(i + 1, ny), no(i, ny), cel(i, ny - 1), 0))
            else:
                interior.append((no(i, j), no(i + 1, j), cel(i, j), cel(i, j - 1)))
    nn, nc = (nx + 1) * (ny + 1), nx * ny
    nf = len(interior) + sum(len(v) for v in borda.values())
    h = lambda v: '%x' % v
    linhas = ['(0 "%s")' % titulo, '(2 2)',
              '(10 (0 1 %s 0 2))' % h(nn), '(12 (0 1 %s 0))' % h(nc), '(13 (0 1 %s 0))' % h(nf),
              '(10 (1 1 %s 1 2)(' % h(nn)]
    for j in range(ny + 1):
        for i in range(nx + 1):
            linhas.append('%.12g %.12g' % (xs[i], ys[j]))
    linhas.append('))')
    linhas.append('(12 (2 1 %s 1 3))' % h(nc))
    zid, primeiro, zonas = 3, 1, [(2, 'fluid', fluido)]
    for nome, lista, tipo in [('interior-' + fluido, interior, 'interior')] + \
            [(nomes[k], borda[k], tipos[k]) for k in ('baixo', 'dir', 'cima', 'esq')]:
        ultimo = primeiro + len(lista) - 1
        linhas.append('(13 (%s %s %s %s 2)(' % (h(zid), h(primeiro), h(ultimo), h(TIPOS[tipo])))
        linhas += ['%s %s %s %s' % tuple(h(v) for v in f) for f in lista]
        linhas.append('))')
        zonas.append((zid, tipo, nome))
        zid, primeiro = zid + 1, ultimo + 1
    for z, tipo, nome in zonas:
        # mesmo formato de nomes de zona da malha v1, que o Fluent 15 leu
        linhas.append('(39 (%d %s %s 1)())' % (z, tipo, nome))
    Path(caminho).write_text('\n'.join(linhas) + '\n', encoding='ascii')
    return dict(nos=nn, celulas=nc, faces=nf,
                dx_min=min(b - a for a, b in zip(xs, xs[1:])), dy_min=min(b - a for a, b in zip(ys, ys[1:])))


def cavidade(caminho):
    """Cavidade quadrada 0,1 m (de Vahl Davis): x horizontal, y vertical (g = -y)."""
    s = distribuicao(100, 2.5, 'ambos')
    return gerar(caminho, 0.0, 0.1, 0.0, 0.1, s, s,
                 dict(baixo='parede_baixo', cima='parede_cima', esq='parede_quente', dir='parede_fria'),
                 dict(baixo='wall', cima='wall', esq='wall', dir='wall'),
                 'ar', 'Cavidade 0,1 m de Vahl Davis; x horizontal, y vertical')


def tubo(caminho):
    """Tubo axisimétrico D = 33,02 mm, L = 40 D: x axial, y radial (eixo em y = 0)."""
    R = 0.03302 / 2
    sx = distribuicao(400, 0, 'ambos')
    sy = distribuicao(30, 2.0, 'fim')
    return gerar(caminho, 0.0, 40 * 0.03302, 0.0, R, sx, sy,
                 dict(baixo='eixo', cima='parede', esq='entrada', dir='saida'),
                 dict(baixo='axis', cima='wall', esq='velocity-inlet', dir='pressure-outlet'),
                 'liquido', 'Tubo D 33,02 mm L 40D axisimetrico; x axial, y radial')


if __name__ == '__main__':
    if len(sys.argv) != 3 or sys.argv[1] not in ('cavidade', 'tubo'):
        sys.exit(__doc__)
    info = {'cavidade': cavidade, 'tubo': tubo}[sys.argv[1]](sys.argv[2])
    print(info)
