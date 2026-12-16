/* APB desacoplado: agua HEOS tabelada + ar ideal, composicao massica fixa.
   Apenas pos-processa T: NAO escreve C_P, C_R, C_H ou propriedades do solver.
   Volume rigido, pressao uniforme por anular, sem gelo/dissolucao/cavitacao.
   #define APB_T0 293.15
#define APB_TAMB 293.15
#define APB_P0 2101325.0
#define APB_ALPHA0 0.005
#define APB_FREEZING 1
#define APB_TABLE_PATH "../../comum/agua_TP.csv"
#define APB_CSV_PATH "P4_congel_monitor.csv" e substituido automaticamente pelo preparador. */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifndef APB_CORE_ONLY
#include "udf.h"
#if RP_HOST || RP_NODE
#error APB_desacoplado_esta_versao_requer_Fluent_SERIAL
#endif
#endif

#define APB_T0 293.15
#define APB_TAMB 293.15
#define APB_P0 2101325.0
#define APB_ALPHA0 0.005
#define APB_FREEZING 1
#define APB_TABLE_PATH "../../comum/agua_TP.csv"
#define APB_CSV_PATH "P4_congel_monitor.csv"

#define APB_R_AIR 287.05
#define APB_PI 3.14159265358979323846
#define APB_INVALID -1.0
typedef struct { double v,t,u; int it; } APBCell;
typedef struct { double p,alpha,err,tmean,tmin,tmax; int status; } APBResult;
static int apb_nt=0,apb_np=0;
static double *apb_ts=NULL,*apb_ps=NULL,*apb_rhos=NULL;
static const int apb_ids[3]={34,35,36};

static int apb_bracket(const double *x,int n,double value)
{
    int lo=0,hi=n-1,mid;
    while(hi-lo>1){mid=(hi+lo)/2;if(value<x[mid])hi=mid;else lo=mid;}
    return lo;
}

static int apb_load(void)
{
    FILE *f;char line[1024];int i,j,n,nt,np;double t,p,rho,cp,mu,k;
    double *ts,*ps,*rs;
    if(apb_nt)return 1;
    f=fopen(APB_TABLE_PATH,"r");
    if(!f)return 0;
    if(!fgets(line,sizeof(line),f) || sscanf(line,"#APB_WATER_V1,%d,%d",&nt,&np)!=2 ||
       nt<2 || nt>2048 || np<2 || np>2048){fclose(f);return 0;}
    ts=(double*)malloc(nt*sizeof(double));ps=(double*)malloc(np*sizeof(double));
    rs=(double*)malloc((size_t)nt*np*sizeof(double));
    if(!ts || !ps || !rs){free(ts);free(ps);free(rs);fclose(f);return 0;}
    if(!fgets(line,sizeof(line),f) || !fgets(line,sizeof(line),f))goto bad;
    for(i=0;i<nt;i++)for(j=0;j<np;j++){
        if(!fgets(line,sizeof(line),f))goto bad;
        n=sscanf(line,"%lf,%lf,%lf,%lf,%lf,%lf",&t,&p,&rho,&cp,&mu,&k);
        if(n!=6 || !(rho>0.) || !(t>0.) || !(p>0.))goto bad;
        if(j==0)ts[i]=t;else if(t!=ts[i])goto bad;
        if(i==0)ps[j]=p;else if(p!=ps[j])goto bad;
        rs[(size_t)i*np+j]=rho;
    }
    for(i=1;i<nt;i++)if(ts[i]<=ts[i-1])goto bad;
    for(j=1;j<np;j++)if(ps[j]<=ps[j-1])goto bad;
    for(i=0;i<nt;i++)for(j=1;j<np;j++)
        if(rs[(size_t)i*np+j]<=rs[(size_t)i*np+j-1])goto bad;
    fclose(f);apb_nt=nt;apb_np=np;apb_ts=ts;apb_ps=ps;apb_rhos=rs;
    return 1;
bad:
    free(ts);free(ps);free(rs);fclose(f);return 0;
}

static double apb_water_at(int it,double u,int j,double w)
{
    const double *a=&apb_rhos[(size_t)it*apb_np+j];
    const double *b=&apb_rhos[(size_t)(it+1)*apb_np+j];
    return (1.-u)*((1.-w)*a[0]+w*a[1])+u*((1.-w)*b[0]+w*b[1]);
}

static double apb_water(double t,double p)
{
    int i,j;double u,w;
    if(!(t>=apb_ts[0] && t<=apb_ts[apb_nt-1] &&
         p>=apb_ps[0] && p<=apb_ps[apb_np-1]))return APB_INVALID;
    i=apb_bracket(apb_ts,apb_nt,t);j=apb_bracket(apb_ps,apb_np,p);
    u=(t-apb_ts[i])/(apb_ts[i+1]-apb_ts[i]);
    w=(p-apb_ps[j])/(apb_ps[j+1]-apb_ps[j]);
    return apb_water_at(i,u,j,w);
}

