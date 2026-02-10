from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.views.generic import (ListView, DetailView, CreateView, UpdateView, DeleteView)
from .models import Cliente, Interacao, HistoricoInteracao
from django.views import View

# PDF
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
# Create your views here.

class ClienteListView(LoginRequiredMixin, ListView):
    model = Cliente
    template_name = 'cliente/cliente_list.html'
    context_object_name = 'clientes'

class ClienteDetailView(LoginRequiredMixin, DetailView):
    model = Cliente
    template_name = 'cliente/cliente_detail.html'
    context_object_name = 'cliente'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        interacoes = self.object.interacoes.select_related('usuario').order_by('-criado_em')
        context['interacoes'] = interacoes

        historicos = (
            HistoricoInteracao.objects
            .filter(interacao__cliente=self.object)
            .select_related('usuario', 'interacao')
            .order_by('-criado_em')
        )
        context['historicos'] = historicos

        return context

class ClienteCreateView(LoginRequiredMixin, CreateView):
    model = Cliente
    fields = ['nome', 'email', 'telefone', 'empresa', 'status']
    template_name = 'cliente/cliente_form.html'
    success_url = reverse_lazy('cliente_list')
    def form_valid(self, form):
        form.instance.usuario = self.request.user
        return super().form_valid(form)

class ClienteUpdateView(LoginRequiredMixin, UpdateView):
    model =Cliente
    fields = ['nome', 'email', 'telefone', 'empresa', 'status']
    template_name = 'cliente/cliente_form.html'
    success_url =  reverse_lazy('cliente_list')

class ClienteDeleteView(LoginRequiredMixin, DeleteView):
    model = Cliente
    template_name = 'cliente/cliente_confirm_delete.html'
    success_url = reverse_lazy('cliente_list')



class InteracoesCreateView(LoginRequiredMixin, CreateView):
    model = Interacao
    fields = ['tipo', 'descricao']
    template_name = 'cliente/interacao_form.html'
    def form_valid(self, form):
        form.instance.cliente = Cliente.objects.get(pk=self.kwargs['pk'])
        form.instance.usuario = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy(
            'cliente_detail',
            kwargs={'pk': self.object.cliente.pk}
        )
    
class InteracaoUpdateView(LoginRequiredMixin, UpdateView):
    model = Interacao
    fields = ['tipo', 'descricao']
    template_name = 'cliente/interacao_form.html'

    def form_valid(self, form):
        interacao = self.get_object()

        # CAPTURA O ESTADO ANTIGO
        descricao_antiga = interacao.descricao

        # SALVA A ALTERAÇÃO
        response = super().form_valid(form)

        # ESTADO NOVO
        descricao_nova = self.object.descricao

        # CRIA O HISTÓRICO
        if descricao_antiga != descricao_nova:
            HistoricoInteracao.objects.create(
                interacao=interacao,
                usuario=self.request.user,
                descricao_antiga=descricao_antiga,
                descricao_nova=descricao_nova
            )

        return response
    
    def get_success_url(self):
        return reverse_lazy('cliente_detail', args=[self.object.cliente.pk])
    
    
class InteracaoDeleteView(LoginRequiredMixin, DeleteView):
    model = Interacao
    template_name = 'cliente/interacao_confirm_delete.html'
    def get_success_url(self):
        return reverse_lazy(
            'cliente_detail',
            kwargs={'pk': self.object.cliente.pk}
        )

class ClienteHistoricoPDFView(LoginRequiredMixin, View):
    def get(self, request, pk):
        cliente = get_object_or_404(Cliente, pk=pk)

        if not request.user.is_staff:
            return HttpResponse("Sem permissão.", status=403)

        historicos = (
            HistoricoInteracao.objects
            .filter(interacao__cliente=cliente)
            .select_related('usuario', 'interacao')
            .order_by('-criado_em')
        )

        if not historicos.exists():
            return HttpResponse("Histórico vazio.", status=404)

        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="historico_cliente_{cliente.pk}.pdf"'

        c = canvas.Canvas(response, pagesize=A4)
        width, height = A4

        x = 2 * cm
        y = height - 2 * cm

        c.setFont("Helvetica-Bold", 14)
        c.drawString(x, y, f"Histórico de Alterações - Cliente: {cliente.nome}")
        y -= 1 * cm

        c.setFont("Helvetica", 10)
        c.drawString(x, y, f"Email: {cliente.email} | Telefone: {cliente.telefone} | Empresa: {cliente.empresa or '-'}")
        y -= 1 * cm

        c.setFont("Helvetica-Bold", 10)
        c.drawString(x, y, "Data")
        c.drawString(x + 4*cm, y, "Usuário")
        c.drawString(x + 9*cm, y, "Antes -> Depois")
        y -= 0.6 * cm

        c.setFont("Helvetica", 9)

        for h in historicos:
            if y < 2 * cm:
                c.showPage()
                y = height - 2 * cm
                c.setFont("Helvetica", 9)

            linha = f"{h.criado_em:%d/%m/%Y %H:%M} | {h.usuario} | {h.descricao_antiga} -> {h.descricao_nova}"
            c.drawString(x, y, linha[:120])
            y -= 0.5 * cm

        c.save()
        return response