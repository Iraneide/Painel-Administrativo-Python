const sessao = document.querySelector('.sessao');
const fimDaSessao = Date.now() + Number(sessao.dataset.restante);
const duracao = Number(sessao.dataset.duracao);
const voltarAoLogin = () => window.location.replace(sessao.dataset.login);
const relogio = sessao.querySelector('[role="timer"]');
const barra = sessao.querySelector('.sessao-trilha span');

function atualizarTempo() {
    const restante = Math.max(0, fimDaSessao - Date.now());
    const segundos = Math.ceil(restante / 1000);
    relogio.textContent = [Math.floor(segundos / 60), segundos % 60]
        .map(valor => String(valor).padStart(2, '0')).join(':');
    barra.style.transform = 'scaleX(' + Math.min(1, restante / duracao) + ')';
    sessao.classList.toggle('expirando', segundos <= 10);
}
atualizarTempo();
window.setInterval(atualizarTempo, 1000);
document.addEventListener('visibilitychange', atualizarTempo);

window.setTimeout(voltarAoLogin, Math.max(0, fimDaSessao - Date.now()));
window.addEventListener('pageshow', verificarSessao);
document.addEventListener('visibilitychange', verificarSessao);

function verificarSessao() {
    if (Date.now() >= fimDaSessao) voltarAoLogin();
}
