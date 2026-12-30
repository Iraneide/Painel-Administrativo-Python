from pathlib import Path
from secrets import compare_digest, token_hex
from time import localtime, time

from flask import (
    Blueprint, abort, current_app, flash, make_response, redirect,
    render_template, request, send_from_directory, session, url_for,
)
from PIL import Image, ImageOps

from app import bcrypt
from app.database.conexao import conectar
from app.utils.auth import login_required

painel = Blueprint('painel', __name__)


@painel.route('/painel', methods=['GET', 'POST'])
@login_required
def inicio():
    usuarios = None
    if request.args.get('secao') == 'usuarios':
        from app.routes.usuarios import gerenciar
        usuarios = gerenciar()
        if not isinstance(usuarios, dict):
            return usuarios
    elif request.method == 'POST':
        abort(405)
    nome = session.get('usuario_nome')
    nivel = session.get('usuario_nivel')

    token_config = None
    if nivel == 'Administrador':
        token_config = session.setdefault('config_token', token_hex(24))

    foto = session.get('usuario_foto')
    if foto == current_app.config['AVATAR_ADMIN']:
        foto = None  # O template usa a imagem padrão do administrador.
    tempo_restante_ms = max(0, round((session['sessao_expira_em'] - time()) * 1000))
    resposta = make_response(render_template(
        'painel.html', usuarios=usuarios, token_config=token_config, nome=nome, nivel=nivel, ano=localtime().tm_year,
        foto=url_for('painel.avatar', v=foto) if foto else None, tempo_restante_ms=tempo_restante_ms
    ))
    resposta.cache_control.no_store = True
    return resposta


@painel.route('/logout', methods=['POST'])
def logout():
    session.clear()
    flash('Deslogado com sucesso!', 'success')
    return redirect(url_for('main.tela_login'))

def pasta_fotos(codigo=None):
    return Path(current_app.instance_path) / 'fotos' / str(int(codigo or session['usuario_id']))


@painel.get('/painel/avatar/padrao')
@login_required
def avatar_padrao():
    return send_from_directory(Path(current_app.instance_path) / 'fotos',
                               current_app.config['AVATAR_ADMIN'])


@painel.get('/painel/avatar')
@login_required
def avatar():
    arquivo = session.get('usuario_foto')
    if not arquivo or not arquivo.endswith('.jpg') or Path(arquivo).name != arquivo:
        abort(404)
    resposta = send_from_directory(pasta_fotos(), arquivo)
    resposta.cache_control.no_store = True
    return resposta


CAMPOS_PERFIL = {
    'nome': 100, 'telefone': 20, 'email': 100, 'cpf': 14, 'cep': 10,
    'endereco': 200, 'numero': 10, 'complemento': 100, 'bairro': 100,
    'cidade': 100, 'estado': 100,
}


@painel.get('/painel/perfil')
@login_required
def dados_perfil():
    with conectar() as db, db.cursor(dictionary=True) as cursor:
        cursor.execute(
            f"SELECT {', '.join(CAMPOS_PERFIL)}, foto, nivel FROM usuarios WHERE id=%s",
            (session['usuario_id'],)
        )
        dados = cursor.fetchone()
    if not dados:
        abort(404)
    arquivo = dados.pop('foto')
    nivel = dados.pop('nivel')
    session['usuario_foto'] = arquivo
    if arquivo and arquivo != current_app.config['AVATAR_ADMIN']:
        imagem = url_for('painel.avatar', v=arquivo)
    elif nivel == 'Administrador':
        imagem = url_for('painel.avatar_padrao')
    else:
        imagem = None
    resposta = make_response(render_template(
        'perfil.html', dados=dados, limites=CAMPOS_PERFIL,
        imagem=imagem, token=session.setdefault('perfil_token', token_hex(24))
    ))
    resposta.cache_control.no_store = True
    return resposta


