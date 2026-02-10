from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.shortcuts import get_object_or_404, redirect
from django.http import HttpResponseForbidden, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.db import transaction
from django.db.models import Case, When, Value, IntegerField
from clientes.models import Cliente
from .forms import FollowUpForm
from .models import Oportunidade, FollowUp, HistoricoOportunidade, InteracaoOportunidade



class OportunidadeListView(LoginRequiredMixin, ListView):
    model = Oportunidade
    template_name = 'oportunidades/oportunidade_list.html'
    context_object_name = 'oportunidades'

    def get_queryset(self):
        qs = super().get_queryset().select_related('contato', 'responsavel')

        # Admin vê tudo; usuário comum vê só as oportunidades dele
        if self.request.user.is_staff:
            return qs.order_by('-atualizado_em')

        return qs.filter(responsavel=self.request.user).order_by('-atualizado_em')


class OportunidadeDetailView(LoginRequiredMixin, DetailView):
    model = Oportunidade
    template_name = 'oportunidades/oportunidade_detail.html'
    context_object_name = 'oportunidade'

    def get_queryset(self):
        qs = super().get_queryset().select_related('contato', 'responsavel')

        if self.request.user.is_staff:
            return qs

        return qs.filter(responsavel=self.request.user)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        context['historico'] = self.object.historico.select_related('usuario').order_by('-criado_em')
        context['followups'] = self.object.followups.select_related('responsavel').order_by('agendado_para')
        context['interacoes'] = self.object.interacoes.select_related('usuario').order_by('-criado_em')

        return context


class OportunidadeDetailBaseView(LoginRequiredMixin, DetailView):
    model = Oportunidade
    template_name = "oportunidades/oportunidade_detail.html"
    context_object_name = "oportunidade"

    aba = "geral"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["aba"] = self.aba
        return context


class OportunidadeVisaoGeralView(OportunidadeDetailBaseView):
    aba = "geral"


class OportunidadeCreateView(LoginRequiredMixin, CreateView):
    model = Oportunidade
    fields = ['contato',  'valor_estimado', 'origem']
    template_name = 'oportunidades/oportunidade_form.html'
    success_url = reverse_lazy('oportunidade_list')

    def form_valid(self, form):
        # define automaticamente o responsável como o usuário logado
        form.instance.responsavel = self.request.user
        form.instance.stage = 'lead'   # garante início no funil
        form.instance.status = 'aberta'
        return super().form_valid(form)
    def get_initial(self):
        initial = super().get_initial()
        contato_id = self.request.GET.get('contato')
        if contato_id:
            initial['contato'] = contato_id
        return initial


class OportunidadeUpdateView(LoginRequiredMixin, UpdateView):
    model = Oportunidade
    fields = ['contato', 'valor_estimado', 'origem', 'motivo_perda']
    template_name = 'oportunidades/oportunidade_form.html'
    success_url = reverse_lazy('oportunidade_list')

    def get_queryset(self):
        qs = super().get_queryset()

        if self.request.user.is_staff:
            return qs

        return qs.filter(responsavel=self.request.user)


