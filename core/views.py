from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView
from django.utils import timezone
from datetime import timedelta

from oportunidades.models import Oportunidade, FollowUp


class HomeView(LoginRequiredMixin, TemplateView):
    template_name = "core/home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        user = self.request.user
        hoje = timezone.localdate()
        agora = timezone.now()
        proximos_7_dias = hoje + timedelta(days=7)

        # -----------------------------
        # OPORTUNIDADES (métricas)
        # -----------------------------
        qs_op = Oportunidade.objects.filter(usuario=user)

        context["total_oportunidades"] = qs_op.count()

        # Ajuste os nomes abaixo conforme o seu model (status/etapa)
        # Se você usa "status" com choices tipo: aberta/ganha/perdida, isso já funciona.
        context["oportunidades_abertas"] = qs_op.filter(status="aberta").count()
        context["oportunidades_ganhas"] = qs_op.filter(status="ganha").count()
        context["oportunidades_perdidas"] = qs_op.filter(status="perdida").count()

        context["oportunidades_recentes"] = qs_op.order_by("-criado_em")[:5]

        # -----------------------------
        # FOLLOW-UPS (agenda)
        # -----------------------------
        qs_fu = FollowUp.objects.filter(oportunidade__usuario=user)

        # Hoje (qualquer followup cuja data seja hoje)
        context["followups_hoje"] = qs_fu.filter(agendado_para__date=hoje).order_by("agendado_para")[:8]
        context["qtd_followups_hoje"] = qs_fu.filter(agendado_para__date=hoje).count()

        # Atrasados: agendado no passado e ainda pendente
        context["qtd_followups_atrasados"] = qs_fu.filter(
            agendado_para__lt=agora,
            status="pendente"
        ).count()

        # Próximos 7 dias (pendentes)
        context["qtd_followups_7dias"] = qs_fu.filter(
            agendado_para__date__gt=hoje,
            agendado_para__date__lte=proximos_7_dias,
            status="pendente"
        ).count()

        return context
