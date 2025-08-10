# backend/logic/calculos.py
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import plotly.graph_objs as go
import os
import json
import plotly.utils

BASE_DIR = os.path.abspath("datasets")
EVENTOS_DIR = os.path.abspath("eventos")


def carregar_dados():
    ativos_file = sorted([f for f in os.listdir(BASE_DIR) if "ativos_unificados" in f], reverse=True)[0]
    curva_file = sorted([f for f in os.listdir(BASE_DIR) if "curva_zero" in f], reverse=True)[0]
    df = pd.read_csv(os.path.join(BASE_DIR, ativos_file), encoding="utf-8")
    curva = pd.read_csv(os.path.join(BASE_DIR, curva_file), encoding="utf-8")
    return df, curva


def listar_codigos_ativos():
    try:
        df, _ = carregar_dados()
        return sorted(df['Código'].unique().tolist())
    except Exception as e:
        print(f"[ERRO] Não foi possível listar os códigos dos ativos: {e}")
        return []


# Resto do código segue abaixo...

def carregar_eventos_csv(codigo_ativo):
    caminho_arquivo = os.path.join(EVENTOS_DIR, f"{codigo_ativo}.csv")
    if not os.path.exists(caminho_arquivo):
        print(f"[!] Arquivo de eventos não encontrado: {caminho_arquivo}")
        return pd.DataFrame()

    try:
        df = pd.read_csv(caminho_arquivo, encoding="latin1", sep=None, engine='python')
        if df.shape[1] < 6:
            print(f"[!] Arquivo de eventos com colunas insuficientes: {df.shape[1]} colunas")
            return pd.DataFrame()

        df.columns = [
            "Data de Evento",
            "Data de Liquidação",
            "Tipo de Evento",
            "Percentual",
            "Valor Monetário",
            "Status"
        ]

        df['Data de Evento'] = pd.to_datetime(df['Data de Evento'], dayfirst=True, errors='coerce')
        df['Data de Liquidação'] = pd.to_datetime(df['Data de Liquidação'], dayfirst=True, errors='coerce')

        return df
    except Exception as e:
        print(f"[!] Erro ao carregar eventos para {codigo_ativo}: {e}")
        return pd.DataFrame()


def calcular_tir_taxa_juros(pu, fluxo, datas):
    def f(taxa):
        return sum([cf / (1 + taxa) ** ((d - datas[0]).days / 252) for cf, d in zip(fluxo, datas)]) - pu

    try:
        from scipy.optimize import brentq
        return brentq(f, -0.5, 1.0)
    except:
        return np.nan


def calcular_comparativo(ativo1, ativo2, pu_atual, pu_novo, taxa_manual):
    print(f"[DEBUG] Chamando calcular_comparativo para {ativo1} vs {ativo2}")
    df, curva = carregar_dados()
    hoje = datetime.today().date()

    dados = df[df['Código'].isin([ativo1, ativo2])].copy()
    print(f"[DEBUG] Encontrados {len(dados)} registros para os ativos")
    if dados.empty or len(dados['Código'].unique()) < 2:
        return {"erro": "Ativo(s) não encontrado(s) na base de dados."}

    transposto = dados.set_index("Código").T.reset_index().rename(columns={"index": "Campo"})

    if pu_atual or pu_novo:
        nova = {"Campo": "PU de Venda / Compra", ativo1: pu_atual or "", ativo2: pu_novo or ""}
        transposto = pd.concat([transposto, pd.DataFrame([nova])], ignore_index=True)

    resultado = {}
    for ativo, pu in zip([ativo1, ativo2], [pu_atual, pu_novo]):
        eventos = carregar_eventos_csv(ativo)
        if eventos.empty:
            resultado[ativo] = {"tir": np.nan, "datas": [], "fluxos": []}
            continue

        eventos = eventos[eventos["Data de Evento"] >= pd.Timestamp(hoje)]
        fluxos = eventos["Valor Monetário"].values
        datas = eventos["Data de Evento"].dt.date.values

        if len(fluxos) == 0:
            resultado[ativo] = {"tir": np.nan, "datas": [], "fluxos": []}
            continue

        tir = calcular_tir_taxa_juros(pu, fluxos, datas) if pu else np.nan
        resultado[ativo] = {"tir": tir, "datas": datas, "fluxos": fluxos}

    linha_tir = {
        "Campo": "TIRM com eventos",
        ativo1: f"{resultado[ativo1]['tir']*100:.2f}%" if not np.isnan(resultado[ativo1]['tir']) else "-",
        ativo2: f"{resultado[ativo2]['tir']*100:.2f}%" if not np.isnan(resultado[ativo2]['tir']) else "-",
    }
    transposto = pd.concat([transposto, pd.DataFrame([linha_tir])], ignore_index=True)

    dias = pd.date_range(hoje, hoje + timedelta(days=252))
    evolucao = pd.DataFrame({"Data": dias})
    menor_vencimento = min(
        [max(resultado[a]["datas"]) for a in resultado if resultado[a]["datas"]],
        default=dias[-1]
    )

    for ativo in [ativo1, ativo2]:
        tir = resultado[ativo]["tir"] if not np.isnan(resultado[ativo]["tir"]) else 0.12
        rent = [(1 + tir) ** ((d - hoje).days / 252) - 1 for d in dias]
        evolucao[ativo] = [r*100 for r in rent]

    fig1 = go.Figure()
    for ativo in [ativo1, ativo2]:
        fig1.add_trace(go.Scatter(
            x=evolucao["Data"],
            y=evolucao[ativo],
            name=ativo,
            mode="lines",
            line={"dash": "dot" if menor_vencimento == max(resultado[ativo]["datas"]) else "solid"}
        ))
        for d, v in zip(resultado[ativo]["datas"], resultado[ativo]["fluxos"]):
            fig1.add_trace(go.Scatter(
                x=[d],
                y=[0],
                mode="markers",
                marker=dict(symbol="diamond" if v > 0 else "x", size=8),
                name=f"Cupom {ativo}" if v > 0 else f"Amort. {ativo}"
            ))
    fig1.update_layout(title="Evolução da Rentabilidade", yaxis_title="Rentabilidade (%)")

    fig2 = go.Figure()
    fig2.add_trace(go.Scatter(
        x=evolucao["Data"],
        y=evolucao[ativo2] - evolucao[ativo1],
        mode="lines",
        name=f"Diferença {ativo2} - {ativo1}"
    ))
    fig2.update_layout(title="Diferença de Rentabilidade", yaxis_title="Diferença (%)")

    return {
        "tabela": {
            "columns": transposto.columns.tolist(),
            "data": transposto.to_dict("records")
        },
        "grafico_evolucao": json.loads(json.dumps(fig1, cls=plotly.utils.PlotlyJSONEncoder)),
        "grafico_diferenca": json.loads(json.dumps(fig2, cls=plotly.utils.PlotlyJSONEncoder))
    }