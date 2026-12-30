from functools import wraps

from app.database.conexao import conectar

from flask import flash, redirect, session, url_for


def login_required(funcao):
    @wraps(funcao)
    def verificar_login(*args, **kwargs):
        if 'usuario_id' not in session:
            flash('Você precisa estar logado para acessar o painel! Faça o login primeiro.', 'danger')
            return redirect(url_for('main.tela_login'))
        with conectar() as db, db.cursor(dictionary=True) as cursor:
            cursor.execute("SELECT nome, nivel, foto FROM usuarios WHERE id=%s AND ativo='Sim'",
                           (session['usuario_id'],))
            conta = cursor.fetchone()
        if not conta:
            session.clear()
            flash('Conta indisponível. Contate o administrador.', 'danger')
            return redirect(url_for('main.tela_login'))
        session.update(usuario_nome=conta['nome'], usuario_nivel=conta['nivel'],
                       usuario_foto=conta['foto'])
        return funcao(*args, **kwargs)

    return verificar_login

