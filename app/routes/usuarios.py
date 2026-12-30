import re
from secrets import compare_digest, token_hex

from flask import abort, flash, redirect, request, session, url_for
from mysql.connector import IntegrityError

from app import bcrypt
from app.database.conexao import conectar
from app.routes.painel import CAMPOS_PERFIL, ler_imagem, pasta_fotos

LIMITES = {**CAMPOS_PERFIL, 'assinatura': 100}
NIVEIS = ('comum', 'Administrador')
STATUS = ('Sim', 'Não')
TITULOS = {'novo': 'Novo usuário', 'editar': 'Editar usuário',
           'ativar': 'Ativar usuário', 'desativar': 'Desativar usuário',
           'ver': 'Detalhes do usuário', 'excluir': 'Excluir usuário'}


def validar(dados, senha, novo):
    if not dados['nome'] or not re.fullmatch(r'[^\s@]+@[^\s@]+', dados['email']):
        return 'Informe o nome e um e-mail válido.'
    if any(len(dados[k]) > limite for k, limite in LIMITES.items()):
        return 'Confira o tamanho dos campos.'
    for campo, tamanhos in [('cpf', (11,)), ('cep', (8,)), ('telefone', (10, 11))]:
        if dados[campo]:
            numero = re.sub(r'[().\s-]', '', dados[campo])
            if not re.fullmatch('[0-9]+', numero) or len(numero) not in tamanhos:
                return f'Confira o campo {campo.upper()}.'
            dados[campo] = numero
    if dados['nivel'] not in NIVEIS or dados['ativo'] not in STATUS:
        return 'Selecione o nível e a situação da conta.'
    if senha != request.form.get('confirmar_senha', ''):
        return 'As senhas não coincidem.'
    if (novo or senha) and (len(senha) < 8 or len(senha.encode()) > 72):
        return 'A senha deve ter pelo menos 8 caracteres e no máximo 72 bytes.'


def salvar(db, cursor, acao, codigo, dados):
    if acao in ('ativar', 'desativar'):
        if codigo == session['usuario_id']:
            return 'Você não pode alterar a situação da própria conta.'
        if request.form.get('confirmar') != 'sim':
            return 'Confirme a alteração de acesso.'
        cursor.execute('UPDATE usuarios SET ativo=%s WHERE id=%s',
                       ('Sim' if acao == 'ativar' else 'Não', codigo))
        db.commit()
        return None
    if codigo == session['usuario_id'] and (
        acao == 'excluir' or dados['nivel'] != 'Administrador' or dados['ativo'] != 'Sim'
    ):
        return 'Você não pode excluir, desativar ou rebaixar sua própria conta.'
    if acao == 'excluir':
        if request.form.get('confirmar') != 'sim':
            return 'Confirme a exclusão.'
        cursor.execute('DELETE FROM usuarios WHERE id=%s', (codigo,))
        db.commit()
        return None

    senha = request.form.get('senha', '')
    erro = validar(dados, senha, acao == 'novo')
    if erro:
        return erro
    cursor.execute('SELECT id FROM usuarios WHERE email=%s AND id<>%s LIMIT 1 FOR UPDATE',
                   (dados['email'], codigo or 0))
    if cursor.fetchone():
        return 'Este e-mail já está em uso.'
    foto = request.files.get('foto')
    if foto:
        try:
            imagem = ler_imagem(foto, 512).convert('RGB')
        except ValueError:
            return 'Escolha uma foto JPG ou PNG de até 2 MB e 16 megapixels.'
    valores = dados.copy()
    if senha:
        valores['senha'] = bcrypt.generate_password_hash(senha).decode()
    if foto:
        valores['foto'] = token_hex(16) + '.jpg'
    campos = ', '.join(f'{k}=%s' for k in valores)
    if acao == 'novo':
        cursor.execute(f'INSERT INTO usuarios SET {campos}', tuple(valores.values()))
        codigo = cursor.lastrowid
    else:
        cursor.execute(f'UPDATE usuarios SET {campos} WHERE id=%s', (*valores.values(), codigo))
    if foto:
        pasta = pasta_fotos(codigo)
        pasta.mkdir(parents=True, exist_ok=True)
        imagem.save(pasta / valores['foto'], quality=90)
    db.commit()
    if codigo == session['usuario_id']:
        session['usuario_nome'] = dados['nome']
        if foto:
            session['usuario_foto'] = valores['foto']


