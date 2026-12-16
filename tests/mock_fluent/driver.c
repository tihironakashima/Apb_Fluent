/* Driver do Fluent SIMULADO. Inclui a UDF gerada e executa:
   inicializacao -> N passos com campo de temperatura prescrito -> monitor.

   Compilar (exemplo):
     gcc -std=c89 -pedantic -Wall -O2 -I tests/mock_fluent \
         -DAPB_SRC='"caminho/NOME.c"' tests/mock_fluent/driver.c -lm -o mock_apb
   Rodar NA PASTA DA SIMULACAO (a UDF le ../../comum/agua_TP.csv):
     mock_apb dTA dTB dTC passos dt gradiente
   O campo final (zona, volume 360 graus, T) vai para mock_campo_final.csv,
   para que um script independente recalcule a pressao. */
#include "udf.h"

#ifndef APB_SRC
#error defina -DAPB_SRC com o caminho da UDF gerada
#endif
#include APB_SRC

#define MOCK_PI 3.14159265358979323846

/* Valor de Data_Valid_P() durante o DEFINE_INIT. 0 = Fluent 15 real.
   1 so para o v1 congelado em legacy/ (R17 em docs/revisao_v1.md). */
#ifndef MOCK_DADOS_VALIDOS_NA_INIT
#define MOCK_DADOS_VALIDOS_NA_INIT 0
#endif

static void mock_zone(int id, double x0, double x1, double r0, double r1,
                      int nx, int nr)
{
    Thread *t = &mock_domain.threads[mock_domain.nthreads++];
    int i, j, k, n = nx * nr;
    double dx = (x1 - x0) / nx, dr = (r1 - r0) / nr, rc;
    t->id = id; t->n = n;
    t->T = (real *)calloc(n, sizeof(real)); t->V = (real *)calloc(n, sizeof(real));
    t->U = (real *)calloc(n, sizeof(real)); t->Vr = (real *)calloc(n, sizeof(real));
    t->x = (real *)calloc(n, sizeof(real)); t->y = (real *)calloc(n, sizeof(real));
    for (k = 0; k < 8; k++) t->udm[k] = (real *)calloc(n, sizeof(real));
    for (i = 0; i < nx; i++)
        for (j = 0; j < nr; j++) {
            k = i * nr + j;
            rc = r0 + (j + 0.5) * dr;
            t->x[k] = x0 + (i + 0.5) * dx;
            t->y[k] = rc;
            /* volume por radiano: area * raio do centroide */
            t->V[k] = dx * dr * rc;
        }
}

int main(int argc, char **argv)
{
    double dT[3], dt, grad, s, xi;
    int nsteps, step, z, c;
    static const int ann[3] = {34, 35, 36};
    static const double r0[3] = {0.02413, 0.05080, 0.08890};
    static const double r1[3] = {0.04506, 0.08199, 0.123955};
    Thread *t;
    FILE *f;
    if (argc < 7) {
        fprintf(stderr, "uso: mock_apb dTA dTB dTC passos dt gradiente\n");
        return 1;
    }
    dT[0] = atof(argv[1]); dT[1] = atof(argv[2]); dT[2] = atof(argv[3]);
    nsteps = atoi(argv[4]); dt = atof(argv[5]); grad = atof(argv[6]);

    /* zonas com os IDs da malha v1 */
    mock_zone(28, 0.363, 0.837, 0.003, 0.195, 4, 4);  /* flanges */
    mock_zone(29, 0.45, 0.75, 0.01651, 0.02413, 8, 2); /* csg1 */
    mock_zone(30, 0.45, 0.75, 0.04506, 0.05080, 8, 2);
    mock_zone(31, 0.45, 0.75, 0.08199, 0.08890, 8, 2);
    mock_zone(32, 0.45, 0.75, 0.123955, 0.13653, 8, 2);
    mock_zone(33, 0.45, 0.75, 0.0, 0.01651, 8, 4);     /* fluido interno */
    mock_zone(34, 0.45, 0.75, r0[0], r1[0], 80, 22);
    mock_zone(35, 0.45, 0.75, r0[1], r1[1], 80, 24);
    mock_zone(36, 0.45, 0.75, r0[2], r1[2], 80, 24);
    mock_zone(65, 0.45, 0.75, 0.13653, 0.13792, 8, 1); /* manta */
    mock_zone(66, 0.0, 1.4, 0.0, 0.6, 8, 8);           /* ar */

    mock_data_valid = MOCK_DADOS_VALIDOS_NA_INIT;
    apb_inicializar(&mock_domain);
    mock_data_valid = 1; /* o Fluent valida os dados ao fim da inicializacao */
    apb_verificar();

    for (step = 1; step <= nsteps; step++) {
        mock_time = step * dt;
        s = (double)step / nsteps;
        for (z = 0; z < 3; z++) {
            t = Lookup_Thread(&mock_domain, ann[z]);
            for (c = 0; c < t->n; c++) {
                xi = (t->y[c] - r0[z]) / (r1[z] - r0[z]);
                /* gradiente radial: parede interna mais quente se dT>0 */
                t->T[c] = APB_T0 + s * dT[z] * (1.0 + grad * (0.5 - xi));
#if APB_FREEZING
                { real dS[1]; gelo_x(c, t, dS, 0); gelo_y(c, t, dS, 0); }
#endif
            }
        }
        apb_monitor();
    }

    f = fopen("mock_campo_final.csv", "w");
    if (!f) { fprintf(stderr, "nao abriu mock_campo_final.csv\n"); return 1; }
    fprintf(f, "zona,V_m3,T_K\n");
    for (z = 0; z < 3; z++) {
        t = Lookup_Thread(&mock_domain, ann[z]);
        for (c = 0; c < t->n; c++)
            fprintf(f, "%d,%.17g,%.17g\n", ann[z], t->V[c] * 2.0 * MOCK_PI, t->T[c]);
    }
    fclose(f);
    printf("MOCK: %d passos concluidos, t=%g s\n", nsteps, mock_time);
    return 0;
}
