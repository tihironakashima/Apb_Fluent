/* Fluent SIMULADO para testar UDFs fora do ANSYS (serial, 2D axisimetrico).
   NAO e o udf.h da ANSYS. Cobre apenas as macros usadas pelas UDFs deste
   repositorio. Ao usar uma macro nova numa UDF, acrescente-a aqui com o
   mesmo significado do manual do Fluent 15 e documente a fonte.

   Convencoes reproduzidas:
   - C_VOLUME em 2D axisimetrico = volume da celula / (2 pi)  (base de 1 rad)
   - x axial (gravidade +x nesta malha), y radial
   - DEFINE_* geram funcoes com a mesma assinatura do Fluent 15
   Compile com C89 estrito: gcc -std=c89 -pedantic -Wall */
#ifndef APB_MOCK_UDF_H
#define APB_MOCK_UDF_H

#include <stdio.h>
#include <stdlib.h>
#include <stdarg.h>
#include <string.h>
#include <math.h>

#define RP_HOST 0
#define RP_NODE 0
#define PARALLEL 0
#define ND_ND 2

typedef double real;
typedef int cell_t;
typedef int face_t;

typedef struct {
    int id;          /* THREAD_ID */
    int n;           /* numero de celulas internas */
    real *T;         /* temperatura [K] */
    real *V;         /* volume por radiano [m3/rad] */
    real *U;         /* velocidade axial [m/s] */
    real *Vr;        /* velocidade radial [m/s] */
    real *x;         /* centroide axial [m] */
    real *y;         /* centroide radial [m] */
    real *udm[8];    /* memorias do usuario */
} Thread;

typedef struct {
    int nthreads;
    Thread threads[32];
} Domain;

static Domain mock_domain;
static real mock_time = 0.0;
static int mock_n_udm = 3;

#define Get_Domain(i) (&mock_domain)
#define THREAD_ID(t) ((t)->id)
#define CURRENT_TIME mock_time
/* Data_Valid_P(): 1 quando ha dados de solucao validos (manual de UDF do
   Fluent 15, macros diversas). O manual nao diz o valor dentro do DEFINE_INIT;
   no Fluent 15.0.0 real ele ainda e 0 ali (P0/01, 14/12/2026). O driver liga
   mock_data_valid so depois de chamar o DEFINE_INIT. */
static int mock_data_valid = 1;
#define Data_Valid_P() mock_data_valid
#define RP_Get_Integer(name) (strcmp((name), "udm/n-udm") == 0 ? mock_n_udm : 0)

#define begin_c_loop_int(c, t) for ((c) = 0; (c) < (t)->n; (c)++) {
#define end_c_loop_int(c, t) }
#define begin_c_loop(c, t) begin_c_loop_int(c, t)
#define end_c_loop(c, t) end_c_loop_int(c, t)
#define thread_loop_c(t, d) for ((t) = (d)->threads; (t) < (d)->threads + (d)->nthreads; (t)++)

#define C_T(c, t) ((t)->T[c])
#define C_VOLUME(c, t) ((t)->V[c])
#define C_U(c, t) ((t)->U[c])
#define C_V(c, t) ((t)->Vr[c])
#define C_UDMI(c, t, i) ((t)->udm[i][c])
#define C_CENTROID(xc, c, t) ((xc)[0] = (t)->x[c], (xc)[1] = (t)->y[c])

/* Faces: no simulado, uma zona de faces usa o mesmo Thread; x/y guardam os
   centroides das faces e udm[0] recebe o perfil (F_PROFILE). */
#define begin_f_loop(f, t) for ((f) = 0; (f) < (t)->n; (f)++)
#define end_f_loop(f, t)
#define F_CENTROID(xf, f, t) ((xf)[0] = (t)->x[f], (xf)[1] = (t)->y[f])
#define F_PROFILE(f, t, i) ((t)->udm[(i)][f])

static Thread *Lookup_Thread(Domain *d, int id)
{
    int i;
    for (i = 0; i < d->nthreads; i++)
        if (d->threads[i].id == id) return &d->threads[i];
    return NULL;
}

static void Error(const char *fmt, ...)
{
    va_list ap;
    va_start(ap, fmt);
    fprintf(stderr, "[MOCK Error] ");
    vfprintf(stderr, fmt, ap);
    va_end(ap);
    exit(2);
}

static void Message(const char *fmt, ...)
{
    va_list ap;
    va_start(ap, fmt);
    vprintf(fmt, ap);
    va_end(ap);
}

#define DEFINE_INIT(name, d) void name(Domain *d)
#define DEFINE_EXECUTE_AT_END(name) void name(void)
#define DEFINE_ON_DEMAND(name) void name(void)
#define DEFINE_ADJUST(name, d) void name(Domain *d)
#define DEFINE_SOURCE(name, c, t, dS, eqn) real name(cell_t c, Thread *t, real dS[], int eqn)
#define DEFINE_PROFILE(name, t, i) void name(Thread *t, int i)

#endif
