from django.urls import path, re_path
from django.views.static import serve
from django.conf import settings
from django.conf.urls.static import static
from agenda import admin

from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('calendario/', views.calendario, name='calendario'),
    path('calendario/agendar/', views.crear_consulta, name='crear_consulta'),
    path('calendario/consulta/<int:consulta_id>/editar/', views.editar_consulta, name='editar_consulta'),
    path('calendario/consulta/<int:consulta_id>/eliminar/', views.eliminar_consulta, name='eliminar_consulta'),
    path('calendario/nuevo-paciente/', views.crear_paciente, name='crear_paciente'),
    path('pacientes/', views.pacientes, name='pacientes'),
    path('login/', views.MedicoLoginView.as_view(template_name='login/login.html'), name='login'),
]
if not settings.DEBUG:
    urlpatterns += [
        re_path(r'^media/(?P<path>.*)$', serve, {'document_root': settings.MEDIA_ROOT}),
    ]
else:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)