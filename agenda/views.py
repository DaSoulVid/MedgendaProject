from django.contrib.auth.decorators import login_required
from datetime import datetime, timedelta
from django.shortcuts import render
from .models import Consulta, Medico, Usuario
from agenda import utils

# Pagina inicial usada solo para testing
@login_required
def index(request):
    template = 'agenda/index.html'

    context = {
        'user': request,
        'especialidad': utils.get_especialidad_medico(request)
        }
    return render(request, template, context)

# Vista Calendario para el medico
@login_required
def calendario(request):
    # Si el usuario es un administrador pero no un médico, podría dar otro error.
    # Verificando que realmente tenga el perfil de médico:
    if not hasattr(request.user, 'perfil_medico'):
        return render(request, 'error.html', {'mensaje': 'Tu usuario no tiene un perfil médico asignado.'})
    
    # Obtener la fecha seleccionada (por defecto hoy)
    fecha_str = request.GET.get('fecha', datetime.today().strftime('%Y-%m-%d'))
    fecha_actual = datetime.strptime(fecha_str, '%Y-%m-%d').date()

    # 1. Generar todos los intervalos de 15 minutos (09:00 a 14:00)
    hora_inicio = datetime.combine(fecha_actual, datetime.min.time()).replace(hour=9, minute=0)
    hora_fin = datetime.combine(fecha_actual, datetime.min.time()).replace(hour=14, minute=0)

	# Obtencion de los intervalos de 15 minutos
    intervalos = []
    hora_aux = hora_inicio
    while hora_aux < hora_fin:
        intervalos.append(hora_aux.time())
        hora_aux += timedelta(minutes=15)

    # 2. Obtener las consultas reales de la base de datos para ese día
    consultas_del_dia = Consulta.objects.filter(medico=request.user.perfil_medico, fecha=fecha_actual)
    # Creamos un diccionario {hora: consulta} para buscar rápido en O(1)
    consultas_dict = {c.hora_inicio: c for c in consultas_del_dia}

    # 3. Construir la matriz final para el template
    agenda_slots = []
    for hora in intervalos:
        agenda_slots.append({
            'hora': hora.strftime('%H:%M'),
            'consulta': consultas_dict.get(hora)  # Será None si el slot está vacío
        })

    context = {
        'agenda_slots': agenda_slots,
        'fecha_actual': fecha_actual,
        'fecha_siguiente': (fecha_actual + timedelta(days=1)).strftime('%Y-%m-%d'),
        'fecha_anterior': (fecha_actual - timedelta(days=1)).strftime('%Y-%m-%d'),
        'especialidad': utils.get_especialidad_medico(request)
    }
    return render(request, 'agenda/calendario.html', context)

@login_required
def dashboard(request):
    template = 'agenda/dashboard.html'

    context = {
        'user': request,
        'especialidad': utils.get_especialidad_medico(request)
        }
    return render(request, template, context)


def base_sidebar(request):
    template = 'agenda/base_sidebar.html'
    return render(request, template)

@login_required
def pacientes(request):
    template = 'agenda/pacientes.html'
    return render(request, template)