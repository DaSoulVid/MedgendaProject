from django.urls import path
from django.contrib.auth.views import LoginView
from django.conf import settings
from django.conf.urls.static import static
from agenda import admin

from . import views

urlpatterns = [
    	path('', views.index, name='index'),
	path('dashboard/', views.dashboard, name='dashboard'),
	path('calendario/', views.calendario, name='calendario'),
	path('pacientes/', views.pacientes, name='pacientes'),
	path('login/', LoginView.as_view(template_name='login/login.html'), name='login'),
    ]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)