static double apb_gas_mass(double rho_water)
{
    double ra=APB_P0/(APB_R_AIR*APB_T0);
    return APB_ALPHA0*ra/((1.-APB_ALPHA0)*rho_water+APB_ALPHA0*ra);
}

static double apb_mass(const APBCell *cells,int n,double p,double yg,double *alpha)
{
    int q,j;double w,m=0.,av=0.,rw,vmix,rho,ag;
    j=apb_bracket(apb_ps,apb_np,p);w=(p-apb_ps[j])/(apb_ps[j+1]-apb_ps[j]);
    for(q=0;q<n;q++){
        rw=apb_water_at(cells[q].it,cells[q].u,j,w);
        vmix=(1.-yg)/rw+yg*APB_R_AIR*cells[q].t/p;
        rho=1./vmix;ag=yg*APB_R_AIR*cells[q].t/p/vmix;
        m+=rho*cells[q].v;av+=ag*cells[q].v;
    }
    if(alpha)*alpha=av;
    return m;
}

/* Return codes: 0 valid, 1 T outside liquid table/NaN, 2 no pressure root
   in liquid table, 3 bad table/initial state, 4 empty/invalid cell volume.
   Invalid prediction NEVER replaces the solver pressure or stops energy. */
static APBResult apb_solve(APBCell *cells,int n)
{
    APBResult out;int q,it,step;double vol=0.,vt=0.,rw0,yg,rho0,m0;
    double lo,hi,p=0.,ml,mh,m=0.,a=0.;
    out.p=APB_INVALID;out.alpha=APB_INVALID;out.err=APB_INVALID;
    out.tmean=0.;out.tmin=1.e99;out.tmax=-1.e99;out.status=0;
    if(!apb_load()){out.status=3;return out;}
    for(q=0;q<n;q++){
        if(!(cells[q].v>0. && cells[q].v<1.e99)){out.status=4;return out;}
        vol+=cells[q].v;vt+=cells[q].v*cells[q].t;
        if(cells[q].t<out.tmin)out.tmin=cells[q].t;
        if(cells[q].t>out.tmax)out.tmax=cells[q].t;
        if(!(cells[q].t>=apb_ts[0] && cells[q].t<=apb_ts[apb_nt-1]))out.status=1;
    }
    if(!(vol>0.)){out.status=4;return out;}
    out.tmean=vt/vol;
    if(out.status)return out;
    rw0=apb_water(APB_T0,APB_P0);
    if(rw0<=0.){out.status=3;return out;}
    yg=apb_gas_mass(rw0);
    rho0=(1.-APB_ALPHA0)*rw0+APB_ALPHA0*APB_P0/(APB_R_AIR*APB_T0);
    m0=rho0*vol;
    for(q=0;q<n;q++){
        it=apb_bracket(apb_ts,apb_nt,cells[q].t);cells[q].it=it;
        cells[q].u=(cells[q].t-apb_ts[it])/(apb_ts[it+1]-apb_ts[it]);
    }
    lo=apb_ps[0];hi=apb_ps[apb_np-1];
    ml=apb_mass(cells,n,lo,yg,NULL);mh=apb_mass(cells,n,hi,yg,NULL);
    if(ml>m0*(1.+1.e-12) || mh<m0*(1.-1.e-12)){out.status=2;return out;}
    for(step=0;step<64;step++){
        p=.5*(lo+hi);m=apb_mass(cells,n,p,yg,&a);
        if(m>m0)hi=p;else lo=p;
        if(fabs(m/m0-1.)<1.e-12 || hi-lo<.001)break;
    }
    out.p=p;out.alpha=a/vol;out.err=m/m0-1.;
    return out;
}

#define TS 273.05
#define TL 273.25
#define EDGE 0.01
#define RHO_REF 998.206
#define GRAVITY_X 9.81
#define MUSHY 1.0e5
static int apb_ice_x_seen[3]={0,0,0},apb_ice_y_seen[3]={0,0,0};

static void apb_reset_ice_sources(void)
{
    int i;
    for(i=0;i<3;i++){apb_ice_x_seen[i]=0;apb_ice_y_seen[i]=0;}
}

static void apb_check_ice_sources(void)
{
    int i;
    for(i=0;i<3;i++)if(!apb_ice_x_seen[i] || !apb_ice_y_seen[i])
        Error("APB GELO: fontes gelo_x/gelo_y nao foram executadas na zona %d. "
              "Confira Source Terms nos tres anulares antes de continuar.\n",34+i);
}

