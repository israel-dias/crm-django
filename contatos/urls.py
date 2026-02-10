from django.urls import path
from . import views

urlpatterns = [
    path('', views.ContatoListView.as_view(), name='contato_list'),
    path('novo/', views.ContatoCreateView.as_view(), name='contato_create'),
    path('<int:pk>/', views.ContatoDetailView.as_view(), name='contato_detail'),
    path('<int:pk>/editar/', views.ContatoUpdateView.as_view(), name='contato_update'),
]
