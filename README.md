# 📈 RFTrade - Comparador de Títulos de Renda Fixa

Este projeto compara dois ativos de renda fixa brasileiros, calculando indicadores como TIR esperada, ágio/deságio, projeções e rentabilidades. Os dados são atualizados automaticamente e apresentados em um dashboard interativo.

## 📁 Estrutura de Pastas

```
rftrade/
├── backend/            # API Flask protegida com lógica de cálculo
│   ├── app.py
│   ├── logic/calculos.py
│   ├── datasets/       # Saída da coleta
│   ├── eventos/
│   └── requirements.txt
│
├── frontend/           # Interface Dash visível ao usuário
│   ├── frontend_dash.py
│   ├── requirements.txt
│
├── dow/                # Coleta de dados ANBIMA (via job diário Render)
│   ├── dow.py
│   ├── dow_funcoes.py
│   ├── dow_unificador.py
│   ├── requirements.txt
│
├── runtime.txt         # Versão Python usada em todas as pastas
├── .gitignore          # Ignora arquivos locais e sensíveis
└── README.md
```

---

## 🚀 Deploy no Render

### 🔹 1. Backend (Flask API)
- Tipo: Web Service
- Root directory: `backend`
- Build command: `pip install -r requirements.txt`
- Start command: `python app.py`

### 🔹 2. Frontend (Dash)
- Tipo: Web Service
- Root directory: `frontend`
- Build command: `pip install -r requirements.txt`
- Start command: `python frontend_dash.py`

### 🔹 3. Coletor (dow.py)
- Tipo: Background Worker
- Root directory: `dow`
- Build command: `pip install -r requirements.txt`
- Start command: `python dow.py`
- Agendamento CRON: `0 7 * * *` (todos os dias às 4h da manhã BRT)

---

## 🔐 Segurança e Proteção
- O código do cálculo está **todo isolado no backend** (não é exposto ao navegador).
- A interface Dash apenas envia inputs e recebe os resultados via API protegida.

---

## 📊 Futuras melhorias
- Adição de suporte a impostos regressivos (IR).
- Exportação em PDF dos relatórios.
- Área do usuário com histórico de simulações.

---

## 🙌 Créditos
- Dados públicos obtidos via [ANBIMA](https://www.anbima.com.br/)
- Projeto desenvolvido com Python, Dash, Flask, Selenium e Plotly.
# rftrade
# rftrade
