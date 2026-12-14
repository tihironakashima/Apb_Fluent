"""Le CSV do CFD-Post/UDF, calcula h/Nu aparentes e compara com LabVIEW.

Uso:
 python analisar.py resumo_cfd.csv
 python analisar.py resumo_cfd.csv --experimental ensaio.csv --inicio 4321
 python analisar.py TP_pressao.csv --experimental ensaio.csv --inicio 4321

--inicio e o instante do transiente em segundos desde o primeiro registro REAL
do arquivo experimental. Informe apos inspecionar Tin/vazao; nao e inferido.
Requer: python -m pip install numpy pandas matplotlib
CoolProp nao e necessario: usa o CSV de propriedades gerado para a simulacao.
A condutividade usada no Nu e a do modelo termico a P0 (pressao nao realimentada).
"""
from pathlib import Path
import argparse
import io
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parent
TOL_DT=0.2  # K: abaixo disso h/Nu ficam indefinidos, em vez de divergir

def experiment(path):
    text=path.read_text(encoding='latin1').splitlines()
    i=next(i for i,s in enumerate(text) if 'Pressao Sup A (bar)' in s)
    df=pd.read_csv(io.StringIO('\n'.join(text[i:])),sep=';',dtype=str)
    df.columns=df.columns.str.strip()
    for c in df:
        if c not in ['Date','Time']:
            df[c]=pd.to_numeric(df[c].str.strip().str.replace(',','.',regex=False),errors='coerce')
    dates=pd.to_datetime(df['Date'].str.strip()+' '+df['Time'].str.strip(),format='%d/%m/%Y %H:%M:%S',errors='coerce')
    if dates.notna().sum()<2:raise ValueError('Datas/horas insuficientes: nao usar linspace para inventar tempos.')
    out=pd.DataFrame({'t_s':(dates-dates.dropna().iloc[0]).dt.total_seconds(),
                      'Tin_C':df['Temp In (C)'],'Tout_C':df['Temp Out (C)']})
    for a in 'ABC':
        for side in ['Sup','Inf']:
            out[f'T_{a}_{side.lower()}_C']=df[f'Temp {side} {a} (C)']
        out[f'T_{a}_sensor_C']=(out[f'T_{a}_sup_C']+out[f'T_{a}_inf_C'])/2
        out[f'P_{a}_g_bar']=(df[f'Pressao Sup {a} (bar)']+df[f'Pressao Inf {a} (bar)'])/2
    if 'Flow Meter IN (LPM)' in df:out['flow_Lmin']=df['Flow Meter IN (LPM)']
    # Repeated timestamps occur in files supplied: average simultaneous records.
    return out.dropna(subset=['t_s']).groupby('t_s',as_index=False).mean(numeric_only=True)

def coefficient(Q,A,Tw,Tf,L,k):
    dt=Tw-Tf
    h=(Q/A/dt).where((abs(dt)>=TOL_DT)&(A>0))
    # Preserve flux sign in a separate column; magnitude defines apparent h.
    return abs(h),abs(h)*L/k

def nusselt(df,table):
    materials=set(table.material)
    internal='meg50' if 'meg50' in materials else 'meg10'
    annular='agua_fase' if 'agua_fase' in materials else 'agua_ar_ref'
    def k(material,T):
        p=table[table.material==material]
        ans=np.interp(T+273.15,p.T_K,p.k_W_mK)
        return np.where((T+273.15<p.T_K.min())|(T+273.15>p.T_K.max()),np.nan,ans)
    if 'Q_i_W' in df:
        tf=df['Tbulk_C']
        film=(df.Tw_i_C+tf)/2
        df['h_i_W_m2K'],df['Nu_i_D']=coefficient(df.Q_i_W,df.A_i_m2,df.Tw_i_C,tf,.03302,k(internal,film))
    if 'Q_ext_W' in df:
        tf=df.Tair_C  # mean cavity air; not room temperature
        film=(df.Tw_ext_C+tf)/2
        df['h_ext_W_m2K'],df['Nu_ext_H']=coefficient(df.Q_ext_W,df.A_ext_m2,df.Tw_ext_C,tf,.300,k('air',film))
    gaps={'a':.04506-.02413,'b':.08199-.0508,'c':.123955-.0889}
    for a,gap in gaps.items():
        for side in ['in','out']:
            q=f'Q_{a}_{side}_W';tw=f'Tw_{a}_{side}_C';area=f'A_{a}_{side}_m2'
            if q not in df:continue
            tf=df[f'T_{a.upper()}_C'];film=(df[tw]+tf)/2
            hc,nuc=coefficient(df[q],df[area],df[tw],tf,gap,k(annular,film))
            if annular=='agua_fase':
                # A convective coefficient against the annulus bulk ceases to
                # describe the phase-change resistance once ice is present.
                fc=f'fliq_{a.upper()}'
                liquid=(df[fc]>=0.999999) if fc in df else np.zeros(len(df),dtype=bool)
                hc=hc.where(liquid);nuc=nuc.where(liquid)
            df[f'h_{a}_{side}_W_m2K'],df[f'Nu_{a}_{side}_gap']=hc,nuc
    return df

