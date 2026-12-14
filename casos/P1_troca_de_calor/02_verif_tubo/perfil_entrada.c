/* Caso 03 - perfil de velocidade desenvolvido (Poiseuille) na entrada do tubo.
   Fluent 15, 2D axisimetrico: x axial, y radial (eixo em y = 0).
   u(r) = 2*U_MED*(1 - (r/R)^2). Re = rho*U_MED*D/mu = 100 com as
   propriedades do TUTORIAL.md (rho = 1000 kg/m3, mu = 1e-3 Pa s). */
#include "udf.h"

#define U_MED 3.02847e-3    /* m/s */
#define R_TUBO 0.01651      /* m (D = 33,02 mm, igual ao tubo da bancada) */

DEFINE_PROFILE(perfil_parabolico, t, i)
{
    real x[ND_ND];
    real r;
    face_t f;
    begin_f_loop(f, t)
    {
        F_CENTROID(x, f, t);
        r = x[1];
        F_PROFILE(f, t, i) = 2.0 * U_MED * (1.0 - (r / R_TUBO) * (r / R_TUBO));
    }
    end_f_loop(f, t)
}
