// ==============================
// KANBAN DRAG & DROP (CRM)
// + Toast + Rollback
// ==============================

// 1) Pega CSRF token do cookie (Django exige em POST via fetch)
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

// 2) Toast (Bootstrap)
// Mostra mensagens sem alert()
function showToast(message, type) {
    // type: "success" | "danger" | "warning" | "info"
    const container = document.getElementById('toastContainer');
    if (!container) return;

    const toastEl = document.createElement('div');
    toastEl.className = `toast align-items-center text-bg-${type} border-0`;
    toastEl.setAttribute('role', 'alert');
    toastEl.setAttribute('aria-live', 'assertive');
    toastEl.setAttribute('aria-atomic', 'true');

    toastEl.innerHTML = `
        <div class="d-flex">
        <div class="toast-body">${message}</div>
        <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
        </div>
    `;

    container.appendChild(toastEl);

    // Bootstrap Toast precisa do objeto JS do Bootstrap
    const toast = new bootstrap.Toast(toastEl, { delay: 2200 });
    toast.show();

    // remove do DOM depois de sumir (limpeza)
    toastEl.addEventListener('hidden.bs.toast', () => {
        toastEl.remove();
    });
}

// 3) Guarda o id do card arrastado + coluna de origem (para rollback)
let draggedCardId = null;
let originZone = null;


function updateCardBadge(opId, statusFollowup) {
    const badge = document.getElementById(`badge-${opId}`);
    if (!badge) return;

    // limpa classes anteriores
    badge.className = 'badge';

    if (statusFollowup === 'atrasado') {
        badge.classList.add('bg-danger');
        badge.textContent = 'Atrasado';
    } else if (statusFollowup === 'hoje') {
        badge.classList.add('bg-warning', 'text-dark');
        badge.textContent = 'Hoje';
    } else if (statusFollowup === 'futuro') {
        badge.classList.add('bg-success');
        badge.textContent = 'Agendado';
    } else {
        badge.classList.add('bg-secondary');
        badge.textContent = 'Sem follow-up';
    }
}

<span id="badge-{{ o.pk }}" class="badge ...">...</span>




