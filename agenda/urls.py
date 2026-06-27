from django.urls import path
from django.contrib.auth.views import LoginView
from agenda import admin

from . import views

urlpatterns = [
    path('', views.index, name='index'),
	path('dashboard/', views.dashboard, name='dashboard'),
	path('calendario/', views.calendario, name='calendario'),
	path('pacientes/', views.pacientes, name='pacientes'),
	path('login/', LoginView.as_view(template_name='login/login.html'), name='login'),
    ]