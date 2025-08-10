# frontend_dash.py (com dropdown funcional e autocomplete por busca)
import os
import pandas as pd
from datetime import datetime
import dash
from dash import dcc, html, dash_table
from dash.dependencies import Input, Output, State
import plotly.graph_objs as go
import requests

# === Carrega ativos disponíveis ===
try:
    arquivos = sorted(
        [f for f in os.listdir("../backend/datasets") if "ativos_unificados" in f],
        reverse=True
    )
    if not arquivos:
        raise FileNotFoundError("Nenhum arquivo ativos_unificados encontrado.")

    df_unificado = pd.read_csv(f"../backend/datasets/{arquivos[0]}")
    print("[DEBUG] Ativos carregados:", len(df_unificado))
    print(df_unificado.head())

    df_unificado.iloc[:, 0] = df_unificado.iloc[:, 0].astype(str).str.strip()
    codigos_unicos = sorted(df_unificado.iloc[:, 0].dropna().unique())
    opcoes_dropdown = [{"label": c, "value": c} for c in codigos_unicos]
except Exception as e:
    print("[ERRO] Falha ao carregar ativos:", e)
    codigos_unicos = []
    opcoes_dropdown = []

# === Inicializa o app Dash ===
app = dash.Dash(__name__)
app.title = "Comparador de Renda Fixa"

# === Layout Inicial ===
app.layout = html.Div([
    html.H1("Comparador de Renda Fixa", style={"textAlign": "center", "marginBottom": "30px"}),

    html.Div([
        html.Div("[ERRO] Nenhum ativo encontrado." if not opcoes_dropdown else "", style={"color": "red"}),

        html.Label("Código do Ativo Atual:"),
        dcc.Dropdown(
            id="ativo-atual",
            options=opcoes_dropdown,
            placeholder="Digite ou selecione o ativo atual",
            searchable=True,
            clearable=True,
            style={"width": "100%"}
        ),

        html.Label("PU de Venda:"),
        dcc.Input(id="pu-atual", type="number", step=0.01, placeholder="PU de Venda",
                  style={"padding": "8px", "width": "100%"}),

        html.Label("Código do Novo Ativo:"),
        dcc.Dropdown(
            id="novo-ativo",
            options=opcoes_dropdown,
            placeholder="Digite ou selecione o novo ativo",
            searchable=True,
            clearable=True,
            style={"width": "100%"}
        ),

        html.Label("PU de Compra:"),
        dcc.Input(id="pu-novo", type="number", step=0.01, placeholder="PU de Compra",
                  style={"padding": "8px", "width": "100%"}),

        html.Label("Taxa da Operação (%):"),
        dcc.Input(id="taxa-operacao", type="number", step=0.01, placeholder="Taxa %",
                  style={"padding": "8px", "width": "100%"}),

        html.Button("Comparar", id="btn-comparar", n_clicks=0,
                    style={"marginTop": "20px", "padding": "10px", "fontWeight": "bold", "fontSize": "16px", "backgroundColor": "#1E90FF", "color": "white", "border": "none", "borderRadius": "5px"})

    ], style={"width": "100%", "maxWidth": "500px", "margin": "auto", "display": "flex", "flexDirection": "column", "gap": "15px"}),

    html.Div(id="tabela-comparativa", style={"padding": "30px", "maxWidth": "90%", "margin": "auto"}),
    html.Div([
        dcc.Graph(id="grafico-evolucao"),
        dcc.Graph(id="grafico-diferenca")
    ], style={"padding": "30px", "maxWidth": "90%", "margin": "auto"})
])

# === Callback ===
@app.callback(
    [Output("tabela-comparativa", "children"),
     Output("grafico-evolucao", "figure"),
     Output("grafico-diferenca", "figure")],
    Input("btn-comparar", "n_clicks"),
    State("ativo-atual", "value"),
    State("novo-ativo", "value"),
    State("pu-atual", "value"),
    State("pu-novo", "value"),
    State("taxa-operacao", "value")
)
def comparar_ativos(n_clicks, ativo1, ativo2, pu_atual, pu_novo, taxa):
    if n_clicks == 0 or not ativo1 or not ativo2:
        return "", go.Figure(), go.Figure()

    try:
        response = requests.post("https://rftrade-backend.onrender.com/renderizar", json={
            "ativo_atual": ativo1,
            "ativo_novo": ativo2,
            "pu_atual": pu_atual,
            "pu_novo": pu_novo,
            "taxa_operacao": taxa
        })
        resultado = response.json()

        tabela = dash_table.DataTable(
            columns=[{"name": i, "id": i} for i in resultado["tabela"]["columns"]],
            data=resultado["tabela"]["data"],
            style_table={"overflowX": "auto"},
            style_cell={"textAlign": "left", "whiteSpace": "normal", "height": "auto"},
            style_header={"fontWeight": "bold"}
        )

        fig1 = go.Figure(resultado["grafico_evolucao"])
        fig2 = go.Figure(resultado["grafico_diferenca"])

        return tabela, fig1, fig2

    except Exception as e:
        return html.Div(f"Erro ao buscar dados: {e}"), go.Figure(), go.Figure()

if __name__ == '__main__':
    app.run(debug=True, host="0.0.0.0", port=int(os.environ.get("PORT", 8050)))
