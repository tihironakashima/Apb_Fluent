/* Caso 02 - verificacao do empuxo por fonte de momento (Fluent 15, 2D plano).
   Mesma ideia que PODE ser usada nos anulares (Parte B do TUTORIAL): densidade CONSTANTE na
   continuidade e o empuxo entra como fonte na equacao de momento vertical.
   Aqui rho(T) e linear, entao o resultado deve ser igual ao de Boussinesq.

   Configuracao no Fluent (ver TUTORIAL.md):
   - General: Gravity DESLIGADA (o empuxo vem todo desta fonte)
   - Material: densidade constante = RHO_REF
   - Cell Zone "ar": Source Terms -> Y Momentum -> empuxo_y::libudf
   Eixo y vertical para cima. Unidades SI. */
#include "udf.h"

#define RHO_REF 1.177       /* kg/m3 */
#define BETA 3.5407e-3      /* 1/K, escolhido para Ra = 1,0e6 */
#define T_REF 300.0         /* K, media entre parede quente e fria */
#define G 9.81              /* m/s2 */

DEFINE_SOURCE(empuxo_y, c, t, dS, eqn)
{
    /* (rho(T) - rho_ref) * g_y, com rho(T) = rho_ref*(1 - beta*(T - T_ref))
       e g_y = -G: resulta rho_ref*beta*(T - T_ref)*G, para cima se quente */
    real T = C_T(c, t);
    dS[eqn] = 0.0;
    return RHO_REF * BETA * (T - T_REF) * G;
}
