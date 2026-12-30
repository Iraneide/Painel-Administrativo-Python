(() => {
    const modal = document.querySelector('#modal-usuario');
    const titulo = modal.querySelector('h2');
    const corpo = modal.querySelector('.conteudo-modal');
    let consulta;
    let salvando = false;

    modal.addEventListener('close', () => {
        consulta?.abort();
        corpo.replaceChildren();
    });
    modal.addEventListener('cancel', evento => {
        if (salvando) evento.preventDefault();
    });
    modal.addEventListener('click', evento => {
        if (evento.target.closest('[data-cancelar]')) {
            evento.preventDefault();
            if (!salvando) modal.close();
        }
    });

    async function abrir(link) {
        consulta?.abort();
        const controle = new AbortController();
        consulta = controle;
        modal.dataset.acao = new URL(link.href).searchParams.get('acao');
        titulo.textContent = 'Carregando…';
        corpo.replaceChildren();
        if (!modal.open) modal.showModal();
        try {
            const resposta = await fetch(link.href, {signal: controle.signal});
            if (resposta.redirected) return location.assign(resposta.url);
            if (!resposta.ok) throw new Error();
            const pagina = new DOMParser().parseFromString(await resposta.text(), 'text/html');
            if (controle.signal.aborted) return;
            const secao = pagina.querySelector('section.cad');
            const form = secao.querySelector('form');
            titulo.textContent = pagina.querySelector('.titulo-pagina h1').textContent;
            secao.querySelector('.voltar-lista').remove();
            form.action = link.href;
            corpo.replaceChildren(secao);
            aplicarMascaras(form);
            if (form.hasAttribute('data-busca-cep')) ativarBuscaCep(form);
            corpo.scrollTop = 0;
            modal.querySelector('button[data-cancelar]').focus();
        } catch {
            if (!controle.signal.aborted) titulo.textContent = 'Não foi possível abrir o cadastro. Tente novamente.';
        }
    }

    document.addEventListener('click', evento => {
        const link = evento.target.closest('.lista-usuarios a.acao, .lista-usuarios a.principal, #modal-usuario a.principal');
        if (!link || evento.ctrlKey || evento.metaKey || evento.shiftKey || evento.altKey) return;
        evento.preventDefault();
        if (!salvando) abrir(link);
    });

    modal.addEventListener('submit', async evento => {
        evento.preventDefault();
        if (salvando || modal.dataset.acao === 'ver') return;
        const form = evento.target;
        const dados = new FormData(form, evento.submitter);
        const botao = form.querySelector('button');
        const aviso = document.createElement('p');
        aviso.className = 'erro';
        aviso.setAttribute('role', 'alert');
        corpo.querySelector('.erro')?.remove();
        salvando = botao.disabled = true;
        try {
            const resposta = await fetch(form.action, {
                method: 'POST', body: dados, headers: {'X-Modal': 'usuario'}
            });
            if (resposta.redirected) return location.assign(resposta.url);
            if (resposta.status === 204) return location.reload();
            if (!resposta.ok) throw new Error();
            const pagina = new DOMParser().parseFromString(await resposta.text(), 'text/html');
            aviso.textContent = pagina.querySelector('.cad .erro').textContent;
        } catch {
            aviso.textContent = 'Não foi possível confirmar a operação. Confira a lista antes de tentar novamente.';
        } finally {
            salvando = botao.disabled = false;
        }
        form.prepend(aviso);
        corpo.scrollTop = 0;
    });
})();

(() => {
    const barra = document.querySelector('.barra-equipe');
    const form = barra.querySelector('form');
    const campo = form.elements.q;
    const tabela = document.querySelector('.lista-usuarios .tabela');
    tabela.setAttribute('aria-live', 'polite');
    const aviso = document.createElement('small');
    aviso.setAttribute('role', 'status');
    barra.after(aviso);
    const limpar = form.querySelector('a') || document.createElement('a');
    limpar.textContent = 'Limpar';
    limpar.href = '?secao=usuarios';
    limpar.hidden = !campo.value;
    form.append(limpar);
    let timer, consulta;

    function agendar(atraso) {
        clearTimeout(timer);
        consulta?.abort();
        limpar.hidden = !campo.value;
        aviso.textContent = '';
        timer = setTimeout(buscar, atraso);
    }

    async function buscar() {
        const controle = new AbortController();
        consulta = controle;
        const url = new URL(location.href);
        const termo = campo.value.trim();
        if (termo) url.searchParams.set('q', termo);
        else url.searchParams.delete('q');
        tabela.setAttribute('aria-busy', 'true');
        try {
            const resposta = await fetch(url, {signal: controle.signal});
            if (resposta.redirected) return location.assign(resposta.url);
            if (!resposta.ok) throw new Error();
            const pagina = new DOMParser().parseFromString(await resposta.text(), 'text/html');
            if (controle.signal.aborted) return;
            const nav = pagina.querySelector('.barra-equipe nav');
            const linhas = pagina.querySelector('.lista-usuarios tbody');
            if (!nav || !linhas) throw new Error();
            tabela.querySelector('tbody').replaceWith(linhas);
            barra.querySelector('nav').replaceWith(nav);
            history.replaceState(null, '', url);
        } catch {
            if (!controle.signal.aborted) aviso.textContent = 'A lista não foi atualizada. Tente buscar novamente.';
        } finally {
            if (consulta === controle) tabela.removeAttribute('aria-busy');
        }
    }

    campo.addEventListener('input', () => agendar(200));
    form.addEventListener('submit', evento => {
        evento.preventDefault();
        agendar(0);
    });
    limpar.addEventListener('click', evento => {
        evento.preventDefault();
        campo.value = '';
        campo.focus();
        agendar(0);
    });
})();

