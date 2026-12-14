"""Conferência rápida de segurança, só com contas (sem ANSYS).

1) Força axial que as pressões fazem nos flanges: F = Σ A_fluido,i · p_i
   (áreas de fluido entre os tubos; o tubo central entra com a área do furo).
2) Tirantes: força por tirante = pré-carga + phi·F/n, e o maior entre isso e
   F/n (depois que a junta abre, o tirante leva toda a carga). phi = 1 é o lado
   conservador. Pré-carga = T/(K·d).
3) Tubos: Lamé com extremidades livres (tensão axial nula, porque os tubos
   deslizam nas gaxetas), von Mises na parede interna e externa.
4) Tubos: ruptura e colapso pela API 5C3 (ISO 10400), P110, com a pressão
   diferencial. Constantes da tabela API para P110: A = 3,181; B = 0,0819;
   C = 2852 psi; F = 2,066; G = 0,0532. Conferidas pela continuidade das
   fórmulas nas fronteiras D/t = 12,44 / 20,41 / 26,22. A API vale para tubo
   longo; tubo curto preso nas pontas resiste mais (então aqui é conservador).
   Com pressão dos dois lados, o colapso usa a pressão externa equivalente
   da API (Eq. 7.6 do Petroleum Engineering Handbook, vol. II, cap. 7):
   p_e = p_o - (1 - 2/(D/t)) p_i, ou seja, o Δp admissível cai 2 p_i/(D/t).
   Mesmas constantes e mesma Eq. 7.6 de mechanics.api_5ct_ratings e
   api_5ct_wall_utilization do ApbModel atual (conferido em 13/12/2026).

Não cobre: flexão dos flanges, chapas de retenção e parafusos M5, roscas NPT,
vedações. Esses precisam do desenho ou do seu modelo 3D (02_tensoes_3D).

Uso: python seguranca_rapida.py [entradas.json]
"""
from pathlib import Path
import json
import math
import sys

aqui = Path(__file__).resolve().parent
cfg = json.loads(Path(sys.argv[1] if len(sys.argv) > 1 else aqui / 'entradas.json').read_text(encoding='utf-8'))
tr, tb = cfg['tirantes'], cfg['tubos']
R = [(a / 1e3, b / 1e3) for a, b in tb['raios_mm']]
# áreas de fluido [m2]: furo do tubo central e anulares A, B, C
areas = {'tubo': math.pi * R[0][0] ** 2,
         'A': math.pi * (R[1][0] ** 2 - R[0][1] ** 2),
         'B': math.pi * (R[2][0] ** 2 - R[1][1] ** 2),
         'C': math.pi * (R[3][0] ** 2 - R[2][1] ** 2)}


PSI = 6894.757


def api_5c3(a, b, Y_MPa):
    """Ruptura e colapso API 5C3 [Pa] para raios a < b (P110), e D/t."""
    Y = Y_MPa * 1e6 / PSI
    D, t = 2 * b, b - a
    r = D / t
    burst = 0.875 * 2 * Y * t / D
    if r < 12.44:
        col = 2 * Y * (r - 1) / r ** 2
    elif r < 20.41:
        col = Y * (3.181 / r - 0.0819) - 2852
    elif r < 26.22:
        col = Y * (2.066 / r - 0.0532)
    else:
        col = 46.95e6 / (r * (r - 1) ** 2)
    return burst * PSI, col * PSI, r


def von_mises_lame(a, b, pi, pe):
    """Máximo de von Mises [Pa] num tubo de raios a < b, σz = 0."""
    A = (pi * a * a - pe * b * b) / (b * b - a * a)
    Bc = (pi - pe) * a * a * b * b / (b * b - a * a)
    vm = []
    for r in (a, b):
        sr, st = A - Bc / r ** 2, A + Bc / r ** 2
        vm.append(math.sqrt(sr * sr + st * st - sr * st))
    return max(vm)


pre = tr['torque_aperto_Nm'] / (tr['fator_aperto_K'] * tr['d_nominal_mm'] / 1e3)
As = tr['area_resistente_mm2'] * 1e-6
ns = [tr['n']] if tr['n'] else [8, 12, 16]
print('Pré-carga estimada por tirante: %.1f kN (T/(K d), K = %.2f)' % (pre / 1e3, tr['fator_aperto_K']))
if not tr['n']:
    print('ATENÇÃO: número de tirantes desconhecido; mostrando n = 8, 12 e 16 só como ilustração.')
if not tr['limite_escoamento_MPa']:
    print('ATENÇÃO: classe do tirante desconhecida; margem do tirante não calculada.')
for nome, p in cfg['casos_de_carga_bar_g'].items():
    pa = {k: v * 1e5 for k, v in p.items()}
    F = sum(areas[k] * pa[k] for k in areas)
    print('\n== %s ==  força axial nos flanges: %.0f kN' % (nome, F / 1e3))
    for n in ns:
        f_t = max(pre + tr['fracao_carga_no_tirante_phi'] * F / n, F / n)
        sig = f_t / As / 1e6
        abre = 'junta ABRE' if F > n * pre else 'junta fechada'
        margem = ('  FS = %.2f' % (tr['limite_escoamento_MPa'] / sig)) if tr['limite_escoamento_MPa'] else ''
        print('  n = %2d: %.0f kN por tirante, σ = %.0f MPa (%s)%s' % (n, f_t / 1e3, sig, abre, margem))
    pres = [pa['tubo'], pa['A'], pa['B'], pa['C'], 0.0]
    for k, (a, b) in enumerate(R):
        vm = von_mises_lame(a, b, pres[k], pres[k + 1])
        fs = tb['limite_escoamento_MPa'] * 1e6 / vm if vm > 0 else float('inf')
        burst, col, d_t = api_5c3(a, b, tb['limite_escoamento_MPa'])
        dp = pres[k] - pres[k + 1]
        col_eq = max(col - 2 * max(pres[k], 0.0) / d_t, 0.0)   # Eq. 7.6: p_i interna reduz o colapso
        lim, tipo = (burst, 'ruptura') if dp >= 0 else (col_eq, 'colapso')
        fs_api = lim / abs(dp) if dp != 0 else float('inf')
        alerta = '  <-- abaixo de 1,25' if fs_api < 1.25 else ''
        print('  %-15s von Mises máx = %6.1f MPa  FS = %5.1f | Δp = %6.0f bar, %s API %4.0f bar, FS = %5.2f%s' % (
            tb['nomes'][k], vm / 1e6, fs, dp / 1e5, tipo, lim / 1e5, fs_api, alerta))
