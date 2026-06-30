from django.urls import path, re_path
from django.views.static import serve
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

# This serves media files in production via Django/WhiteNoise safely
if not settings.DEBUG:
    urlpatterns += [
        re_path(r'^media/(?P<path>.*)$', serve, {'document_root': settings.MEDIA_ROOT}),
    ]
else:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)