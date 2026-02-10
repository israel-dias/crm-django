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
    const btnSalvar = document.getElementById('btnSalvarFollowup');
    const form = document.getElementById('followupForm');
    const errorBox = document.getElementById('followupFormError');
    const list = document.getElementById('followupList');

    // vem do base.html
    const oportunidadeId = document.body.dataset.oportunidadeId;

    if (!btnSalvar || !form || !oportunidadeId) return;

    btnSalvar.addEventListener('click', async () => {
        errorBox.classList.add('d-none');
        errorBox.textContent = '';

        const formData = new FormData(form);

        try {
        const resp = await fetch(`/oportunidades/${oportunidadeId}/followup/criar-json/`, {
            method: 'POST',
            headers: { 'X-CSRFToken': csrftoken },
            body: formData
            });

            const data = await resp.json();

            if (!resp.ok || !data.ok) {
                errorBox.textContent = data.error || 'Erro ao salvar follow-up.';
                errorBox.classList.remove('d-none');
                return;
            }

            // cria elemento e coloca na lista
            const li = document.createElement('li');
            li.className = 'list-group-item';
            li.innerHTML = `<strong>${data.agendado_para}</strong> — ${data.tipo} — ${data.status}`;
            if (list) list.prepend(li);


            // Atualiza o badge do card no funil (se a função existir carregada)
            if (typeof updateCardBadge === 'function' && data.status_followup) {
                updateCardBadge(oportunidadeId, data.status_followup);
            }

            // fecha modal
            const modalEl = document.getElementById('modalFollowup');
            const modal = bootstrap.Modal.getInstance(modalEl);
            modal.hide();

            // limpa campos
            form.reset();

        } catch (err) {
        errorBox.textContent = 'Falha de rede.';
        errorBox.classList.remove('d-none');
        }
    });
});
