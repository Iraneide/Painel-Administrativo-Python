from pathlib import Path
from secrets import token_bytes
from datetime import timedelta
from time import time

from flask import Flask, session
from flask_bcrypt import Bcrypt

from app.database.conexao import conectar
from app.database.configuracao import carregar_configuracao
from config import EMAIL_SISTEMA, NOME_SISTEMA, SENHA_PADRAO

bcrypt = Bcrypt()
AVATAR_ADMIN = 'avatar-administrador.png'


def create_app():
    app = Flask(__name__)
    app.config.update(carregar_configuracao())

    chave = Path(app.instance_path) / 'sessao.key'
    chave.parent.mkdir(parents=True, exist_ok=True)
    if not chave.exists():
        with chave.open('xb') as arquivo:
            arquivo.write(token_bytes(32))
    app.config['SECRET_KEY'] = chave.read_bytes()

    bcrypt.init_app(app)

    from app.routes.login import main
    from app.routes.painel import painel

    app.register_blueprint(main)
    app.register_blueprint(painel)

    app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=1)

    @app.before_request
    def expirar_sessao():
        if 'usuario_id' in session and time() >= session.get('sessao_expira_em', 0):
            session.clear()

    app.config['AVATAR_ADMIN'] = AVATAR_ADMIN
    criar_admin_padrao()

    return app


def criar_admin_padrao():
    with conectar() as conexao:
        with conexao.cursor() as cursor:
            cursor.execute("SHOW COLUMNS FROM usuarios LIKE 'foto'")
            if not cursor.fetchone():
                cursor.execute("ALTER TABLE usuarios ADD COLUMN foto VARCHAR(255) NULL")

            cursor.execute("SELECT 1 FROM usuarios WHERE nivel = 'Administrador' LIMIT 1")
            if cursor.fetchone():
                cursor.execute(
                    "UPDATE usuarios SET foto = %s WHERE nivel = 'Administrador' "
                    "AND (foto IS NULL OR TRIM(foto) = '')", (AVATAR_ADMIN,)
                )
            else:
                senha = bcrypt.generate_password_hash(SENHA_PADRAO).decode('utf-8')
                cursor.execute(
                    "INSERT INTO usuarios (nome, email, senha, nivel, ativo, foto) "
                    "VALUES (%s, %s, %s, 'Administrador', 'Sim', %s)",
                    (NOME_SISTEMA, EMAIL_SISTEMA, senha, AVATAR_ADMIN)
                )
        conexao.commit()