/* Integral of the normalized trapezoidal latent-cp peak in the CAS.
   It is zero below TS and one above TL; consistent with the latent energy
   333550 J/kg integrated by the native piecewise-linear cp table. */
static real apb_liquid_fraction(real t)
{
    real x=t-TS, width=TL-TS;
    if(x<=0.0)return 0.0;
    if(x>=width)return 1.0;
    if(x<EDGE)return x*x/(2.0*EDGE*(width-EDGE));
    if(x>width-EDGE)return 1.0-(width-x)*(width-x)/(2.0*EDGE*(width-EDGE));
    return (x-EDGE/2.0)/(width-EDGE);
}

static real water_density(real t)
{
    real c=t-273.15;
    if(c<0.0)c=0.0;
    if(c>40.0)c=40.0;
    /* UNESCO freshwater polynomial, 0..40 C. Captures the 4 C maximum.
       Used for buoyancy only, not for mass/volume changes of freezing. */
    return 999.842594+c*(0.06793952+c*(-0.00909529+
           c*(0.0001001685+c*(-0.000001120083+c*0.000000006536332))));
}

static real drag_coefficient(real f)
{
    return MUSHY*(1.0-f)*(1.0-f)/(f*f*f+0.001);
}

DEFINE_SOURCE(gelo_x,c,thread,dS,eqn)
{
    real t=C_T(c,thread), f=apb_liquid_fraction(t);
    real drag=drag_coefficient(f);
    real buoyancy=f*(water_density(t)-RHO_REF)*GRAVITY_X;
    if(THREAD_ID(thread)<34 || THREAD_ID(thread)>36)
        Error("APB GELO: fonte associada fora dos anulares 34/35/36.\n");
    apb_ice_x_seen[THREAD_ID(thread)-34]=1;
    dS[eqn]=-drag;
    return -drag*C_U(c,thread)+buoyancy;
}

DEFINE_SOURCE(gelo_y,c,thread,dS,eqn)
{
    real f=apb_liquid_fraction(C_T(c,thread));
    real drag=drag_coefficient(f);
    if(THREAD_ID(thread)<34 || THREAD_ID(thread)>36)
        Error("APB GELO: fonte associada fora dos anulares 34/35/36.\n");
    apb_ice_y_seen[THREAD_ID(thread)-34]=1;
    dS[eqn]=-drag;
    return -drag*C_V(c,thread);
}


/* Fluent 15 SERIAL, 2ddp; macros DEFINE on their own lines for its scanner.
   UDM 0: Pabs postprocessed [Pa] (freezing: liquid fraction).
   UDM 1: air volume fraction (freezing: zero).
   UDM 2: prediction status, not a physical quantity.
   Invalid P is saved as nan in CSV and -1 Pa in UDM0. */
static int apb_ready=0;

