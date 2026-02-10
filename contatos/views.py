from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.views.generic import ListView, DetailView, CreateView, UpdateView

from .models import Contato


class ContatoListView(LoginRequiredMixin, ListView):
    model = Contato
    template_name = 'contatos/contato_list.html'
    context_object_name = 'contatos'
    # Quais registros eu vou listar
    def get_queryset(self):
        qs = super().get_queryset()

        # Admin vê tudo; usuário comum vê só os contatos dele
        if self.request.user.is_staff:
            return qs.order_by('-criado_em')

        return qs.filter(owner=self.request.user).order_by('-criado_em')


class ContatoDetailView(LoginRequiredMixin, DetailView):
    model = Contato
    template_name = 'contatos/contato_detail.html'
    context_object_name = 'contato'

    def get_queryset(self):
        qs = super().get_queryset()

        if self.request.user.is_staff:
            return qs

        return qs.filter(owner=self.request.user)


class ContatoCreateView(LoginRequiredMixin, CreateView):
    model = Contato
    fields = ['nome', 'email', 'telefone', 'empresa']
    template_name = 'contatos/contato_form.html'
    success_url = reverse_lazy('contato_list')

    def form_valid(self, form):
        # define o dono do contato automaticamente como o usuário logado
        form.instance.owner = self.request.user
        return super().form_valid(form)


class ContatoUpdateView(LoginRequiredMixin, UpdateView):
    model = Contato
    fields = ['nome', 'email', 'telefone', 'empresa']
    template_name = 'contatos/contato_form.html'
    success_url = reverse_lazy('contato_list')

    def get_queryset(self):
        qs = super().get_queryset()

        if self.request.user.is_staff:
            return qs

        return qs.filter(owner=self.request.user)

# Create your views here.
