"""Leitor dos CSVs do LabVIEW da bancada APB (Test_XX_....csv).

Formato visto na campanha de jun–nov/2026 (pasta Testes_agua):
- algumas linhas de metadados separadas por CR (\\r): arquivo, taxa, data;
- depois, uma linha de nomes e os dados, separados por ';', decimal '.', fim de linha CRLF;
- primeiro as leituras brutas (mA, "Read ..."), depois as convertidas
  ("Pressao Sup A (bar)", "Temp In (C)", "Flow Meter IN (LPM)", ...);
- "Set Point Banho (C)" e "Temp Banho (C)" vêm como texto com "C" no fim ("20.19C").
- Tempo pelas colunas Date (dd/mm/aaaa) e Time (hh:mm:ss); a taxa é ~1 s, com repetições.

Pressões em bar manométrico (transdutores BD Sensors DMP 334; ver dados/README.md).
"""
import io

import pandas as pd


def ler(caminho):
    """Devolve (metadados, DataFrame). A coluna t_s é o tempo desde a primeira linha [s]."""
    raw = open(caminho, 'rb').read().decode('latin-1')
    i = raw.index('Read Sensor Press Sup A')
    meta = [s for s in raw[:i].replace('\r\n', '\r').split('\r') if s.strip()]
    corpo = raw[i:].replace('\r\n', '\n').replace('\r', '\n')
    df = pd.read_csv(io.StringIO(corpo), sep=';', low_memory=False)
    df.columns = [c.strip() for c in df.columns]
    for c in df.columns:
        if c not in ('Date', 'Time') and not pd.api.types.is_numeric_dtype(df[c]):
            df[c] = pd.to_numeric(df[c].astype(str).str.strip().str.rstrip('C').str.replace(',', '.'),
                                  errors='coerce')
    t = pd.to_datetime(df['Date'].astype(str).str.strip() + ' ' + df['Time'].astype(str).str.strip(),
                       format='%d/%m/%Y %H:%M:%S', errors='coerce')
    df['t_s'] = (t - t.dropna().iloc[0]).dt.total_seconds()
    return meta, df.dropna(subset=['t_s'])


def medias(df):
    """Colunas úteis com nomes curtos: médias sup/inf de T e P por anular e condições de contorno."""
    out = pd.DataFrame({'t_s': df['t_s'], 'Q_Lmin': df['Flow Meter IN (LPM)'],
                        'Tin_C': df['Temp In (C)'], 'Tout_C': df['Temp Out (C)']})
    for a in 'ABC':
        out['T_%s_sup_C' % a] = df['Temp Sup %s (C)' % a]
        out['T_%s_inf_C' % a] = df['Temp Inf %s (C)' % a]
        out['T_%s_C' % a] = (df['Temp Sup %s (C)' % a] + df['Temp Inf %s (C)' % a]) / 2
        out['P_%s_sup_bar_g' % a] = df['Pressao Sup %s (bar)' % a]
        out['P_%s_inf_bar_g' % a] = df['Pressao Inf %s (bar)' % a]
        out['P_%s_bar_g' % a] = (df['Pressao Sup %s (bar)' % a] + df['Pressao Inf %s (bar)' % a]) / 2
    for nome, col in (('Tamb_sup_C', 'Temp Amb (C)'), ('Tamb_inf_C', 'Temp Inf Amb (C)'),
                      ('Tflange_sup_C', 'Temp Sup Flange (C)'), ('Tflange_inf_C', 'Temp Inf Flange (C)'),
                      ('Tmanta_C', 'Temp Manta (C)'), ('Text_C_sup_C', 'Temp Sup Ext_C (C)'),
                      ('Text_C_inf_C', 'Temp Inf Ext_C (C)'), ('Tbanho_C', 'Temp Banho (C)'),
                      ('SP_banho_C', 'Set Point Banho (C)')):
        if col in df:
            out[nome] = df[col]
    # registros com o mesmo segundo: média
    return out.groupby('t_s', as_index=False).mean(numeric_only=True)