static int apb_record(int reset)
{
    Domain *d=Get_Domain(1);Thread *t;cell_t c;
    APBCell *cells;APBResult r[3];FILE *f;
    int i,q,n;double v,now=CURRENT_TIME,vol[3],fl[3];
    /* reset=1 so vem do DEFINE_INIT. No Fluent 15, Data_Valid_P() ainda vale 0
       durante a inicializacao (visto no P0/01 em 14/12/2026: initialize-flow
       parava aqui), mas C_T e C_UDMI ja existem: apb_inicializar acabou de
       escreve-los. Nos passos (reset=0) a checagem continua. */
    if(!reset && !Data_Valid_P())return 0;
    for(i=0;i<3;i++){
        t=Lookup_Thread(d,apb_ids[i]);
        if(!t)Error("APB: zona anular %d ausente; use a malha fornecida.\n",apb_ids[i]);
        n=0;vol[i]=0.;fl[i]=0.;
        begin_c_loop_int(c,t){n++;}end_c_loop_int(c,t)
        cells=(APBCell*)malloc((n?n:1)*sizeof(APBCell));
        if(!cells)Error("APB: memoria insuficiente para monitor.\n");
        q=0;
        begin_c_loop_int(c,t){
            cells[q].t=C_T(c,t);cells[q].v=C_VOLUME(c,t);
            vol[i]+=cells[q].v;
            if(APB_FREEZING)fl[i]+=cells[q].v*apb_liquid_fraction(cells[q].t);
            q++;
        }end_c_loop_int(c,t)
        if(APB_FREEZING){
            r[i].p=APB_INVALID;r[i].alpha=APB_INVALID;r[i].err=APB_INVALID;
            r[i].status=10;r[i].tmean=0.;r[i].tmin=1.e99;r[i].tmax=-1.e99;
            for(q=0;q<n;q++){
                r[i].tmean+=cells[q].t*cells[q].v;
                if(cells[q].t<r[i].tmin)r[i].tmin=cells[q].t;
                if(cells[q].t>r[i].tmax)r[i].tmax=cells[q].t;
            }
            if(vol[i]>0.)r[i].tmean/=vol[i];else r[i].status=4;
        }else r[i]=apb_solve(cells,n);
        free(cells);
        if(r[i].status!=0 && r[i].status!=10)
            Message("APB: anular %c, t=%g s, status=%d, Tmin=%g C, Tmax=%g C. "
                    "Previsao de pressao indisponivel; solver termico continua.\n",
                    'A'+i,now,r[i].status,r[i].tmin-273.15,r[i].tmax-273.15);
        begin_c_loop_int(c,t){
            C_UDMI(c,t,0)=APB_FREEZING?apb_liquid_fraction(C_T(c,t)):r[i].p;
            C_UDMI(c,t,1)=APB_FREEZING?0.:r[i].alpha;
            C_UDMI(c,t,2)=(real)r[i].status;
        }end_c_loop_int(c,t)
    }
    f=fopen(APB_CSV_PATH,reset?"w":"a");
    if(!f)Error("APB: nao foi possivel abrir %s\n",APB_CSV_PATH);
    if(reset){
        fprintf(f,"t_s");
        for(i=0;i<3;i++)fprintf(f,",T_%c_C,T_%c_min_C,T_%c_max_C,P_%c_abs_bar,P_%c_g_bar,dP_%c_bar,alpha_%c,mass_residual_%c,status_%c,fliq_%c,V_%c_m3",
            'A'+i,'A'+i,'A'+i,'A'+i,'A'+i,'A'+i,'A'+i,'A'+i,'A'+i,'A'+i,'A'+i);
        fprintf(f,"\n");
    }
    fprintf(f,"%.17g",now);
    for(i=0;i<3;i++){
        fprintf(f,",%.12g,%.12g,%.12g",r[i].tmean-273.15,r[i].tmin-273.15,r[i].tmax-273.15);
        if(r[i].status==0)fprintf(f,",%.12g,%.12g,%.12g,%.12g,%.12g",
            r[i].p/1.e5,(r[i].p-101325.)/1.e5,(r[i].p-APB_P0)/1.e5,r[i].alpha,r[i].err);
        else fprintf(f,",nan,nan,nan,nan,nan");
        v=APB_FREEZING?(vol[i]>0.?fl[i]/vol[i]:0.):1.;
        fprintf(f,",%d,%.12g,%.12g",r[i].status,v,vol[i]*2.*APB_PI);
    }
    fprintf(f,"\n");fclose(f);return 1;
}

DEFINE_INIT(apb_inicializar,d)
{
    Thread *t;cell_t c;int id;
    if(RP_Get_Integer("udm/n-udm")<3)Error("APB: sao necessarias 3 UDM.\n");
    thread_loop_c(t,d){
        id=THREAD_ID(t);
        begin_c_loop_int(c,t){
            C_T(c,t)=id==66?APB_TAMB:APB_T0;
            C_UDMI(c,t,0)=0.;C_UDMI(c,t,1)=0.;C_UDMI(c,t,2)=0.;
        }end_c_loop_int(c,t)
    }
    if(!APB_FREEZING && !apb_load())
        Error("APB: tabela de agua ausente/invalida em %s. Confira Working Directory.\n",APB_TABLE_PATH);
    apb_reset_ice_sources();
    if(!apb_record(1))Error("APB: campo termico ainda indisponivel na inicializacao.\n");
    apb_ready=1;
    if(APB_FREEZING)Message("\nAPB: congelamento termico inicializado; sem previsao de pressao nesta versao.\n");
    else Message("\nAPB desacoplado inicializado. P0abs=%g Pa, alpha0=%g. "
                 "A pressao APB e calculada somente no monitor/UDM.\n",APB_P0,APB_ALPHA0);
}

DEFINE_EXECUTE_AT_END(apb_monitor)
{
    /* On DAT restart, CSV is appended and never reinitialized. */
    if(APB_FREEZING && CURRENT_TIME>0.)apb_check_ice_sources();
    if(!apb_ready){
        FILE *f=fopen(APB_CSV_PATH,"r");
        if(!f)Error("APB: CSV de referencia ausente ao retomar; restaure o CSV original.\n");
        fclose(f);apb_ready=1;
    }
    apb_record(0);
}

DEFINE_ON_DEMAND(apb_agora)
{
    apb_monitor();
}

DEFINE_ON_DEMAND(apb_verificar)
{
    if(!apb_ready)Error("APB: hook de inicializacao nao executado. Confira Function Hooks antes de calcular.\n");
    Message("APB: inicializacao e gravacao do monitor confirmadas.\n");
}
