from django.urls import path
from . import views

urlpatterns = [
    path('', views.OportunidadeListView.as_view(), name='oportunidade_list'),
    path('nova/', views.OportunidadeCreateView.as_view(), name='oportunidade_create'),
    path('funil/', views.OportunidadeFunnelView.as_view(), name='oportunidade_funnel'),

    # DETALHE COM ABAS
    path('<int:pk>/', views.OportunidadeVisaoGeralView.as_view(), name='oportunidade_detail'),
    path('<int:pk>/editar/', views.OportunidadeUpdateView.as_view(), name='oportunidade_update'),
    path('<int:pk>/mover-etapa/', views.OportunidadeMoverEtapaView.as_view(), name='oportunidade_mover_etapa'),
    path('<int:pk>/converter/', views.OportunidadeConverterClienteView.as_view(), name='oportunidade_converter'),

    # ABAS
    path('<int:pk>/followups/', views.OportunidadeFollowUpsView.as_view(), name='oportunidade_followups'),
    path('<int:pk>/interacoes/', views.OportunidadeInteracoesView.as_view(), name='oportunidade_interacoes'),
    path('<int:pk>/historico/', views.OportunidadeHistoricoView.as_view(), name='oportunidade_historico'),
    path('<int:pk>/resumo-json/', views.OportunidadeResumoJsonView.as_view(), name='oportunidade_resumo_json'),


    path('<int:pk>/followup/criar-json/', views.FollowUpCreateJsonView.as_view(), name='followup_create_json'),
    path('followups/hoje/', views.FollowUpHojeView.as_view(), name='followup_hoje'),
    path('<int:oportunidade_pk>/followup/novo/', views.FollowUpCreateView.as_view(), name='followup_create'),
    path('followup/<int:pk>/concluir/', views.FollowUpConcluirView.as_view(), name='followup_concluir'),
    path('followup/<int:pk>/reagendar/', views.FollowUpReagendarView.as_view(), name='followup_reagendar'),
    path('followup/<int:pk>/cancelar/', views.FollowUpCancelarView.as_view(), name='followup_cancelar'),

    path('<int:pk>/interacao/criar-json/', views.InteracaoCreateJsonView.as_view(), name='interacao_create_json'),
    path('<int:oportunidade_pk>/interacao/nova/', views.InteracaoCreateView.as_view(), name='interacao_create'),
    path('interacao/<int:pk>/editar/', views.InteracaoUpdateView.as_view(), name='interacao_update'),
    path('interacao/<int:pk>/excluir/', views.InteracaoDeleteView.as_view(), name='interacao_delete'),
    
    # MOVER ETAPA
    path('<int:pk>/mover-etapa-json/', views.OportunidadeMoverEtapaJsonView.as_view(), name='oportunidade_mover_etapa_json'),

]