// 4) Inicializa quando HTML estiver pronto
document.addEventListener('DOMContentLoaded', () => {
    const kanban = document.getElementById('kanban');
    if (!kanban) return;

    const moveUrlPrefix = kanban.dataset.moveUrlPrefix || '/oportunidades/';

    const cards = document.querySelectorAll('.kanban-card');
    const dropzones = document.querySelectorAll('.dropzone');

    // 4.1 Drag start/end em cada card
    cards.forEach((card) => {
        card.addEventListener('dragstart', () => {
        draggedCardId = card.dataset.id;
        originZone = card.closest('.dropzone'); // coluna onde estava antes
        card.classList.add('opacity-50');
        });

        card.addEventListener('dragend', () => {
        card.classList.remove('opacity-50');
        });
    });

    // 4.2 Dropzone: permitir drop + salvar via fetch
    dropzones.forEach((zone) => {
        zone.addEventListener('dragover', (event) => {
        event.preventDefault();
        zone.classList.add('border', 'border-primary');
        });

        zone.addEventListener('dragleave', () => {
        zone.classList.remove('border', 'border-primary');
        });

        zone.addEventListener('drop', async (event) => {
        event.preventDefault();
        zone.classList.remove('border', 'border-primary');

        const newStage = zone.dataset.stage;
        if (!draggedCardId) return;

        const card = document.querySelector(`.kanban-card[data-id="${draggedCardId}"]`);
        if (!card) return;

        const oldStage = originZone ? originZone.dataset.stage : null;

        // Se soltou na mesma coluna, não faz nada
        if (oldStage && newStage === oldStage) {
            draggedCardId = null;
            originZone = null;
            return;
        }

        // Move visualmente primeiro (UX rápida)
        zone.appendChild(card);

        const formData = new FormData();
        formData.append('stage', newStage);

        // Monta a URL sem hardcode
        const url = `${moveUrlPrefix}${draggedCardId}/mover-etapa-json/`;

        try {
            const response = await fetch(url, {
            method: 'POST',
            headers: { 'X-CSRFToken': csrftoken },
            body: formData
            });

            const data = await response.json();

            if (!response.ok || !data.ok) {
            // rollback: volta card pra coluna original
            if (originZone) originZone.appendChild(card);

            showToast(data.error || 'Erro ao mover etapa.', 'danger');
            } else {
            showToast('Etapa atualizada com sucesso.', 'success');
            }
        } catch (err) {
            if (originZone) originZone.appendChild(card);
            showToast('Falha de rede ao mover etapa.', 'danger');
        } finally {
            draggedCardId = null;
            originZone = null;
        }
        });
      // ==============================
        // BUSCA INSTANTÂNEA (KANBAN)
        // ==============================

        const searchInput = document.getElementById('kanbanSearch');
        const stageFilter = document.getElementById('kanbanStageFilter');
        const clearBtn = document.getElementById('kanbanClearFilters');

        function applyKanbanFilters() {
            const query = (searchInput?.value || '').trim().toLowerCase();
            const stage = stageFilter?.value || '';

            const allCards = document.querySelectorAll('.kanban-card');

            allCards.forEach((card) => {
            const searchable = (card.dataset.search || '').toLowerCase();
            const cardStage = card.dataset.stage || '';

            const matchText = query === '' || searchable.includes(query);
            const matchStage = stage === '' || cardStage === stage;

            // mostra/oculta
            card.style.display = (matchText && matchStage) ? '' : 'none';
            });
        }

        if (searchInput) {
            searchInput.addEventListener('input', applyKanbanFilters);
        }

        if (stageFilter) {
            stageFilter.addEventListener('change', applyKanbanFilters);
        }

        if (clearBtn) {
            clearBtn.addEventListener('click', () => {
            if (searchInput) searchInput.value = '';
            if (stageFilter) stageFilter.value = '';
            applyKanbanFilters();
            });
        }

        // ==============================
        // QUICK VIEW (MODAL)
        // ==============================

        const qvModalEl = document.getElementById('modalQuickView');
        const qvTitle = document.getElementById('qvTitle');
        const qvSubtitle = document.getElementById('qvSubtitle');
        const qvStage = document.getElementById('qvStage');
        const qvStatus = document.getElementById('qvStatus');
        const qvValor = document.getElementById('qvValor');
        const qvFollowup = document.getElementById('qvFollowup');
        const qvError = document.getElementById('qvError');
        const qvOpenLink = document.getElementById('qvOpenLink');
        const qvNewFollowupLink = document.getElementById('qvNewFollowupLink');

        // abre o modal ao clicar no card (mas não interfere no drag)
        document.querySelectorAll('.kanban-card').forEach((card) => {
            card.addEventListener('click', async (event) => {
            // se o usuário estiver arrastando, não abre modal
            if (draggedCardId) return;

            const id = card.dataset.id;
            currentQuickViewId = id;
            if (qvFollowupError) {
                qvFollowupError.classList.add('d-none');
                qvFollowupError.textContent = '';
            }
            if (qvFollowupForm) qvFollowupForm.reset();

            if (!id || !qvModalEl) return;

            // reset visual
            qvError.classList.add('d-none');
            qvError.textContent = '';
            qvFollowup.textContent = 'Carregando...';

            // abre modal imediatamente (UX rápida)
            const modal = new bootstrap.Modal(qvModalEl);
            modal.show();

            try {
                const resp = await fetch(`/oportunidades/${id}/resumo-json/`);
                const data = await resp.json();

                if (!resp.ok || !data.ok) {
                qvError.textContent = data.error || 'Erro ao carregar resumo.';
                qvError.classList.remove('d-none');
                return;
                }

                qvTitle.textContent = `Oportunidade #${data.id}`;
                qvSubtitle.textContent = data.empresa ? `${data.contato} — ${data.empresa}` : data.contato;

                qvStage.textContent = data.stage;
                qvStatus.textContent = data.status;
                qvValor.textContent = data.valor;

                if (data.proximo_followup_data) {
                qvFollowup.textContent = `${data.proximo_followup_data} — ${data.proximo_followup_tipo}`;
                } else {
                qvFollowup.textContent = 'Nenhum follow-up pendente.';
                }

                qvOpenLink.href = data.url_oportunidade;
                qvNewFollowupLink.href = `${data.url_oportunidade}followups/`;

            } catch (err) {
                qvError.textContent = 'Falha de rede.';
                qvError.classList.remove('d-none');
            }
            });
        });

        if (qvSaveFollowupBtn && qvFollowupForm) {
        qvSaveFollowupBtn.addEventListener('click', async () => {
        if (!currentQuickViewId) return;

        qvFollowupError.classList.add('d-none');
        qvFollowupError.textContent = '';

        const formData = new FormData(qvFollowupForm);

        try {
            const resp = await fetch(`/oportunidades/${currentQuickViewId}/followup/criar-json/`, {
            method: 'POST',
            headers: { 'X-CSRFToken': csrftoken },
            body: formData
            });

            const data = await resp.json();

            if (!resp.ok || !data.ok) {
            qvFollowupError.textContent = data.error || 'Erro ao salvar follow-up.';
            qvFollowupError.classList.remove('d-none');
            return;
            }

            // Atualiza o texto "Próximo follow-up" no modal
            if (qvFollowup) {
            qvFollowup.textContent = `${data.agendado_para} — ${data.tipo}`;
            }

            // Toast de sucesso (se você já tem showToast no kanban.js)
            if (typeof showToast === 'function') {
            showToast('Follow-up criado com sucesso.', 'success');
            }

            // Reset do form
            qvFollowupForm.reset();

        } catch (err) {
            qvFollowupError.textContent = 'Falha de rede.';
            qvFollowupError.classList.remove('d-none');
        }
        });
    }


        // REFERÊNCIAS
        const qvFollowupForm = document.getElementById('qvFollowupForm');
        const qvFollowupError = document.getElementById('qvFollowupError');
        const qvSaveFollowupBtn = document.getElementById('qvSaveFollowupBtn');

        let currentQuickViewId = null; // guarda o id do card aberto no modal


    
    });
});
