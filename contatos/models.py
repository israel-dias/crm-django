from django.db import models
from django.contrib.auth.models import User

# Create your models here.

class Contato(models.Model):
    nome = models.CharField(max_length=150)
    email = models.EmailField(blank=True, null=True)
    telefone = models.CharField(max_length=20, blank=True, null=True)
    empresa = models.CharField(max_length=150, blank=True, null=True)

    owner = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='contatos'
    )

    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'{self.nome} ({self.empresa or "Pessoa Física"})'

