from django import forms
from .models import FollowUp


class FollowUpForm(forms.ModelForm):
    class Meta:
        model = FollowUp
        fields = ['tipo', 'agendado_para', 'notas']
        widgets = {
            # Deixa o campo intuitivo com seletor de data e hora do navegador
            'agendado_para': forms.DateTimeInput(
                attrs={
                    'type': 'datetime-local',
                    'class': 'form-control',
                }
            ),
            'tipo': forms.Select(attrs={'class': 'form-select'}),
            'notas': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Texto de ajuda (aparece embaixo do campo)
        self.fields['agendado_para'].help_text = "Escolha data e hora (ex.: 24/01/2026 às 16:00)."

        # Mensagem de erro mais profissional
        self.fields['agendado_para'].error_messages = {
            'invalid': 'Informe uma data e hora válidas.',
            'required': 'Este campo é obrigatório.'
        }
