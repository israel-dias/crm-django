from django.db import models
from django.contrib.auth.models import User
from contatos.models import Contato
from django.utils import timezone



class Oportunidade(models.Model):
    STAGE_CHOICES = (
        ('lead', 'Lead'),
        ('contato', 'Contato'),
        ('proposta', 'Proposta'),
        ('ganho', 'Ganho'),
        ('perdido', 'Perdido'),
    )

    STATUS_CHOICES = (
        ('aberta', 'Aberta'),
        ('encerrada', 'Encerrada'),
    )

    contato = models.ForeignKey(
        Contato,
        on_delete=models.PROTECT,
        related_name='oportunidades'
    )

    responsavel = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='oportunidades'
    )

    stage = models.CharField(max_length=20, choices=STAGE_CHOICES, default='lead')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='aberta')

    valor_estimado = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    origem = models.CharField(max_length=50, blank=True, null=True)  # ex: WhatsApp, Site, Indicação
    motivo_perda = models.CharField(max_length=150, blank=True, null=True)

    fechado_em = models.DateTimeField(blank=True, null=True)

    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    def status_followup(self):
        """
        Retorna o status do follow-up:
        atrasado | hoje | futuro | nenhum
        """
        agora = timezone.now()

        proximo = self.followups.filter(status='pendente').order_by('agendado_para').first()

        if not proximo:
            return "nenhum"

        if proximo.agendado_para.date() < agora.date():
            return "atrasado"

        if proximo.agendado_para.date() == agora.date():
            return "hoje"

        return "futuro"
    
    STAGE_ORDER = {
        'lead': 1,
        'contato': 2,
        'proposta': 3,
        'ganho': 4,
        'perdido': 4,
    }

    def can_move_to(self, new_stage: str) -> bool:
        """
        Regra simples:
        - não permite pular mais de 1 etapa (lead->proposta, contato->ganho etc.)
        - permite ir para perdido a partir de qualquer etapa
        - ganho só pode vir de proposta (exemplo comum)
        """
        old = self.stage

        if new_stage == old:
            return True

        if new_stage == 'perdido':
            return True

        if new_stage == 'ganho':
            return old == 'proposta'

        # para as etapas intermediárias, não pular mais de 1
        old_n = self.STAGE_ORDER.get(old, 0)
        new_n = self.STAGE_ORDER.get(new_stage, 0)

        return (new_n - old_n) == 1

    def __str__(self):
        return f'Oportunidade #{self.pk} - {self.contato.nome} - {self.get_stage_display()}'


class InteracaoOportunidade(models.Model):
    TIPOS_CHOICES = (
        ('ligacao', 'Ligação'),
        ('email', 'E-mail'),
        ('reuniao', 'Reunião'),
        ('mensagem', 'Mensagem'),
    )

    oportunidade = models.ForeignKey(
        Oportunidade,
        on_delete=models.CASCADE,
        related_name='interacoes'
    )

    usuario = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='interacoes_oportunidade'
    )

    tipo = models.CharField(max_length=20, choices=TIPOS_CHOICES)
    descricao = models.TextField()

    criado_em = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.oportunidade} - {self.get_tipo_display()} - {self.criado_em:%d/%m/%Y %H:%M}'


class FollowUp(models.Model):
    TIPOS_CHOICES = (
        ('ligacao', 'Ligação'),
        ('email', 'E-mail'),
        ('reuniao', 'Reunião'),
        ('mensagem', 'Mensagem'),
        ('outro', 'Outro'),
    )

    STATUS_CHOICES = (
        ('pendente', 'Pendente'),
        ('concluido', 'Concluído'),
        ('atrasado', 'Atrasado'),
        ('cancelado', 'Cancelado'),
    )

    oportunidade = models.ForeignKey(
        Oportunidade,
        on_delete=models.CASCADE,
        related_name='followups'
    )

    responsavel = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='followups'
    )

    tipo = models.CharField(max_length=20, choices=TIPOS_CHOICES, default='mensagem')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pendente')

    agendado_para = models.DateTimeField()
    notas = models.TextField(blank=True, null=True)

    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'Follow-up {self.get_status_display()} em {self.agendado_para:%d/%m/%Y %H:%M}'


class HistoricoOportunidade(models.Model):
    oportunidade = models.ForeignKey(
        Oportunidade,
        on_delete=models.CASCADE,
        related_name='historico'
    )

    usuario = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True
    )

    # O que mudou (tipo de evento)
    evento = models.CharField(max_length=50)  # ex: "mudanca_stage", "mudanca_responsavel", "encerramento"

    antes = models.TextField(blank=True, null=True)
    depois = models.TextField(blank=True, null=True)

    criado_em = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'Histórico {self.evento} - {self.criado_em:%d/%m/%Y %H:%M}'
