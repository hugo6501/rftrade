import requests

res = requests.post("http://127.0.0.1:5000/renderizar", json={
    "ativo_atual": "VALEC0",
    "ativo_novo": "PETR27",
    "pu_atual": 980.55,
    "pu_novo": 1023.10,
    "taxa_operacao": 13.5
})

print("[STATUS]", res.status_code)
print("[RESPOSTA]", res.text)
