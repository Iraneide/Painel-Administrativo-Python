# Valtrevo | Painel administrativo em Python

Aplicação web em Flask e MySQL para cadastrar usuários, atualizar perfis e controlar o acesso ao sistema.

## Funcionalidades

- Login com senhas protegidas por bcrypt e sessões de uma hora.
- Busca por nome, e-mail ou ID e filtros por situação da conta.
- Cadastro, edição, ativação, desativação e exclusão em janelas modais.
- Foto de perfil e preenchimento de endereço pelo ViaCEP.
- Administração restrita a contas ativas com nível de administrador.

## Instalação local

Use Python 3.14 e MySQL 8. No PowerShell, abra a pasta do projeto e execute os comandos abaixo.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item config.example.py config.py
~~~

1. Crie um banco MySQL vazio chamado **valtrevo** com codificação utf8mb4. Selecione esse banco e execute o arquivo **schema.sql**.
2. Em **config.py**, configure a conexão com o MySQL. A conta do banco precisa ler e gravar dados e criar a tabela de configurações.
3. Defina **EMAIL_SISTEMA** e **SENHA_PADRAO** para o administrador inicial. Use uma senha exclusiva. Mantenha o modo de teste desativado para evitar o preenchimento automático das credenciais.
4. Inicie o servidor de desenvolvimento.

~~~powershell
.\.venv\Scripts\python.exe -m flask --app run run
~~~

Acesse [o painel local](http://127.0.0.1:5000). O primeiro início cria a conta administrativa se ainda não existir um administrador.

## Testes

Execute o teste em um banco de desenvolvimento configurado conforme as instruções acima. Ele usa uma tabela temporária para os usuários e requer permissão para criar tabelas temporárias.

~~~powershell
.\.venv\Scripts\python.exe testar_usuarios.py
~~~

As configurações locais, a chave de sessão e as fotos enviadas pelos usuários ficam fora do controle de versão.
