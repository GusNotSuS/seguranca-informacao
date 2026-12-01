import os
import json
from datetime import datetime, timedelta, timezone
import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, HashingError
from dotenv import load_dotenv
from flask import Flask, request, jsonify

load_dotenv()

app = Flask(__name__)

# Correção: Chave carregada via .env
SERVER_SECRET_KEY = os.getenv("SERVER_SECRET_KEY")
if not SERVER_SECRET_KEY or len(SERVER_SECRET_KEY) < 32:
    raise RuntimeError("SERVER_SECRET_KEY ausente")

app.config["SECRET_KEY"] = SERVER_SECRET_KEY


class SistemaXpresso:
    def __init__(self, db_file="usuarios_xpresso.json"):
        self.db_file = db_file
        # Correção Argon2id da Entrega 2
        self.ph = PasswordHasher(time_cost=2, memory_cost=65536, parallelism=1)
        self.banco_de_dados = self._carregar_banco()

    def _carregar_banco(self):
        dados_iniciais = {
            "Carlos": {
                "senha_hash": self.ph.hash("Carlos@2026!"),
                "ouro": 500
            },
            "MestreArthur": {
                "senha_hash": self.ph.hash("Arthur#Admin99"),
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

    if not usuario or len(senha) < 8:
        return jsonify({"erro": "Usuário obrigatório e senha deve ter no mínimo 8 caracteres"}), 400
    if usuario in servidor.banco_de_dados:
        return jsonify({"erro": f"O personagem '{usuario}' já está cadastrado"}), 409

    try:
        servidor.banco_de_dados[usuario] = {
            "senha_hash": servidor.ph.hash(senha),
            "ouro": 100
        }
        servidor._salvar_banco()
        return jsonify({"mensagem": f"Conta '{usuario}' criada com segurança no Xpresso MMORPG"}), 201
    except HashingError:
        return jsonify({"erro": "Falha ao processar credencial"}), 500


@app.route("/api/login", methods=["POST"])
def login():
    dados = request.get_json() or {}
    usuario = dados.get("usuario", "").strip()
    senha = dados.get("senha", "")

    jogador = servidor.banco_de_dados.get(usuario)
    if not jogador:
        return jsonify({"erro": "Credenciais inválidas"}), 401

    try:
        servidor.ph.verify(jogador["senha_hash"], senha)
        if servidor.ph.check_needs_rehash(jogador["senha_hash"]):
            jogador["senha_hash"] = servidor.ph.hash(senha)
            servidor._salvar_banco()
    except VerifyMismatchError:
        return jsonify({"erro": "Credenciais inválidas"}), 401

    # Correção: JWT com expiração
    agora = datetime.now(timezone.utc)
    payload = {
        "sub": usuario,
        "iat": agora,
        "exp": agora + timedelta(minutes=15)
    }
    token = jwt.encode(payload, SERVER_SECRET_KEY, algorithm="HS256")
    return jsonify({"mensagem": f"Bem-vindo ao Xpresso, {usuario}!", "token": token})


@app.route("/api/transferir-ouro", methods=["POST"])
def transferir_ouro():
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        return jsonify({"erro": "Token ausente"}), 401

    token = auth_header.split(" ")[1]
    try:
        claims = jwt.decode(token, SERVER_SECRET_KEY, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        return jsonify({"erro": "Sessão expirada"}), 401
    except jwt.InvalidTokenError:
        return jsonify({"erro": "Token inválido"}), 401

    dados = request.get_json() or {}
    jogador_autenticado = claims.get("sub")
    remetente = dados.get("remetente", jogador_autenticado)

    # Correção: Bloqueio de transferência se remetente não for dono do token
    if remetente != jogador_autenticado:
        return jsonify({"erro": "você só pode transferir ouro da sua conta"}), 403

    destinatario = dados.get("destinatario")
    quantia = int(dados.get("quantia", 0))

    db = servidor.banco_de_dados
    if destinatario not in db or destinatario == jogador_autenticado or quantia <= 0 or db[jogador_autenticado]["ouro"] < quantia:
        return jsonify({"erro": "Transferência inválida"}), 400

    db[jogador_autenticado]["ouro"] -= quantia
    db[destinatario]["ouro"] += quantia
    servidor._salvar_banco()
    return jsonify({"mensagem": "Ouro transferido", "saldo_remetente": db[jogador_autenticado]["ouro"]})


@app.route("/api/debug-servidor", methods=["GET"])
def debug_servidor():
    try:
        calculo = 10 / 0
        return jsonify({"resultado": calculo})
    except Exception:
        # Correção: Erro padrão
        return jsonify({"erro": "Erro interno no servidor do jogo"}), 500


if __name__ == "__main__":
    # Correção: só localhost e debug desativado
    host = os.getenv("APP_HOST", "127.0.0.1")
    debug_mode = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    app.run(host=host, port=5000, debug=debug_mode)