# backend/app.py
from flask import Flask, request, jsonify, Response
from logic.calculos import calcular_comparativo
from logic.calculos import listar_codigos_ativos

import os
import json

app = Flask(__name__)

@app.route("/listar_ativos")
def listar_ativos():
    try:
        ativos = listar_codigos_ativos()
        return jsonify(ativos)
    except Exception as e:
        print("[ERRO] Falha ao listar ativos:", e)
        return jsonify([])


@app.route("/renderizar", methods=["POST"])
def renderizar():
    try:
        dados = request.get_json()
        print("[DEBUG] Dados recebidos:", dados)

        resultado = calcular_comparativo(
            dados.get("ativo_atual"),
            dados.get("ativo_novo"),
            dados.get("pu_atual"),
            dados.get("pu_novo"),
            dados.get("taxa_operacao")
        )

        if isinstance(resultado, dict) and resultado.get("erro"):
            return jsonify(resultado), 400

        return Response(
            json.dumps(resultado, default=lambda o: o.tolist() if hasattr(o, 'tolist') else o),
            mimetype='application/json'
        )

    except Exception as e:
        import traceback
        print("[ERRO] Erro ao processar request:")
        traceback.print_exc()
        return jsonify({"erro": str(e)}), 500

if __name__ == "__main__":
    app.run(debug=False, host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
