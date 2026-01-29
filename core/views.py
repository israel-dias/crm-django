from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView
from django.utils import timezone

from oportunidades.models import Oportunidade, FollowUp
from contatos.models import Contato
from clientes.models import Cliente


class HomeView(LoginRequiredMixin, TemplateView):
    template_name = "core/home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        agora = timezone.localtime(timezone.now())

        # início do mês
        inicio_mes = agora.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

        # hoje
        inicio_hoje = agora.replace(hour=0, minute=0, second=0, microsecond=0)
        fim_hoje = agora.replace(hour=23, minute=59, second=59, microsecond=999999)

        # Base: usuário comum vê só o que é dele; staff vê tudo
        oportunidades_qs = Oportunidade.objects.select_related("contato", "responsavel")
        followups_qs = FollowUp.objects.select_related("oportunidade", "responsavel", "oportunidade__contato")
        contatos_qs = Contato.objects.all()
        clientes_qs = Cliente.objects.all()

        #Filtrar por usuário
        if not self.request.user.is_staff:
            oportunidades_qs = oportunidades_qs.filter(responsavel=self.request.user)
            followups_qs = followups_qs.filter(responsavel=self.request.user)
            contatos_qs = contatos_qs.filter(owner=self.request.user)
            # clientes_qs: depende da sua regra. Por enquanto, mostra todos.
            # Se quiser filtrar por usuário criador, dá pra ajustar depois.

        # MÉTRICAS PRINCIPAIS
        context["total_contatos"] = contatos_qs.count()
        context["total_clientes"] = clientes_qs.count()

        context["oportunidades_abertas"] = oportunidades_qs.filter(status="aberta").count()
        context["ganhos_mes"] = oportunidades_qs.filter(stage="ganho", fechado_em__gte=inicio_mes).count()
        context["perdidos_mes"] = oportunidades_qs.filter(stage="perdido", fechado_em__gte=inicio_mes).count()

        # Follow-ups
        context["followups_atrasados"] = followups_qs.filter(
            status="pendente",
            agendado_para__lt=inicio_hoje
        ).count()

        context["followups_hoje"] = followups_qs.filter(
            status="pendente",
            agendado_para__range=(inicio_hoje, fim_hoje)
        ).count()

        # ÚLTIMAS OPORTUNIDADES (para lista rápida)
        context["ultimas_oportunidades"] = oportunidades_qs.order_by("-atualizado_em")[:8]

        # PRÓXIMOS FOLLOW-UPS (inclui atrasados e hoje)
        context["proximos_followups"] = followups_qs.filter(
            status="pendente"
        ).order_by("agendado_para")[:8]

        return context