class OportunidadeFunnelView(LoginRequiredMixin, ListView):
    model = Oportunidade
    template_name = 'oportunidades/oportunidade_funnel.html'
    context_object_name = 'oportunidades'

    def get_queryset(self):
        qs = super().get_queryset().select_related('contato', 'responsavel')

        if self.request.user.is_staff:
            return qs.filter(status='aberta')

        return qs.filter(status='aberta', responsavel=self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        qs = (
            self.get_queryset()
            .prefetch_related('followups')  # importante pros badges
            .order_by('-atualizado_em')
        )

        context['colunas'] = {
            'lead': qs.filter(stage='lead'),
            'contato': qs.filter(stage='contato'),
            'proposta': qs.filter(stage='proposta'),
            'ganho': qs.filter(stage='ganho'),
            'perdido': qs.filter(stage='perdido'),
        }

        return context


class OportunidadeMoverEtapaView(LoginRequiredMixin, View):
    def post(self, request, pk):
        oportunidade = get_object_or_404(Oportunidade, pk=pk)

        # Permissão: admin ou responsável
        if not request.user.is_staff and oportunidade.responsavel != request.user:
            return HttpResponseForbidden("Sem permissão.")

        novo_stage = request.POST.get('stage')
        if not novo_stage:
            return redirect('oportunidade_detail', pk=oportunidade.pk)

        stage_antigo = oportunidade.stage

        # Se não mudou nada, não cria histórico
        if novo_stage == stage_antigo:
            return redirect('oportunidade_detail', pk=oportunidade.pk)

        #PARA GARANTIR QUE SE ALGO DER ERRADO O CÓDIGO VAI RETORNAR AO SE ESTADO ANTERIOR("tUDO OU NADA!") 
        #E QUE  "MUDAR_ETAPA" E "SALVAR HISTORICO ACONTEÇAM JUNTOS"
        with transaction.atomic():
            # 1) Atualiza a oportunidade
            oportunidade.stage = novo_stage

            # 2) Regras de encerramento automático
            if novo_stage in ('ganho', 'perdido'):
                oportunidade.status = 'encerrada'
                oportunidade.fechado_em = timezone.now()
            else:
                oportunidade.status = 'aberta'
                oportunidade.fechado_em = None

            oportunidade.save()

            # 3) Cria histórico
            HistoricoOportunidade.objects.create(
                oportunidade=oportunidade,
                usuario=request.user,
                evento='mudanca_stage',
                antes=stage_antigo,
                depois=novo_stage
            )

        return redirect('oportunidade_detail', pk=oportunidade.pk)


class OportunidadeConverterClienteView(LoginRequiredMixin, View):
    def post(self, request, pk):
        oportunidade = get_object_or_404(Oportunidade, pk=pk)

        # Permissão
        if not request.user.is_staff and oportunidade.responsavel != request.user:
            return HttpResponseForbidden("Sem permissão.")

        # Regra de negócio: só converter se for GANHO
        if oportunidade.stage != 'ganho':
            return HttpResponseForbidden("Só é possível converter quando a oportunidade estiver em 'Ganho'.")

        contato = oportunidade.contato

        with transaction.atomic():
            # Evita duplicar cliente: se já existir cliente para o contato, reaproveita
            cliente, created = Cliente.objects.get_or_create(
                contato=contato,
                defaults={
                    'nome': contato.nome,
                    'email': contato.email or f"sem-email-{contato.pk}@local",
                    'telefone': contato.telefone or "",
                    'empresa': contato.empresa or "",
                    'status': 'ativa',
                    'usuario': request.user,
                }
            )

            # garante que a oportunidade está encerrada e com fechado_em
            if oportunidade.status != 'encerrada':
                oportunidade.status = 'encerrada'
                oportunidade.fechado_em = timezone.now()
                oportunidade.save()

            # registra histórico da conversão
            HistoricoOportunidade.objects.create(
                oportunidade=oportunidade,
                usuario=request.user,
                evento='conversao_cliente',
                antes=f'Contato #{contato.pk}',
                depois=f'Cliente #{cliente.pk} {"(criado)" if created else "(já existia)"}'
            )

        return redirect('cliente_detail', pk=cliente.pk)


class OportunidadeFollowUpsView(OportunidadeDetailBaseView):
    aba = "followups"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["followups"] = self.object.followups.all().order_by("agendado_para")
        return context


class OportunidadeInteracoesView(OportunidadeDetailBaseView):
    aba = "interacoes"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["interacoes"] = self.object.interacoes.all().order_by("-criado_em")
        return context


class OportunidadeHistoricoView(OportunidadeDetailBaseView):
    aba = "historico"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["historicos"] = self.object.historicos.all().order_by("-criado_em")
        return context


class OportunidadeMoverEtapaJsonView(LoginRequiredMixin, View):
    def post(self, request, pk):
        oportunidade = get_object_or_404(Oportunidade, pk=pk)

        if not request.user.is_staff and oportunidade.responsavel != request.user:
            return JsonResponse({"ok": False, "error": "Sem permissão."}, status=403)

        novo_stage = request.POST.get("stage")
        if not novo_stage:
            return JsonResponse({"ok": False, "error": "Stage não enviado."}, status=400)

        stage_antigo = oportunidade.stage
        if novo_stage == stage_antigo:
            return JsonResponse({"ok": True, "stage": novo_stage})

        with transaction.atomic():
            # regras de encerramento (mesma lógica do mover normal)
            if novo_stage in ("ganho", "perdido"):
                novo_status = "encerrada"
                novo_fechado_em = timezone.now()
            else:
                novo_status = "aberta"
                novo_fechado_em = None

            if not oportunidade.can_move_to(novo_stage):
                return JsonResponse(
                    {"ok": False, "error": "Movimentação inválida para esta etapa."},
                    status=400
                )

            Oportunidade.objects.filter(pk=pk).update(
                stage=novo_stage,
                status=novo_status,
                fechado_em=novo_fechado_em,
            )

            HistoricoOportunidade.objects.create(
                oportunidade_id=pk,
                usuario=request.user,
                evento="mudanca_stage",
                antes=stage_antigo,
                depois=novo_stage,
            )

        return JsonResponse({"ok": True, "stage": novo_stage})


class OportunidadeResumoJsonView(LoginRequiredMixin, View):
    def get(self, request, pk):
        o = get_object_or_404(
            Oportunidade.objects.select_related('contato', 'responsavel'),
            pk=pk
        )

        if not request.user.is_staff and o.responsavel != request.user:
            return JsonResponse({"ok": False, "error": "Sem permissão."}, status=403)

        proximo = (
            o.followups.filter(status='pendente')
            .order_by('agendado_para')
            .first()
        )

        if proximo:
            prox_data = timezone.localtime(proximo.agendado_para).strftime("%d/%m/%Y %H:%M")
            prox_tipo = proximo.get_tipo_display()
        else:
            prox_data = None
            prox_tipo = None

        return JsonResponse({
            "ok": True,
            "id": o.pk,
            "contato": o.contato.nome,
            "empresa": o.contato.empresa or "",
            "stage": o.get_stage_display(),
            "status": o.get_status_display(),
            "valor": str(o.valor_estimado),
            "proximo_followup_data": prox_data,
            "proximo_followup_tipo": prox_tipo,
            "url_oportunidade": f"/oportunidades/{o.pk}/",
        })




class FollowUpHojeView(LoginRequiredMixin, ListView):
    model = FollowUp
    template_name = 'oportunidades/followup_hoje.html'
    context_object_name = 'followups'

    def get_queryset(self):
        agora = timezone.now()
        inicio = agora.replace(hour=0, minute=0, second=0, microsecond=0)
        fim = agora.replace(hour=23, minute=59, second=59, microsecond=999999)

        qs = (
            super().get_queryset()
            .select_related('oportunidade', 'responsavel', 'oportunidade__contato')
            .exclude(status__in=['concluido', 'cancelado'])
        )

        if not self.request.user.is_staff:
            qs = qs.filter(responsavel=self.request.user)

        # atrasados: agendado_para < inicio do dia
        qs = qs.annotate(
            prioridade=Case(
                When(agendado_para__lt=inicio, then=Value(0)),
                When(agendado_para__range=(inicio, fim), then=Value(1)),
                default=Value(2),
                output_field=IntegerField(),
            )
        ).order_by('prioridade', 'agendado_para')

        return qs


class FollowUpCreateView(LoginRequiredMixin, CreateView):
    model = FollowUp
    form_class = FollowUpForm
    template_name = 'oportunidades/followup_form.html'

    def dispatch(self, request, *args, **kwargs):
        self.oportunidade = get_object_or_404(Oportunidade, pk=self.kwargs['oportunidade_pk'])

        if not request.user.is_staff and self.oportunidade.responsavel != request.user:
            return HttpResponseForbidden("Sem permissão.")

        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        form.instance.oportunidade = self.oportunidade
        form.instance.responsavel = self.request.user
        form.instance.status = 'pendente'
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('oportunidade_detail', kwargs={'pk': self.oportunidade.pk})


class FollowUpConcluirView(LoginRequiredMixin, View):
    def post(self, request, pk):
        f = get_object_or_404(FollowUp, pk=pk)

        if not request.user.is_staff and f.responsavel != request.user:
            return HttpResponseForbidden("Sem permissão.")

        f.status = 'concluido'
        f.atualizado_em = timezone.now()
        f.save()

        return redirect('oportunidade_detail', pk=f.oportunidade.pk)


class FollowUpCancelarView(LoginRequiredMixin, View):
    def post(self, request, pk):
        f = get_object_or_404(FollowUp, pk=pk)

        if not request.user.is_staff and f.responsavel != request.user:
            return HttpResponseForbidden("Sem permissão.")

        f.status = 'cancelado'
        f.atualizado_em = timezone.now()
        f.save()

        return redirect('oportunidade_detail', pk=f.oportunidade.pk)


class FollowUpReagendarView(LoginRequiredMixin, View):
    def post(self, request, pk):
        f = get_object_or_404(FollowUp, pk=pk)

        if not request.user.is_staff and f.responsavel != request.user:
            return HttpResponseForbidden("Sem permissão.")

        nova_data = request.POST.get('agendado_para')
        if nova_data:
            # Django vai validar no model/form depois; aqui mantemos simples
            f.agendado_para = nova_data
            f.status = 'pendente'
            f.atualizado_em = timezone.now()
            f.save()

        return redirect('oportunidade_detail', pk=f.oportunidade.pk)


class FollowUpCreateJsonView(LoginRequiredMixin, View):
    def post(self, request, pk):
        oportunidade = get_object_or_404(Oportunidade, pk=pk)

        if not request.user.is_staff and oportunidade.responsavel != request.user:
            return JsonResponse({"ok": False, "error": "Sem permissão."}, status=403)

        tipo = request.POST.get("tipo", "mensagem")
        agendado_para = request.POST.get("agendado_para")
        notas = request.POST.get("notas", "")

        if not agendado_para:
            return JsonResponse({"ok": False, "error": "Informe data e hora."}, status=400)

        # agendado_para vem como "YYYY-MM-DDTHH:MM" do datetime-local
        # Django aceita esse formato na conversão do DateTimeField em muitos casos,
        # mas vamos converter de forma segura:
        try:
            dt = timezone.datetime.fromisoformat(agendado_para)
            if timezone.is_naive(dt):
                dt = timezone.make_aware(dt, timezone.get_current_timezone())
        except Exception:
            return JsonResponse({"ok": False, "error": "Data/hora inválida."}, status=400)

        f = FollowUp.objects.create(
            oportunidade=oportunidade,
            responsavel=request.user,
            tipo=tipo,
            status="pendente",
            agendado_para=dt,
            notas=notas
        )

        return JsonResponse({
            "ok": True,
            "id": f.pk,
            "tipo": f.get_tipo_display(),
            "status": f.get_status_display(),
            "agendado_para": timezone.localtime(f.agendado_para).strftime("%d/%m/%Y %H:%M"),
            "notas": f.notas or "",
            "status_followup": oportunidade.status_followup(),  # <<< ADICIONE ESTA LINHA

        })




class InteracaoCreateJsonView(LoginRequiredMixin, View):
    def post(self, request, pk):
        oportunidade = get_object_or_404(Oportunidade, pk=pk)

        if not request.user.is_staff and oportunidade.responsavel != request.user:
            return JsonResponse({"ok": False, "error": "Sem permissão."}, status=403)

        tipo = request.POST.get("tipo")
        descricao = request.POST.get("descricao", "").strip()

        if not tipo:
            return JsonResponse({"ok": False, "error": "Informe o tipo."}, status=400)

        if not descricao:
            return JsonResponse({"ok": False, "error": "Informe a descrição."}, status=400)

        i = InteracaoOportunidade.objects.create(
            oportunidade=oportunidade,
            usuario=request.user,
            tipo=tipo,
            descricao=descricao
        )

        return JsonResponse({
            "ok": True,
            "id": i.pk,
            "tipo": i.get_tipo_display(),
            "usuario": str(i.usuario),
            "criado_em": timezone.localtime(i.criado_em).strftime("%d/%m/%Y %H:%M"),
            "descricao": i.descricao
        })


class InteracaoCreateView(LoginRequiredMixin, CreateView):
    model = InteracaoOportunidade
    fields = ['tipo', 'descricao']
    template_name = 'oportunidades/interacao_form.html'

    # Buscar a unidade pai(roda antes do get e set)
    def dispatch(self, request, *args, **kwargs):
        self.oportunidade = get_object_or_404(Oportunidade, pk=self.kwargs['oportunidade_pk'])

        if not request.user.is_staff and self.oportunidade.responsavel != request.user:
            return HttpResponseForbidden("Sem permissão.")

        return super().dispatch(request, *args, **kwargs)

    #Validar permissão
    def form_valid(self, form):
        form.instance.oportunidade = self.oportunidade
        form.instance.usuario = self.request.user
        return super().form_valid(form)

    #Depois de salvar, volta para o detalhe da oportunidade
    def get_success_url(self):
        return reverse('oportunidade_detail', kwargs={'pk': self.oportunidade.pk})


class InteracaoUpdateView(LoginRequiredMixin, UpdateView):
    model = InteracaoOportunidade
    fields = ['tipo', 'descricao']
    template_name = 'oportunidades/interacao_form.html'

    def get_queryset(self):
        qs = super().get_queryset().select_related('oportunidade', 'usuario', 'oportunidade__responsavel')

        if self.request.user.is_staff:
            return qs

        return qs.filter(oportunidade__responsavel=self.request.user)

    def get_success_url(self):
        return reverse('oportunidade_detail', kwargs={'pk': self.object.oportunidade.pk})


class InteracaoDeleteView(LoginRequiredMixin, DeleteView):
    model = InteracaoOportunidade
    template_name = 'oportunidades/interacao_confirm_delete.html'

    def get_queryset(self):
        qs = super().get_queryset().select_related('oportunidade', 'oportunidade__responsavel')

        if self.request.user.is_staff:
            return qs

        return qs.filter(oportunidade__responsavel=self.request.user)

    def get_success_url(self):
        return reverse('oportunidade_detail', kwargs={'pk': self.object.oportunidade.pk})