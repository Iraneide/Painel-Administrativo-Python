import config

from app.database.conexao import conectar


def carregar_configuracao():
    """Cria a configuração inicial e preserva os valores já cadastrados."""
    with conectar() as conexao:
        with conexao.cursor(dictionary=True) as cursor:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS config (
                    id INT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
                    nome_sistema VARCHAR(150) NOT NULL,
                    email_sistema VARCHAR(254) NOT NULL UNIQUE,
                    telefone_sistema VARCHAR(30) NOT NULL DEFAULT '',
                    endereco_sistema VARCHAR(255) NOT NULL DEFAULT '',
                    logo VARCHAR(255) NOT NULL,
                    icone VARCHAR(255) NOT NULL
                ) DEFAULT CHARSET=utf8mb4
            """)
            cursor.execute("""
                INSERT INTO config
                    (nome_sistema, email_sistema, telefone_sistema, endereco_sistema, logo, icone)
                SELECT %s, %s, %s, %s, %s, %s FROM DUAL
                WHERE NOT EXISTS (SELECT 1 FROM config)
            """, (config.NOME_SISTEMA, config.EMAIL_SISTEMA, config.TELEFONE_SISTEMA,
                  config.ENDERECO_SISTEMA, config.LOGO, config.ICONE))
            cursor.execute("""
                SELECT nome_sistema, email_sistema, telefone_sistema, endereco_sistema, logo, icone
                FROM config ORDER BY id LIMIT 1
            """)
            dados = cursor.fetchone()
        conexao.commit()
        return {campo.upper(): valor for campo, valor in dados.items()}
