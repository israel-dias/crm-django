from django.db import models
from django.contrib.auth.models import User
from contatos.models import Contato


# Create your models here.
# TABELA DE CLIENTES: nome, email, telefone
class Cliente(models.Model):
    #TABELAS
    nome = models.CharField(max_length=150)
    email = models.EmailField()
    telefone = models.CharField(max_length=20)
    empresa = models.CharField(max_length=150, blank=True, null=True)

    #OPÇÕES
    STATUS_CHOICES = (
        ('ativa', 'Ativa'),
        ('inativa', 'Inativa'),
    )

    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='ativa')
    
    contato = models.OneToOneField(Contato, on_delete=models.PROTECT, related_name='cliente', null=True, blank=True)
    usuario = models.ForeignKey(User, on_delete=models.PROTECT, related_name='clientes')
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    #MOSTRAR OBJETO EM TEXTO
    def __str__(self):
        return self.nome



class Interacao(models.Model):
    
    TIPOS_CHOICES = (
        ('ligacao', 'Ligação'),
        ('email', 'E-mail'),
        ('reuniao', 'Reunião'),
        ('mensagem', 'Mensagem'),
    )

    cliente = models.ForeignKey(Cliente, on_delete=models.CASCADE, related_name='interacoes')
    usuario = models.ForeignKey(User, on_delete=models.PROTECT, related_name= 'interacoes')
    tipo = models.CharField(max_length=20, choices=TIPOS_CHOICES)
    descricao = models.TextField()
    criado_em = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.cliente.nome} - {self.get_tipo_display()}'


class HistoricoInteracao(models.Model):
    interacao = models.ForeignKey(Interacao, on_delete=models.CASCADE, related_name='historico')
    descricao_antiga = models.TextField()
    descricao_nova = models.TextField()
    usuario = models.ForeignKey(User, on_delete=models.SET_NULL, null = True)
    criado_em = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Alteração em {self.criado_em:%d/%m/%Y %H:%M}"
    