def gerenciar():
    request.max_content_length = 3 * 1024 * 1024
    acao = request.args.get('acao', 'listar')
    if acao != 'listar' and acao not in TITULOS:
        abort(404)
    post = request.method == 'POST'
    token = session.setdefault('usuarios_token', token_hex(32))
    if post:
        if acao not in ('novo', 'editar', 'excluir', 'ativar', 'desativar'):
            abort(405)
        if not compare_digest(request.form.get('token', '').encode(), token.encode()):
            abort(403)
    contexto = dict(acao=acao, titulo=TITULOS.get(acao, 'Listar usuários'),
                    limites=LIMITES, niveis=NIVEIS, situacoes=STATUS, token=token)
    with conectar() as db, db.cursor(dictionary=True) as cursor:
        bloqueio = ' FOR UPDATE' if post else ''
        cursor.execute("SELECT id FROM usuarios WHERE id=%s AND nivel='Administrador' AND ativo='Sim'" + bloqueio,
                       (session['usuario_id'],))
        if not cursor.fetchone():
            abort(403)
        if acao == 'listar':
            busca = request.args.get('q', '').strip()[:100]
            termo = '%' + busca + '%'
            cursor.execute('SELECT id,nome,email,nivel,ativo,telefone,foto FROM usuarios '
                           'WHERE nome LIKE %s OR email LIKE %s OR id=%s OR LENGTH(%s)=0 ORDER BY nome,id',
                           (termo, termo, int(busca) if busca.isdecimal() and len(busca) <= 10 else 0, busca))
            lista = cursor.fetchall()
            ativos = sum(item['ativo'] == 'Sim' for item in lista)
            totais = {'todos': len(lista), 'ativos': ativos, 'inativos': len(lista) - ativos}
            filtro = request.args.get('filtro', 'todos')
            if filtro not in totais:
                filtro = 'todos'
            if filtro != 'todos':
                lista = [item for item in lista if (item['ativo'] == 'Sim') == (filtro == 'ativos')]
            return dict(contexto, lista=lista, busca=busca, filtro=filtro, totais=totais)

        codigo = None
        registro = {'nivel': 'comum', 'ativo': 'Sim'}
        if acao != 'novo':
            codigo = request.args.get('id', type=int)
            if not codigo or not 0 < codigo <= 2147483647:
                abort(404)
            cursor.execute(f"SELECT id,{','.join(LIMITES)},nivel,ativo,foto,data_cadastro,data_atualizacao "
                           "FROM usuarios WHERE id=%s" + bloqueio, (codigo,))
            registro = cursor.fetchone()
            if not registro:
                abort(404)
        if post:
            dados = {k: request.form.get(k, '').strip() for k in (*LIMITES, 'nivel', 'ativo')}
            try:
                erro = salvar(db, cursor, acao, codigo, dados)
            except IntegrityError:
                erro = 'Não foi possível concluir a operação. Verifique os registros vinculados.'
            except OSError:
                erro = 'Não foi possível salvar a foto.'
            if not erro:
                flash({'novo': 'Usuário cadastrado.', 'editar': 'Usuário atualizado.',
                       'ativar': 'Usuário ativado.', 'desativar': 'Usuário desativado.',
                       'excluir': 'Usuário excluído.'}[acao], 'success')
                if request.headers.get('X-Modal') == 'usuario':
                    return '', 204
                return redirect(url_for('painel.inicio', secao='usuarios'), code=303)
            db.rollback()
            contexto['erro'] = erro
            if acao in ('novo', 'editar'):
                registro.update(dados)
        return dict(contexto, usuario=registro)




