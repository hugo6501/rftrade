# backend/logic/calculos.py
import pandas as pd
import os
from datetime import datetime
import plotly.graph_objs as go
import numpy as np
import plotly.utils
import json

DOWNLOAD_DIR = os.path.abspath("datasets")
EVENTOS_DIR = os.path.abspath("eventos")

# === Carrega os dados ===
def carregar_dados():
    data_unificado = sorted([f for f in os.listdir(DOWNLOAD_DIR) if "ativos_unificados" in f], reverse=True)[0]
    df_unificado = pd.read_csv(os.path.join(DOWNLOAD_DIR, data_unificado), encoding="utf-8")

    curva_path = sorted([f for f in os.listdir(DOWNLOAD_DIR) if "curva_zero" in f], reverse=True)[0]
    df_curva = pd.read_csv(os.path.join(DOWNLOAD_DIR, curva_path), encoding="utf-8")

    return df_unificado, df_curva

# === Função principal de comparação ===
def calcular_comparativo(ativo1, ativo2, pu_atual, pu_novo, taxa):
    print(f"[DEBUG] Chamando calcular_comparativo para {ativo1} vs {ativo2}")
    df_unificado, df_curva = carregar_dados()
    hoje = datetime.today()

    dados = df_unificado[df_unificado['Código'].isin([ativo1, ativo2])]
    print(f"[DEBUG] Encontrados {len(dados)} registros para os ativos")

    if dados.empty or len(dados['Código'].unique()) < 2:
        print("[ERRO] Um ou ambos os ativos não foram encontrados na base.")
        return {"erro": "Ativo(s) não encontrado(s) na base de dados."}

    dados_transposto = dados.set_index('Código').T.reset_index()
    dados_transposto.columns.name = None
    dados_transposto = dados_transposto.rename(columns={"index": "Campo"})

    colunas_ativas = dados_transposto.columns.tolist()

    if pu_atual is not None or pu_novo is not None:
        nova_linha = pd.DataFrame([{col: '' for col in colunas_ativas}])
        nova_linha.at[0, 'Campo'] = 'PU de Venda / Compra'
        if pu_atual is not None:
            nova_linha.at[0, ativo1] = f'{pu_atual:,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.')
        if pu_novo is not None:
            nova_linha.at[0, ativo2] = f'{pu_novo:,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.')
        dados_transposto = pd.concat([dados_transposto, nova_linha], ignore_index=True)

    # === Simples simulação de TIR ===
    tir_linha = pd.DataFrame([{col: '' for col in colunas_ativas}])
    tir_linha.at[0, 'Campo'] = 'TIR Esperada'
    tir1 = 0.12  # 12% a.a.
    tir2 = 0.135 if taxa is None else float(taxa) / 100
    tir_linha.at[0, ativo1] = f"{tir1*100:.2f}%".replace('.', ',')
    tir_linha.at[0, ativo2] = f"{tir2*100:.2f}%".replace('.', ',')
    dados_transposto = pd.concat([dados_transposto, tir_linha], ignore_index=True)

    cols = ['Campo', ativo1, ativo2]
    tabela = dados_transposto[cols].to_dict("records")

    # === Simulação dos gráficos ===
    dias = pd.date_range(hoje, periods=252)
    rent1 = [(1 + tir1)**(i/252) - 1 for i in range(len(dias))]
    rent2 = [(1 + tir2)**(i/252) - 1 for i in range(len(dias))]

    fig1 = go.Figure()
    fig1.add_trace(go.Scatter(x=dias, y=[r*100 for r in rent1], name=ativo1))
    fig1.add_trace(go.Scatter(x=dias, y=[r*100 for r in rent2], name=ativo2))
    fig1.update_layout(title="Evolução da Rentabilidade", yaxis_title="Rentabilidade (%)")

    fig2 = go.Figure()
    dif = [(b - a)*100 for a, b in zip(rent1, rent2)]
    fig2.add_trace(go.Bar(x=dias, y=dif, name="Diferença"))
    fig2.update_layout(title="Diferença de Rentabilidade", yaxis_title="Diferença (%)")

    def safe_convert(obj):
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        elif isinstance(obj, (np.float32, np.float64)):
            return float(obj)
        elif isinstance(obj, (np.int32, np.int64)):
            return int(obj)
        return obj

    for linha in tabela:
        for k, v in linha.items():
            linha[k] = safe_convert(v)

    return {
        "tabela": {
            "columns": cols,
            "data": tabela
        },
        "grafico_evolucao": json.loads(json.dumps(fig1, cls=plotly.utils.PlotlyJSONEncoder)),
        "grafico_diferenca": json.loads(json.dumps(fig2, cls=plotly.utils.PlotlyJSONEncoder))
    }
