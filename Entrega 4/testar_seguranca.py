import xpresso_server

client = xpresso_server.app.test_client()

print("1. Hash armazenado de Carlos:", xpresso_server.servidor.banco_de_dados["Carlos"]["senha_hash"][:45])

res_login = client.post("/api/login", json={"usuario": "Carlos", "senha": "2342"})
if res_login.status_code != 200:
    res_login = client.post("/api/login", json={"usuario": "Carlos", "senha": "Carlos@2026!"})

token_carlos = res_login.get_json()["token"]

# Teste transferencia
res_idor = client.post(
    "/api/transferir-ouro",
    headers={"Authorization": f"Bearer {token_carlos}"},
    json={"remetente": "MestreArthur", "destinatario": "Carlos", "quantia": 2000}
)
print(f"2. Teste IDOR -> HTTP {res_idor.status_code}: {res_idor.get_json()}")

# Teste vazamento de erro
res_err = client.get("/api/debug-servidor")
print(f"3. Teste Erro Interno -> HTTP {res_err.status_code}: {res_err.get_json()}")