def compare(sim,exp,outdir):
    metrics=[];pairs=[]
    for c in ['Tin_C','Tout_C']+[f'T_{a}_sensor_C' for a in 'ABC']:
        if c in sim and c in exp:pairs.append((c,c))
    for a in 'ABC':
        if f'dP_{a}_bar' in sim:
            # Reference to t=0 only if covered, no extrapolation.
            if exp.t_s.min()<=0<=exp.t_s.max():
                p=exp[f'P_{a}_g_bar']; exp[f'dP_{a}_bar']=p-np.interp(0,exp.t_s,p)
                pairs.append((f'dP_{a}_bar',f'dP_{a}_bar'))
    for sc,ec in pairs:
        sx=sim[['t_s',sc]].dropna().sort_values('t_s')
        ex=exp[['t_s',ec]].dropna().sort_values('t_s')
        if len(sx)<2 or len(ex)<2:continue
        ok=(sx.t_s>=ex.t_s.min())&(sx.t_s<=ex.t_s.max());sx=sx.loc[ok]
        if sx.empty:continue
        yy=np.interp(sx.t_s,ex.t_s,ex[ec]);err=sx[sc].to_numpy()-yy
        metrics.append({'variable':sc,'N':len(err),'RMSE':np.sqrt(np.mean(err**2)),'MAE':np.mean(abs(err)),'bias':np.mean(err)})
        fig,ax=plt.subplots(figsize=(7,4));ax.plot(ex.t_s,ex[ec],label='Experimento');ax.plot(sx.t_s,sx[sc],label='CFD/TP')
        ax.set(xlabel='Tempo desde o inicio do transiente [s]',ylabel=sc);ax.grid(alpha=.3);ax.legend();fig.tight_layout()
        fig.savefig(outdir/f'{sc}.png',dpi=160);plt.close(fig)
    return pd.DataFrame(metrics)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('csv',type=Path,help='CSV termico do CFD-Post ou monitor da UDF')
    p.add_argument('--pressao',type=Path,help='CSV monitor da mesma simulacao')
    p.add_argument('--experimental',type=Path)
    p.add_argument('--inicio',type=float)
    p.add_argument('--saida',type=Path)
    args=p.parse_args()
    if args.experimental and args.inicio is None:p.error('--inicio e obrigatorio para alinhar o experimento')
    folder=args.csv.resolve().parent
    options=folder/'opcoes.json'
    if not options.exists():p.error('Mantenha o CSV na pasta da simulacao, junto de opcoes.json')
    import json
    o=json.loads(options.read_text(encoding='utf-8'))
    name=o['nome']
    out=args.saida or folder
    out.mkdir(parents=True,exist_ok=True)
    df=pd.read_csv(args.csv).sort_values('t_s').drop_duplicates('t_s',keep='last')
    if args.pressao:
        monitor=pd.read_csv(args.pressao).sort_values('t_s').drop_duplicates('t_s',keep='last')
        if monitor.empty:p.error('Monitor vazio')
        for c in monitor:
            if c=='t_s' or c in df:continue
            # Invalid values must stay invalid; never interpolate across a gap.
            numeric=pd.to_numeric(monitor[c],errors='coerce')
            x=monitor.t_s.to_numpy();y=numeric.to_numpy();t=df.t_s.to_numpy()
            if c.startswith('status_'):
                j=np.clip(np.searchsorted(x,t,side='right')-1,0,len(x)-1)
                values=y[j]
            else:
                values=np.interp(t,x,y)
            df[c]=np.where((t>=x.min())&(t<=x.max()),values,np.nan)
    props=pd.read_csv(folder/(name+'_propriedades.csv'))
    df=nusselt(df,props)
    df.to_csv(out/(name+'_analise.csv'),index=False)
    if args.experimental:
        ex=experiment(args.experimental);ex.t_s-=args.inicio
        ex.to_csv(out/(name+'_experimental.csv'),index=False)
        met=compare(df,ex,out)
        met.to_csv(out/(name+'_metricas.csv'),index=False)
        print(met.to_string(index=False))
        if 'T_A_sensor_C' not in df:
            print('Medias volumetricas nao foram comparadas com termopares pontuais.')
    print('Salvo em',out)

if __name__=='__main__':main()
