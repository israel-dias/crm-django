function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
        const cookie = cookies[i].trim();
        if (cookie.substring(0, name.length + 1) === (name + '=')) {
            cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
            break;
        }
        }
    }
    return cookieValue;
}

const csrftoken = getCookie('csrftoken');

document.addEventListener('DOMContentLoaded', () => {
    const btnSalvar = document.getElementById('btnSalvarInteracao');
    const form = document.getElementById('interacaoForm');
    const errorBox = document.getElementById('interacaoFormError');
    const list = document.getElementById('interacaoList');

    const oportunidadeId = document.body.dataset.oportunidadeId;

    if (!btnSalvar || !form || !oportunidadeId) return;

    btnSalvar.addEventListener('click', async () => {
        errorBox.classList.add('d-none');
        errorBox.textContent = '';

        const formData = new FormData(form);

        try {
        const resp = await fetch(`/oportunidades/${oportunidadeId}/interacao/criar-json/`, {
            method: 'POST',
            headers: { 'X-CSRFToken': csrftoken },
            body: formData
        });

        const data = await resp.json();

        if (!resp.ok || !data.ok) {
            errorBox.textContent = data.error || 'Erro ao salvar interação.';
            errorBox.classList.remove('d-none');
            return;
        }

        // inserir no topo da lista
        const li = document.createElement('li');
        li.className = 'list-group-item';
        li.innerHTML = `
            <div class="d-flex justify-content-between">
            <div>
                <strong>${data.criado_em}</strong> —
                ${data.tipo} —
                <span class="text-muted">${data.usuario}</span>
            </div>
            </div>
            <div class="mt-2">${data.descricao}</div>
        `;

        if (list) list.prepend(li);

        // fechar modal
        const modalEl = document.getElementById('modalInteracao');
        const modal = bootstrap.Modal.getInstance(modalEl);
        modal.hide();

        // limpar
        form.reset();
        } catch (err) {
        errorBox.textContent = 'Falha de rede.';
        errorBox.classList.remove('d-none');
        }
    });
});
