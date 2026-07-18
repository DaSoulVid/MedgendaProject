from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from datetime import datetime, timedelta
from django.shortcuts import render
from .models import Consulta, Medico, Usuario
from .utils import BaseFunctions as base_f


class MedicoLoginView(LoginView):
    def form_valid(self, form):
        user = form.get_user()
        # Verificar si el usuario es un médico antes de permitir el inicio de sesión
        if not getattr(user, 'es_medico', False):
            messages.error(self.request, 'Solo los médicos pueden acceder.')
            return self.form_invalid(form)
        return super().form_valid(form)

# Pagina inicial usada solo para testing
@login_required
def index(request):
    template = 'agenda/index.html'

    context = {
        'user': request,
        'especialidad': base_f.getEspecialidad_medico(request),
        'tiene_foto_perfil': base_f.hasFoto_perfil(request),
        'nombre_usuario': request.user.get_full_name(),
        }
    return render(request, template, context)

# Vista Calendario
@login_required
def calendario(request):
    # Si el usuario es un administrador pero no un médico, podría dar otro error.
    # Verificando que realmente tenga el perfil de médico:
    if not hasattr(request.user, 'perfil_medico'):
        return render(request, 'login/login.html', {'error_message': 'No tienes permisos para acceder a esta página.'})
    
    # Obtener la fecha seleccionada (por defecto hoy)
    fecha_str = request.GET.get('fecha', datetime.today().strftime('%Y-%m-%d'))
    fecha_actual = datetime.strptime(fecha_str, '%Y-%m-%d').date()

    # 1. Generar todos los intervalos de 15 minutos (09:00 a 14:15)
    hora_inicio = datetime.combine(fecha_actual, datetime.min.time()).replace(hour=9, minute=0)
    hora_fin = datetime.combine(fecha_actual, datetime.min.time()).replace(hour=14, minute=15)

	# Obtencion de los intervalos de 15 minutos
    intervalos = []
    hora_aux = hora_inicio
    while hora_aux < hora_fin:
        intervalos.append(hora_aux.time())
        hora_aux += timedelta(minutes=15)

    # 2. Obtener las consultas reales de la base de datos para ese día
    consultas_del_dia = Consulta.objects.filter(medico=request.user.perfil_medico, fecha=fecha_actual)
    # Creamos un diccionario {hora: consulta} para buscar rápido en O(1)
    consultas_dict = {c.hora: c for c in consultas_del_dia}

    # 3. Construir la matriz final para el template
    agenda_slots = []
    for hora in intervalos:
        consulta = consultas_dict.get(hora)
        agenda_slots.append({
            'hora': hora.strftime('%H:%M'),
            'consulta': consulta,  # Será None si el slot está vacío
            'edad': consulta.paciente.get_age_display(fecha_actual) if consulta else None,
        })

    context = {
        'agenda_slots': agenda_slots,
        'fecha_actual': fecha_actual,
        'fecha_siguiente': (fecha_actual + timedelta(days=1)).strftime('%Y-%m-%d'),
        'fecha_anterior': (fecha_actual - timedelta(days=1)).strftime('%Y-%m-%d'),
        'especialidad': base_f.getEspecialidad_medico(request),
        'tiene_foto_perfil': base_f.hasFoto_perfil(request)
    }
    return render(request, 'agenda/calendario.html', context)

# Vista Dashboard
@login_required
def dashboard(request):
    template = 'agenda/dashboard.html'

    context = {
        'user': request,
        'especialidad': base_f.getEspecialidad_medico(request),
        'tiene_foto_perfil': base_f.hasFoto_perfil(request)
        }
    return render(request, template, context)

# Vista Listado de pacientes
@login_required
def pacientes(request):
    template = 'agenda/pacientes.html'
    context = {
        'user': request,
        'especialidad': base_f.getEspecialidad_medico(request),
        'tiene_foto_perfil': base_f.hasFoto_perfil(request)
        }
    return render(request, template, context)

def base_sidebar(request):
    template = 'agenda/base_sidebar.html'
    return render(request, template)

def base_header(request):
    template = 'agenda/base_header.html'
    return render(request, template)