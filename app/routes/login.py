from time import time

from flask import Blueprint, current_app, render_template, request, session, redirect, url_for, flash

from app import bcrypt
from app.database.conexao import conectar
from config import MODO_TESTE, SENHA_PADRAO


main = Blueprint('main', __name__)


@main.get('/login')
@main.route('/')
def tela_login():
    if 'usuario_id' in session:
        return redirect(url_for('painel.inicio'))
    if request.args.get('sessao_expirada') == '1':
        flash('Sua sessão expirou. Faça o login novamente.', 'danger')
        return redirect(url_for('main.tela_login'))
    return render_template(
        'login.html',
        MODO_TESTE=MODO_TESTE,
        EMAIL_PADRAO=current_app.config['EMAIL_SISTEMA'],
        SENHA_PADRAO=SENHA_PADRAO,
    )


@main.post('/login')
def login():
    email = request.form.get('email')
    senha = request.form.get('password')
    lembrar = request.form.get('remember')

    with conectar() as db, db.cursor(dictionary=True) as cursor:
        cursor.execute(
            "SELECT id, nome, nivel, foto, ativo, senha FROM usuarios WHERE email = %s LIMIT 1",
            (email,),
        )
        usuario = cursor.fetchone()

    if usuario and usuario['ativo'] != 'Sim':
        flash('Usuário inativo. Contate o administrador.')
        return redirect(url_for('main.tela_login'))

    senha_valida = False
    if usuario and usuario['senha'] and senha:
        try:
            senha_valida = bcrypt.check_password_hash(usuario['senha'], senha)
        except ValueError:
            current_app.logger.warning('Não foi possível validar a senha do usuário %s com bcrypt.', usuario['id'])

    if senha_valida:
        session.permanent = bool(lembrar)
        session['usuario_id'] = usuario['id']
        session['usuario_nome'] = usuario['nome']
        session['usuario_nivel'] = usuario['nivel']
        session['usuario_foto'] = usuario.get('foto')
        session.pop('usuarios_token', None)
        session.pop('perfil_token', None)
        session.pop('config_token', None)
        session['sessao_expira_em'] = time() + current_app.permanent_session_lifetime.total_seconds()

        return redirect(url_for('painel.inicio'))
    flash('E-mail ou senha incorretos!', 'danger')
    return redirect(url_for('main.tela_login'))

