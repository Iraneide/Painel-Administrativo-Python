const lateral = document.querySelector('#lateral');
const alternar = document.querySelector('#alternar');
const fundo = document.querySelector('.fundo-menu');
const perfil = document.querySelector('.perfil');
const pagina = document.querySelector('.pagina');
const compacto = document.querySelector('#compacto');
const mobile = matchMedia('(max-width: 700px)');
try { compacto.checked = localStorage.getItem('valtrevo.compacto') === 'sim'; } catch {}

function mostrarMenu(aberto) {
    perfil.open = false;
    lateral.hidden = !aberto;
    fundo.hidden = !(mobile.matches && aberto);
    pagina.inert = !fundo.hidden;
    alternar.setAttribute('aria-expanded', String(aberto));
    alternar.setAttribute('aria-label', aberto ? 'Recolher menu' : 'Abrir menu');
    if (!fundo.hidden) lateral.querySelector('.fechar').focus();
}
function iniciarMenu() {
    mostrarMenu(!mobile.matches && !compacto.checked);
}
function fecharMenu() {
    mostrarMenu(false);
    alternar.focus();
}
iniciarMenu();
mobile.addEventListener('change', iniciarMenu);
alternar.onclick = () => {
    mostrarMenu(lateral.hidden);
    if (!mobile.matches) {
        compacto.checked = lateral.hidden;
        salvarPreferencia();
    }
};
function salvarPreferencia() {
    try { localStorage.setItem('valtrevo.compacto', compacto.checked ? 'sim' : 'nao'); } catch {}
}
const preferencias = document.querySelector('#preferencias');
const formConfig = preferencias.querySelector('form');
preferencias.addEventListener('click', evento => {
    if (evento.target.closest('[data-fechar]')) preferencias.close();
});
formConfig.addEventListener('submit', () => {
    salvarPreferencia();
    iniciarMenu();
});
preferencias.addEventListener('close', () => {
    formConfig.reset();
    compacto.checked = lateral.hidden && !mobile.matches;
    try { compacto.checked = localStorage.getItem('valtrevo.compacto') === 'sim'; } catch {}
});
for (const campo of formConfig.querySelectorAll('input[type=file]')) {
    const imagem = campo.previousElementSibling;
    const original = imagem.src;
    function limparPrevia() {
        if (imagem.src.startsWith('blob:')) URL.revokeObjectURL(imagem.src);
        imagem.src = original;
        campo.setCustomValidity('');
    }
    preferencias.addEventListener('close', limparPrevia);
    campo.addEventListener('change', () => {
        limparPrevia();
        const arquivo = campo.files[0];
        if (!arquivo) return;
        if (!['image/png', 'image/jpeg'].includes(arquivo.type) || arquivo.size > 2097152) {
            campo.setCustomValidity('Escolha um PNG ou JPG de até 2 MB.');
            campo.reportValidity();
            return;
        }
        imagem.src = URL.createObjectURL(arquivo);
    });
}
fundo.onclick = fecharMenu;
lateral.querySelector('.fechar').onclick = fecharMenu;
document.addEventListener('keydown', event => {
    if (event.key !== 'Escape') return;
    if (perfil.open) {
        perfil.open = false;
        perfil.querySelector('summary').focus();
    } else if (!fundo.hidden) fecharMenu();
});
for (const tipo of ['click', 'focusin']) {
    document.addEventListener(tipo, event => {
        if (!perfil.contains(event.target)) perfil.open = false;
    });
}
for (const botao of document.querySelectorAll('[data-dialogo]')) {
    botao.onclick = () => {
        if (perfil.contains(botao)) {
            perfil.open = false;
            perfil.querySelector('summary').focus();
        } else if (!fundo.hidden) {
            fecharMenu();
        }
        if (botao.dataset.dialogo === 'edicao') carregarPerfil();
        document.getElementById(botao.dataset.dialogo).showModal();
    };
}
for (const foto of document.querySelectorAll('.avatar img')) {
    function usarAvatarPadrao() {
        const padrao = foto.dataset.padrao;
        if (padrao && foto.getAttribute('src') !== padrao) {
            foto.src = padrao;
        } else {
            foto.remove();
        }
    }
    foto.onerror = usarAvatarPadrao;
    if (foto.complete && !foto.naturalWidth) usarAvatarPadrao();
}
const edicao = document.querySelector('#edicao');
const dadosPerfil = document.querySelector('#dados-perfil');
dadosPerfil.addEventListener('input', event => {
    if (event.target.type !== 'password') return;
    const {nova_senha, confirmar_senha} = event.target.form.elements;
    confirmar_senha.setCustomValidity(nova_senha.value === confirmar_senha.value
        ? '' : 'As senhas não coincidem.');
    nova_senha.setCustomValidity(new TextEncoder().encode(nova_senha.value).length > 72
        ? 'Use uma senha mais curta (máximo de 72 bytes).' : '');
});
edicao.addEventListener('click', event => {
    if (event.target.closest('[data-fechar]')) edicao.close();
});
function ativarBuscaCep(form) {
    const campos = form.elements;
    const aviso = form.querySelector('[data-status-cep]');
    const mapa = {endereco: 'logradouro', bairro: 'bairro', cidade: 'localidade', estado: 'uf'};
    let consulta;
    form.closest('dialog')?.addEventListener('close', () => consulta?.abort(), {once: true});
    campos.cep.addEventListener('input', async () => {
        consulta?.abort();
        aviso.textContent = '';
        const cep = campos.cep.value.replace(/\D/g, '');
        if (cep.length !== 8) return;

        const controle = new AbortController();
        consulta = controle;
        const limite = setTimeout(() => controle.abort('tempo'), 8000);
        const anteriores = new Map(Object.keys(mapa).map(nome => [nome, campos[nome].value]));
        aviso.textContent = 'Buscando endereço…';
        try {
            const resposta = await fetch(`https://viacep.com.br/ws/${cep}/json/`, {
                signal: controle.signal, referrerPolicy: 'no-referrer'
            });
            if (!resposta.ok) throw new Error();
            const dados = await resposta.json();
            if (controle.signal.aborted) return;
            if (dados.erro) {
                aviso.textContent = 'CEP não encontrado. Confira o CEP ou preencha o endereço manualmente.';
                return;
            }
            if (!dados.localidade || !dados.uf) throw new Error();
            for (const [nome, anterior] of anteriores) {
                if (campos[nome].value === anterior) campos[nome].value = dados[mapa[nome]] || '';
            }
            aviso.textContent = dados.logradouro && dados.bairro
                ? 'Confira o endereço e informe o número.'
                : 'Confira a cidade e complete os campos em branco.';
        } catch {
            if (!controle.signal.aborted || controle.signal.reason === 'tempo') {
                aviso.textContent = 'Consulta indisponível. Confira e preencha o endereço manualmente.';
            }
        } finally {
            clearTimeout(limite);
        }
    });
}

document.querySelectorAll('form[data-busca-cep]').forEach(ativarBuscaCep);

async function carregarPerfil() {
    const consulta = new AbortController();
    edicao.addEventListener('close', () => consulta.abort(), {once: true});
    dadosPerfil.textContent = 'Carregando perfil…';
    edicao.scrollTop = 0;
    try {
        const resposta = await fetch(dadosPerfil.dataset.url, {signal: consulta.signal});
        if (resposta.redirected) {
            window.location.reload();
            return;
        }
        if (!resposta.ok) throw new Error();
        dadosPerfil.innerHTML = await resposta.text();
        aplicarMascaras(dadosPerfil);
        ativarBuscaCep(dadosPerfil.querySelector('form'));
    } catch (erro) {
        if (!consulta.signal.aborted) dadosPerfil.textContent = 'Não foi possível carregar o perfil. Feche e tente novamente.';
    }
}

document.querySelectorAll('.aviso-perfil').forEach(aviso => {
    aviso.querySelector('button').addEventListener('click', () => aviso.remove());
});

document.querySelectorAll('.sucesso-perfil').forEach(popup => {
    popup.addEventListener('close', () => perfil.querySelector('summary').focus());
    popup.showModal();
});

