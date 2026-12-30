from contextlib import nullcontext
from io import BytesIO
from tempfile import TemporaryDirectory
from time import time
from unittest.mock import patch

from PIL import Image

from app import create_app, bcrypt
from app.database.conexao import conectar


def testar():
    with patch('app.criar_admin_padrao'):
        app = create_app()
    app.testing = True
    base = '/painel?secao=usuarios'
    novo = base + '&acao=novo'
    editar = base + '&acao=editar&id=2'
    excluir = base + '&acao=excluir&id=2'
    with conectar() as db, TemporaryDirectory() as pasta, db.cursor() as cur:
        app.instance_path = pasta
        cur.execute('SHOW CREATE TABLE usuarios')
        ddl = cur.fetchone()[1]
        assert ddl.startswith('CREATE TABLE ')
        cur.execute(ddl.replace('CREATE TABLE ', 'CREATE TEMPORARY TABLE ', 1))
        cur.execute('ALTER TABLE usuarios AUTO_INCREMENT=1')
        cur.execute("INSERT INTO usuarios(id,nome,nivel,ativo,email) VALUES (1,'Admin','Administrador','Sim','admin@example.org')")
        db.commit()
        with (
            patch('app.routes.usuarios.conectar', side_effect=lambda: nullcontext(db)),
            patch('app.routes.painel.conectar', side_effect=lambda: nullcontext(db)),
            patch('app.routes.login.conectar', side_effect=lambda: nullcontext(db)),
            patch('app.utils.auth.conectar', side_effect=lambda: nullcontext(db)),
        ):
            c = app.test_client()
            assert c.get(base).status_code == 302
            with c.session_transaction() as s:
                s.update(usuario_id=1,usuario_nome='Admin',usuario_nivel='Administrador',sessao_expira_em=time()+60)
            propria = c.get(base).text
            assert 'modal-usuario' in propria and 'js/usuarios.js' in propria
            assert 'Novo usuário' in propria and 'class="acao excluir"' not in propria
            cadastro = c.get(novo).text
            assert 'Cadastrar usuário' in cadastro and 'data-busca-cep' in cadastro and 'data-status-cep' in cadastro
            with c.session_transaction() as s:
                token = s['usuarios_token']
            assert c.post(novo).status_code == 403
            dados = dict(token=token,nome='Teste',email='teste@example.org',nivel='comum',
                         ativo='Sim',cpf='123.456.789-01',assinatura='Teste',senha='Exemplo123',confirmar_senha='Exemplo123')
            foto = BytesIO()
            Image.new('RGB',(40,40)).save(foto,'PNG')
            foto.seek(0)
            assert c.post(novo,data=dict(dados,foto=(foto,'perfil.png'))).status_code == 303
            assert 'já está em uso' in c.post(novo,data=dados).text
            lista = c.get(base+'&q=Teste').text
            assert 'teste@example.org' in lista
            assert 'teste@example.org' in c.get(base+'&filtro=ativos').text
            assert 'teste@example.org' not in c.get(base+'&filtro=inativos').text
            assert 'class="acao ver"' not in lista
            for op in ('desativar', 'editar', 'excluir'):
                link = lista.split(f'class="acao {op}"')[1].split('</a>')[0]
                assert '<svg' in link and f'acao={op}&amp;id=2' in link
            assert '12345678901' in c.get(base+'&acao=ver&id=2').text
            with c.get('/painel/usuarios/2/foto') as resposta:
                assert resposta.mimetype == 'image/jpeg'
            assert 'data-busca-cep' in c.get(editar).text
            assert 'data-busca-cep' not in c.get(base+'&acao=ver&id=2').text
            assert 'Salvar alterações' in c.get(editar).text
            cur.execute('SELECT senha FROM usuarios WHERE id=2')
            senha = cur.fetchone()[0]
            assert bcrypt.check_password_hash(senha,dados['senha'])
            assert senha not in c.get(editar).text
            outro = app.test_client()
            assert outro.post('/login',data=dict(email=dados['email'],password=dados['senha'])).location.endswith('/painel')
            assert outro.get(base).status_code == 403
            confirmar = dict(token=token, confirmar='sim')
            for op, proxima in [('desativar','ativar'), ('ativar','desativar')]:
                url = base + '&acao=' + op + '&id=2'
                assert op.capitalize() + ' usuário' in c.get(url).text
                assert c.post(url,data=confirmar,headers={'X-Modal':'usuario'}).status_code == 204
                assert f'class="acao {proxima}"' in c.get(base).text
            assert 'própria conta' in c.post(base+'&acao=desativar&id=1',data=confirmar).text
            dados.update(senha='',confirmar_senha='',nome='Editado',ativo='Não')
            assert c.post(editar,data=dados, headers={'X-Modal':'usuario'}).status_code == 204
            assert 'teste@example.org' in c.get(base+'&filtro=inativos').text
            assert outro.get('/painel').status_code == 302
            cur.execute('SELECT nome,senha,ativo FROM usuarios WHERE id=2')
            assert cur.fetchone()==('Editado',senha,'Não')
            assert 'própria conta' in c.post(base+'&acao=editar&id=1',data=dados).text
            assert 'Confirmar exclusão' in c.get(excluir).text
            confirmar = dict(token=token,confirmar='sim')
            assert 'própria conta' in c.post(base+'&acao=excluir&id=1',data=confirmar).text
            assert c.post(excluir,data=confirmar, headers={'X-Modal':'usuario'}).status_code == 204
            assert c.get(editar).status_code == 404
            print('CRUD OK')


if __name__ == '__main__':
    testar()







