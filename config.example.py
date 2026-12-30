MODO_TESTE = "Nao"
NOME_SISTEMA = "Sistema Valtrevo"
EMAIL_SISTEMA = "admin@example.com"
SENHA_PADRAO = ""
ENDERECO_SISTEMA = ""
TELEFONE_SISTEMA = ""
LOGO = "img/logo.png"
ICONE = "img/favicon.svg"

DB_HOST = "localhost"
DB_NAME = "valtrevo"
DB_USER = "valtrevo"
DB_PASSWORD = ""

if not 8 <= len(SENHA_PADRAO) or len(SENHA_PADRAO.encode()) > 72:
    raise ValueError("Defina SENHA_PADRAO em config.py (8 caracteres a 72 bytes).")
