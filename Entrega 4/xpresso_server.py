import os
import json
import hashlib
import jwt
from flask import Flask, request, jsonify

app = Flask(__name__)

# Chave a mostra
SERVER_SECRET_KEY = "xpresso_mmorpg_chave_secreta_2026"
app.config["SECRET_KEY"] = SERVER_SECRET_KEY


class SistemaXpresso:
    def __init__(self, db_file="usuarios_xpresso.json"):
        self.db_file = db_file
        self.banco_de_dados = self._carregar_banco()

    def _carregar_banco(self):
        if os.path.exists(self.db_file):
            with open(self.db_file, "r", encoding="utf-8") as f:
                return json.load(f)
        # Criptografia fraca (MD5)
        dados_iniciais = {
            "Carlos": {
                "senha_hash": hashlib.md5("2342".encode()).hexdigest(),
                "ouro": 500
            },
            "MestreArthur": {
                "senha_hash": hashlib.md5("admin123".encode()).hexdigest(),
                "ouro": 10000
            }
        }
        self._salvar_banco(dados_iniciais)
        return dados_iniciais

    def _salvar_banco(self, dados=None):
        alvo = dados if dados is not None else self.banco_de_dados
        with open(self.db_file, "w", encoding="utf-8") as f:
            json.dump(alvo, f, indent=4, ensure_ascii=False)


servidor = SistemaXpresso()


@app.route("/api/registrar", methods=["POST"])
def registrar():
    dados = request.get_json() or {}
    usuario = dados.get("usuario", "").strip()
    senha = dados.get("senha", "")

    if not usuario or not senha:
        return jsonify({"erro": "Usuário e senha são obrigatórios"}), 400
    if usuario in servidor.banco_de_dados:
        return jsonify({"erro": f"O personagem '{usuario}' já está cadastrado"}), 409

    servidor.banco_de_dados[usuario] = {
        "senha_hash": hashlib.md5(senha.encode()).hexdigest(),
        "ouro": 100
    }
    servidor._salvar_banco()
    return jsonify({"mensagem": f"Conta '{usuario}' criada no Xpresso MMORPG"}), 201


@app.route("/api/login", methods=["POST"])
def login():
    dados = request.get_json() or {}
    usuario = dados.get("usuario", "").strip()
    senha = dados.get("senha", "")

    jogador = servidor.banco_de_dados.get(usuario)
    senha_md5 = hashlib.md5(senha.encode()).hexdigest()

    if not jogador or jogador["senha_hash"] != senha_md5:
        return jsonify({"erro": "Credenciais inválidas"}), 401

    # Token sem expirar
    token = jwt.encode({"sub": usuario}, SERVER_SECRET_KEY, algorithm="HS256")
    return jsonify({"mensagem": f"Bem-vindo ao Xpresso, {usuario}!", "token": token})


@app.route("/api/transferir-ouro", methods=["POST"])
def transferir_ouro():
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        return jsonify({"erro": "Token ausente"}), 401

    token = auth_header.split(" ")[1]
    try:
        jwt.decode(token, SERVER_SECRET_KEY, algorithms=["HS256"])
    except Exception as e:
        return jsonify({"erro": str(e)}), 401

    dados = request.get_json() or {}
    # Sem controle de acesso
    remetente = dados.get("remetente")
    destinatario = dados.get("destinatario")
    quantia = int(dados.get("quantia", 0))

    db = servidor.banco_de_dados
    if remetente not in db or destinatario not in db or quantia <= 0 or db[remetente]["ouro"] < quantia:
        return jsonify({"erro": "Transferência inválida"}), 400

    db[remetente]["ouro"] -= quantia
    db[destinatario]["ouro"] += quantia
    servidor._salvar_banco()
    return jsonify({"mensagem": "Ouro transferido", "saldo_remetente": db[remetente]["ouro"]})


@app.route("/api/debug-servidor", methods=["GET"])
def debug_servidor():
    try:
        calculo = 10 / 0
        return jsonify({"resultado": calculo})
    except Exception as e:
        # detalhes expostos do server
        return jsonify({
            "erro_interno": repr(e),
            "caminho_db": os.path.abspath(servidor.db_file),
            "debug": app.debug
        }), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)