@painel.post('/painel/perfil')
@login_required
def perfil():
    request.max_content_length = 3 * 1024 * 1024
    if not session.get('perfil_token') or not compare_digest(
        request.form.get('token', '').encode(), session['perfil_token'].encode()
    ):
        abort(403)
    dados = {campo: request.form.get(campo, '').strip() for campo in CAMPOS_PERFIL}
    nome = dados['nome']
    if any(len(dados[k]) > limite for k, limite in CAMPOS_PERFIL.items()) or not all(
        parte.strip() for parte in dados['email'].split('@')
    ) or dados['email'].count('@') != 1:
        flash('Confira o e-mail e o tamanho dos campos.')
        return redirect(url_for('painel.inicio'))
    with conectar() as db, db.cursor() as cursor:
        cursor.execute('SELECT 1 FROM usuarios WHERE email=%s AND id<>%s LIMIT 1',
                       (dados['email'], session['usuario_id']))
        if cursor.fetchone():
            flash('Este e-mail já está em uso.')
            return redirect(url_for('painel.inicio'))
    if not 1 <= len(nome) <= 100:
        flash('Informe um nome de até 100 caracteres.')
        return redirect(url_for('painel.inicio'))

    senha = request.form.get('nova_senha', '')
    if senha != request.form.get('confirmar_senha', ''):
        flash('As senhas não coincidem.')
        return redirect(url_for('painel.inicio'))
    if senha:
        if len(senha) < 8 or len(senha.encode()) > 72:
            flash('A senha deve ter pelo menos 8 caracteres e no máximo 72 bytes.')
            return redirect(url_for('painel.inicio'))
        dados['senha'] = bcrypt.generate_password_hash(senha).decode('utf-8')

    foto = request.files.get('foto')
    arquivo = None
    if foto:
        try:
            retrato = ler_imagem(foto, 512).convert('RGB')
        except ValueError:
            flash('Escolha uma foto JPG ou PNG de até 2 MB e 16 megapixels.')
            return redirect(url_for('painel.inicio'))
        pasta_fotos().mkdir(parents=True, exist_ok=True)
        arquivo = token_hex(16) + '.jpg'
        retrato.save(pasta_fotos() / arquivo, quality=90)

    with conectar() as conexao:
        with conexao.cursor() as cursor:
            campos = ', '.join(f'{campo}=%s' for campo in dados)
            cursor.execute(f'UPDATE usuarios SET {campos}, foto=COALESCE(%s, foto) WHERE id=%s',
                           (*dados.values(), arquivo, session['usuario_id']))
        conexao.commit()
    session['usuario_nome'] = nome
    if arquivo:
        session['usuario_foto'] = arquivo
    flash('Perfil atualizado com sucesso!', 'success')
    return redirect(url_for('painel.inicio'))


def ler_imagem(arquivo, tamanho):
    try:
        if arquivo.stream.seek(0, 2) > 2 * 1024 * 1024:
            raise ValueError
        arquivo.stream.seek(0)
        with Image.open(arquivo.stream, formats=['PNG', 'JPEG']) as imagem:
            if imagem.width * imagem.height > 16_000_000:
                raise ValueError
            imagem.thumbnail((tamanho, tamanho))
            return ImageOps.exif_transpose(imagem)
    except (OSError, Image.DecompressionBombError, SyntaxError) as erro:
        raise ValueError from erro


@painel.post('/painel/configuracoes')
@login_required
def configuracoes():
    request.max_content_length = 5 * 1024 * 1024
    token = session.get('config_token')
    if session.get('usuario_nivel') != 'Administrador' or not token or not compare_digest(
        request.form.get('token', '').encode(), token.encode()
    ):
        abort(403)

    limites = {'nome_sistema': 150, 'email_sistema': 254,
               'telefone_sistema': 30, 'endereco_sistema': 255}
    dados = {k: request.form.get(k, '').strip() for k in limites}
    email = dados['email_sistema']
    if (not dados['nome_sistema'] or any(len(dados[k]) > n for k, n in limites.items())
            or email.count('@') != 1 or not all(email.split('@'))
            or any(c.isspace() for c in email)):
        flash('Confira o nome, o e-mail e o tamanho dos campos.', 'danger')
        return redirect(url_for('painel.inicio'))

    with conectar() as db, db.cursor() as cursor:
        cursor.execute("SELECT 1 FROM usuarios WHERE id=%s AND nivel='Administrador' AND ativo='Sim'",
                       (session['usuario_id'],))
        if not cursor.fetchone():
            abort(403)
        try:
            imagens = {campo: ler_imagem(request.files[campo], tamanho)
                       for campo, tamanho in [('logo', 1024), ('icone', 128)]
                       if request.files.get(campo)}
        except ValueError:
            flash('Escolha imagens PNG ou JPG de até 2 MB e 16 megapixels.', 'danger')
            return redirect(url_for('painel.inicio'))

        arquivos = []
        try:
            for campo, imagem in imagens.items():
                dados[campo] = f'img/{campo}-{token_hex(12)}.png'
                destino = Path(current_app.static_folder) / dados[campo]
                arquivos.append(destino)
                imagem.convert('RGBA').save(destino, 'PNG')
            campos = ', '.join(f'{campo}=%s' for campo in dados)
            cursor.execute(f'UPDATE config SET {campos} ORDER BY id LIMIT 1', tuple(dados.values()))
            db.commit()
        except Exception:
            for arquivo in arquivos:
                arquivo.unlink(missing_ok=True)
            raise

    current_app.config.update({k.upper(): v for k, v in dados.items()})
    flash('Configurações salvas com sucesso!', 'success')
    return redirect(url_for('painel.inicio'))


@painel.get('/painel/usuarios/<int:codigo>/foto')
@login_required
def foto_usuario(codigo):
    with conectar() as db, db.cursor() as cursor:
        cursor.execute("SELECT id FROM usuarios WHERE id=%s AND nivel='Administrador' AND ativo='Sim'",
                       (session['usuario_id'],))
        if not cursor.fetchone():
            abort(403)
        cursor.execute("SELECT foto FROM usuarios WHERE id=%s", (codigo,))
        registro = cursor.fetchone()
    if not registro or not registro[0]:
        abort(404)
    arquivo = registro[0]
    if arquivo == current_app.config['AVATAR_ADMIN']:
        return avatar_padrao()
    if not arquivo.endswith('.jpg') or Path(arquivo).name != arquivo:
        abort(404)
    resposta = send_from_directory(pasta_fotos(codigo), arquivo)
    resposta.cache_control.no_store = True
    return resposta

