"""Compila e roda, no Fluent simulado, a UDF de cada caso em casos/<pergunta>/NN_*/
que tenha opcoes.json (casos gerados pelo preparar.py do v1).

Roda numa cópia temporária de casos/, a partir da pasta de cada caso, então
também confere o caminho relativo ../../comum usado pela UDF e pelo journal.
Não roda ANSYS. Uso (na raiz): python tests/mock_fluent/testar_casos.py
"""
from pathlib import Path
import csv
import json
import shutil
import subprocess
import sys
import tempfile

RAIZ = Path(__file__).resolve().parents[2]
MOCK = Path(__file__).resolve().parent


def main():
    falhas = 0
    with tempfile.TemporaryDirectory() as d:
        copia = Path(d) / 'casos'
        shutil.copytree(RAIZ / 'casos', copia)
        for pasta in sorted(p.parent for p in copia.glob('*/[0-9][0-9]_*/opcoes.json')):
            op = pasta / 'opcoes.json'
            if not op.exists():
                continue
            nome = json.loads(op.read_text(encoding='utf-8'))['nome']
            for ref in [l.split('"')[1] for l in (pasta / 'iniciar.jou').read_text().splitlines()
                        if l.startswith('/file/read-case "../../comum/')]:
                if not (pasta / ref).exists():
                    print('%s: journal aponta para %s, que não existe' % (pasta.name, ref))
                    falhas += 1
            exe = Path(d) / ('m_' + nome)
            r = subprocess.run(['gcc', '-std=c89', '-pedantic', '-O2', '-I', str(MOCK),
                                '-DAPB_SRC="%s"' % (pasta / (nome + '.c')).as_posix(),
                                str(MOCK / 'driver.c'), '-lm', '-o', str(exe)], capture_output=True, text=True)
            if r.returncode:
                print('%s: NÃO COMPILA\n%s' % (pasta.name, r.stderr[-800:]))
                falhas += 1
                continue
            r = subprocess.run([str(exe), '5', '4', '3', '3', '1.0', '0.2'], cwd=pasta, capture_output=True, text=True)
            if r.returncode:
                print('%s: execução falhou\n%s' % (pasta.name, (r.stdout + r.stderr)[-800:]))
                falhas += 1
                continue
            linhas = list(csv.DictReader(open(pasta / (nome + '_monitor.csv'))))
            st = [linhas[-1]['status_%s' % x] for x in 'ABC']
            ok = len(linhas) == 4 and all(s in ('0', '10') for s in st)
            print('%-45s %s (status final %s)' % (pasta.parent.name + '/' + pasta.name, 'OK' if ok else 'FALHA', st))
            falhas += not ok
    sys.exit(1 if falhas else 0)


if __name__ == '__main__':
    main()
