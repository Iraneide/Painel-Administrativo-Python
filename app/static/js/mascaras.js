(() => {
    const digitos = texto => texto.replace(/\D/g, '');
    const formatos = {
        cpf: valor => valor.slice(0, 11)
            .replace(/^(\d{3})(\d)/, '$1.$2')
            .replace(/^(\d{3}\.\d{3})(\d)/, '$1.$2')
            .replace(/^(\d{3}\.\d{3}\.\d{3})(\d)/, '$1-$2'),
        cep: valor => valor.slice(0, 8).replace(/^(\d{5})(\d)/, '$1-$2'),
        telefone(valor) {
            const numero = valor.replace(/^55(?=\d{10,11}$)/, '').slice(0, 11);
            if (!numero) return '';
            const ddd = '(' + numero.slice(0, 2);
            if (numero.length <= 2) return ddd;
            const corte = numero.length === 11 ? 5 : 4;
            const linha = numero.slice(2);
            return ddd + ') ' + linha.slice(0, corte) +
                (linha.length > corte ? '-' + linha.slice(corte) : '');
        }
    };

    function formatar(campo) {
        const formato = formatos[campo.dataset.mascara];
        if (!formato) return;
        const texto = campo.value;
        const novo = formato(digitos(texto));
        if (texto === novo) return;
        const antes = digitos(texto.slice(0, campo.selectionStart)).length;
        campo.value = novo;
        let posicao = 0;
        let contagem = 0;
        while (posicao < novo.length && contagem < antes) {
            if (/\d/.test(novo[posicao++])) contagem++;
        }
        campo.setSelectionRange(posicao, posicao);
    }

    const seletor = 'input[data-mascara]';
    window.aplicarMascaras = raiz => raiz.querySelectorAll(seletor).forEach(formatar);
    document.addEventListener('input', evento => {
        if (evento.target.matches(seletor)) formatar(evento.target);
    });
    // Envia apenas os números, mantendo a apresentação no formulário.
    document.addEventListener('formdata', evento => {
        evento.target.querySelectorAll(seletor).forEach(campo => {
            if (evento.formData.has(campo.name)) {
                evento.formData.set(campo.name, digitos(campo.value));
            }
        });
    });
    aplicarMascaras(document);
})();

