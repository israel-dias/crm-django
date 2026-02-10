from django.urls import path
from .views import (ClienteListView, ClienteDetailView, ClienteCreateView, ClienteUpdateView, ClienteDeleteView, InteracoesCreateView, InteracaoUpdateView, InteracaoDeleteView, ClienteHistoricoPDFView)

urlpatterns = [
    path('', ClienteListView.as_view(), name='cliente_list'),
    path('novo', ClienteCreateView.as_view(), name= 'cliente_create'),
    path('<int:pk>/', ClienteDetailView.as_view(), name= 'cliente_detail'),
    path('<int:pk>/editar/', ClienteUpdateView.as_view(), name= 'cliente_update'),
    path('<int:pk>/excluir/', ClienteDeleteView.as_view(), name= 'cliente_delete'),

    path('<int:pk>/interacao/nova/', InteracoesCreateView.as_view(), name= 'interacao_create'),
    path('interacao/<int:pk>/editar/', InteracaoUpdateView.as_view(), name='interacao_update'),
    path('interacao/<int:pk>/excluir/', InteracaoDeleteView.as_view(), name='interacao_delete'),
    path('<int:pk>/historico/pdf/', ClienteHistoricoPDFView.as_view(), name='cliente_historico_pdf'),
]
