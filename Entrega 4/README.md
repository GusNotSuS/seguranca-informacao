# Entrega 4 — Auditoria e Correção de Vulnerabilidades (XPRESSO MMORPG)

Evolução do sistema de autenticação da Entrega 2 para API Web, submetido à auditoria pré-publicação.

## Como Executar Auditoria e Retestes
1. Copie .env.example para .env e defina SERVER_SECRET_KEY (mínimo 32 caracteres).
2. Instale dependências e ferramentas: pip install -r requirements.txt bandit pip-audit
3. Análise estática (SAST): python -m bandit -r xpresso_server.py
4. Auditoria de dependências (SCA): python -m pip_audit -r requirements.txt
5. Testes funcionais de segurança: python testar_seguranca.py