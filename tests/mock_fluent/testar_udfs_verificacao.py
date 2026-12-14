"""Compila e testa as UDFs das verificações da Pergunta 1 (cavidade e tubo) no Fluent simulado.

Uso (na raiz): python tests/mock_fluent/testar_udfs_verificacao.py
"""
from pathlib import Path
import math
import subprocess
import sys
import tempfile

RAIZ = Path(__file__).resolve().parents[2]
MOCK = Path(__file__).resolve().parent

DRIVER = r'''
#include "udf.h"
#include SRC
int main(void)
{
    Thread t; int k, n = %(n)d; real dS[1]; double soma = 0.0, s, R = 0.01651;
    t.id = 1; t.n = n;
    t.T = calloc(n, sizeof(real)); t.x = calloc(n, sizeof(real)); t.y = calloc(n, sizeof(real));
    t.udm[0] = calloc(n, sizeof(real));
    for (k = 0; k < n; k++) { t.T[k] = 305.0; t.x[k] = 0.0; t.y[k] = (k + 0.5) * R / n; }
#ifdef CAVIDADE
    s = empuxo_y(0, &t, dS, 0);
    printf("%%.10g %%.10g\n", s, dS[0]);
#else
    perfil_parabolico(&t, 0);
    for (k = 0; k < n; k++) soma += t.udm[0][k] * 2.0 * 3.14159265358979 * t.y[k] * (R / n);
    printf("%%.10g\n", soma);
#endif
    return 0;
}
'''


def compilar_rodar(fonte, extra, n):
    with tempfile.TemporaryDirectory() as d:
        drv = Path(d) / 'drv.c'
        drv.write_text(DRIVER % dict(n=n))
        exe = Path(d) / 'drv'
        cmd = ['gcc', '-std=c89', '-pedantic', '-Wall', '-Wextra', '-I', str(MOCK), '-DSRC="%s"' % fonte.as_posix(),
               *extra, str(drv), '-lm', '-o', str(exe)]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError(r.stderr)
        avisos = [l for l in r.stderr.splitlines() if 'warning' in l and 'drv.c' not in l and 'udf.h' not in l]
        return subprocess.run([str(exe)], capture_output=True, text=True, check=True).stdout.split(), avisos


falhas = 0
cav = RAIZ / 'casos/P1_troca_de_calor/01_verif_cavidade/empuxo_cavidade.c'
out, av = compilar_rodar(cav, ['-DCAVIDADE'], 1)
esperado = 1.177 * 3.5407e-3 * 5.0 * 9.81
ok = abs(float(out[0]) / esperado - 1) < 1e-9 and float(out[1]) == 0.0
print('empuxo_y: S = %s N/m3 (esperado %.6g, para cima) -> %s' % (out[0], esperado, 'OK' if ok else 'FALHA'))
falhas += not ok
tubo = RAIZ / 'casos/P1_troca_de_calor/02_verif_tubo/perfil_entrada.c'
out, av2 = compilar_rodar(tubo, [], 2000)
vazao = float(out[0])
esperado = 3.02847e-3 * math.pi * 0.01651 ** 2
ok = abs(vazao / esperado - 1) < 1e-5
print('perfil_parabolico: Q = %.6e m3/s (esperado U*pi*R^2 = %.6e) -> %s' % (vazao, esperado, 'OK' if ok else 'FALHA'))
falhas += not ok
for a in av + av2:
    print('  aviso:', a)
sys.exit(1 if falhas else 0)
