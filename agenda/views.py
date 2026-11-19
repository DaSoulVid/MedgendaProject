from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth.views import LoginView
from django.core.paginator import Paginator
from django.db.models import Q, Exists, OuterRef, Subquery
from django.http import HttpResponse
from django.shortcuts import render, redirect
from django.urls import reverse
from datetime import datetime, date, timedelta
from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, Side
from .models import Consulta, Medico, Usuario, Paciente
from .forms import ConsultaForm, PacienteForm, PacienteEditForm, ConsultaEditForm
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

# Vista Dashboard
@login_required
def dashboard(request):
    fecha_hoy = date.today()
    hora_actual = datetime.now().time()
    consultas_hoy = Consulta.objects.filter(medico=request.user.perfil_medico, fecha=fecha_hoy)
    consultas_restantes = consultas_hoy.filter(hora__gte=hora_actual).order_by('hora')
    nro_consultas_hoy = consultas_hoy.count()

    pacientes_medico = Paciente.objects.filter(consultas_paciente__medico=request.user.perfil_medico).distinct()
    nro_pacientes = pacientes_medico.count()

    context = {
        'user': request,
        'consultas': consultas_hoy,
        'consultas_restantes': consultas_restantes,
        'nro_consultas': nro_consultas_hoy,
        'nro_pacientes': nro_pacientes,
        'especialidad': base_f.getEspecialidad_medico(request),
        'tiene_foto_perfil': base_f.hasFoto_perfil(request),
        }
    return render(request, 'agenda/dashboard.html', context)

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

	# Obtencion de los intervalos para la fecha seleccionada
    intervalos = base_f.get_intervals_for_day(fecha_actual)

    # 2. Obtener las consultas reales de la base de datos para ese día
    consultas_del_dia = Consulta.objects.filter(medico=request.user.perfil_medico, fecha=fecha_actual)
    # Creacion de un diccionario {hora: consulta} para buscar rápido en O(1)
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


@login_required
def descargar_consultas_excel(request):
    fecha_str = request.GET.get('fecha', datetime.today().strftime('%Y-%m-%d'))
    try:
        fecha_seleccionada = datetime.strptime(fecha_str, '%Y-%m-%d').date()
    except ValueError:
        fecha_seleccionada = date.today()

    consultas = Consulta.objects.filter(
        medico=request.user.perfil_medico,
        fecha=fecha_seleccionada,
    ).select_related('paciente').order_by('hora')

    libro = Workbook()
    hoja = libro.active
    hoja.title = 'Consultas'
    ## TODO: Cambiar el texto del titulo a nombre completo del medico apenas se registre otro medico en la base de datos.
    titulo = "Dra. Lina Sanchez " + fecha_seleccionada.strftime('%d/%m/%Y')
    hoja.merge_cells('A1:B1')
    hoja['A1'] = titulo
    hoja.append([])
    hoja.append(['Hora', 'Nombre Paciente'])

    for consulta in consultas:
        hoja.append([
            consulta.hora.strftime('%H:%M'),
            consulta.paciente.getNombre_completo().upper(),
        ])

    borde_negro = Side(style='thin', color='000000')
    borde_celda = Border(
        left=borde_negro,
        right=borde_negro,
        top=borde_negro,
        bottom=borde_negro,
    )
    titulo_style = hoja['A1']
    titulo_style.font = Font(bold=True)
    titulo_style.alignment = Alignment(horizontal='center', vertical='center')
    encabezados = hoja[3]
    for celda in encabezados:
        celda.font = Font(bold=True)
        celda.alignment = Alignment(horizontal='center', vertical='center')

    for fila in hoja.iter_rows(min_row=1, max_row=hoja.max_row, min_col=1, max_col=2):
        for celda in fila:
            if celda.row != 2:
                celda.border = borde_celda

    hoja.column_dimensions['A'].width = 12
    hoja.column_dimensions['B'].width = 32

    archivo = BytesIO()
    libro.save(archivo)
    archivo.seek(0)
    response = HttpResponse(
        archivo.getvalue(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )
    response['Content-Disposition'] = (
        f'attachment; filename="consultas_{fecha_seleccionada.strftime("%Y-%m-%d")}.xlsx"'
    )
    return response

# Vista para crear consulta desde calendario
@login_required
def crear_consulta(request):
    fecha = request.GET.get('fecha') or request.POST.get('fecha')
    hora = request.GET.get('hora') or request.POST.get('hora')

    if not fecha or not hora:
        return render(request, 'agenda/calendario.html', {
            'error_message': 'Fecha y hora de la consulta son obligatorias.'
        })

    if request.method == 'POST':
        form = ConsultaForm(request.POST)
        if form.is_valid():
            if Consulta.objects.filter(medico=request.user.perfil_medico, fecha=fecha, hora=hora).exists():
                messages.error(request, 'El horario seleccionado ya está ocupado.')
                return redirect(f"{reverse('calendario')}?fecha={fecha}")

            consulta = form.save(commit=False)
            consulta.medico = request.user.perfil_medico
            consulta.fecha = fecha
            consulta.hora = hora
            consulta.save()
            messages.success(request, 'Consulta agendada correctamente.')
            return redirect(f"{reverse('calendario')}?fecha={fecha}")
    else:
        initial = {}
        paciente_id = request.GET.get('paciente')
        if paciente_id:
            initial['paciente'] = paciente_id
        form = ConsultaForm(initial=initial)

    return render(request, 'agenda/consulta_form.html', {
        'form': form,
        'fecha': fecha,
        'hora': hora,
        'editar': False,
        'especialidad': base_f.getEspecialidad_medico(request),
        'tiene_foto_perfil': base_f.hasFoto_perfil(request)
    })

# Vista para crear un paciente nuevo
@login_required
def crear_paciente(request):
    fecha = request.GET.get('fecha') or request.POST.get('fecha')
    hora = request.GET.get('hora') or request.POST.get('hora')
    next_url = request.GET.get('next') or request.POST.get('next')

    if request.method == 'POST':
        form = PacienteForm(request.POST)
        if form.is_valid():
            paciente = form.save()
            messages.success(request, 'Paciente agregado correctamente.')
            if fecha and hora:
                params = [f"fecha={fecha}", f"hora={hora}", f"paciente={paciente.pk}"]
                query_string = '?' + '&'.join(params)
                return redirect(f"{reverse('crear_consulta')}{query_string}")
            if next_url:
                return redirect(next_url)
            return redirect('pacientes')
    else:
        form = PacienteForm()

    previous_url = next_url or request.META.get('HTTP_REFERER')
    if not previous_url:
        previous_url = f"{reverse('calendario')}?fecha={fecha}" if fecha else reverse('calendario')

    context = {
        'form': form,
        'fecha': fecha,
        'hora': hora,
        'editar': False,
        'previous_url': previous_url,
        'next_url': next_url,
        'especialidad': base_f.getEspecialidad_medico(request),
        'tiene_foto_perfil': base_f.hasFoto_perfil(request)
    }

    return render(request, 'agenda/paciente_form.html', context)


@login_required
def editar_paciente(request, paciente_id):
    medico = request.user.perfil_medico
    paciente = Paciente.objects.filter(
        pk=paciente_id,
        consultas_paciente__medico=medico,
    ).distinct().first()
    if not paciente:
        messages.error(request, 'Paciente no encontrado o sin permisos.')
        return redirect('pacientes')

    if request.method == 'POST':
        form = PacienteEditForm(request.POST, instance=paciente)
        if form.is_valid():
            form.save()
            messages.success(request, 'Paciente actualizado correctamente.')
            return redirect('pacientes')
    else:
        form = PacienteEditForm(instance=paciente)

    return render(request, 'agenda/paciente_form.html', {
        'form': form,
        'editar': True,
        'previous_url': reverse('pacientes'),
        'especialidad': base_f.getEspecialidad_medico(request),
        'tiene_foto_perfil': base_f.hasFoto_perfil(request),
    })



# Vista Listado de pacientes
@login_required
def pacientes(request):
    medico = request.user.perfil_medico
    busqueda = request.GET.get('q', '').strip()
    filtro_proxima = request.GET.get('proxima', '').strip()
    hoy = date.today()
    hora_actual = datetime.now().time()

    consultas_medico = Consulta.objects.filter(
        medico=medico,
        paciente_id=OuterRef('pk'),
    )
    consultas_anteriores = consultas_medico.filter(
        Q(fecha__lt=hoy) | Q(fecha=hoy, hora__lte=hora_actual)
    ).order_by('-fecha', '-hora')
    consultas_futuras = consultas_medico.filter(
        Q(fecha__gt=hoy) | Q(fecha=hoy, hora__gt=hora_actual)
    ).order_by('fecha', 'hora')

    pacientes_medico = Paciente.objects.annotate(
        tiene_consultas=Exists(consultas_medico),
        tiene_proxima=Exists(consultas_futuras),
        ultima_consulta_fecha=Subquery(consultas_anteriores.values('fecha')[:1]),
        ultima_consulta_hora=Subquery(consultas_anteriores.values('hora')[:1]),
        siguiente_consulta_fecha=Subquery(consultas_futuras.values('fecha')[:1]),
        siguiente_consulta_hora=Subquery(consultas_futuras.values('hora')[:1]),
    ).filter(
        tiene_consultas=True,
    ).order_by('apPaterno', 'apMaterno', 'nombre', 'rut')

    if busqueda:
        criterios = Q()
        for termino in busqueda.split():
            criterios &= (
                Q(nombre__icontains=termino)
                | Q(apPaterno__icontains=termino)
                | Q(apMaterno__icontains=termino)
                | Q(rut__icontains=termino)
                | Q(dv__icontains=termino)
            )
        run_normalizado = busqueda.replace('.', '').replace(' ', '').upper()
        if '-' in run_normalizado:
            run, dv = run_normalizado.rsplit('-', 1)
            criterios |= Q(rut__icontains=run, dv__iexact=dv)
        elif len(run_normalizado) >= 8 and run_normalizado[:-1].isdigit():
            criterios |= Q(rut__icontains=run_normalizado[:-1], dv__iexact=run_normalizado[-1])
        pacientes_medico = pacientes_medico.filter(criterios)

    if filtro_proxima == 'si':
        pacientes_medico = pacientes_medico.filter(tiene_proxima=True)
    elif filtro_proxima == 'no':
        pacientes_medico = pacientes_medico.filter(tiene_proxima=False)

    page_obj = Paginator(pacientes_medico, 25).get_page(request.GET.get('page'))
    pacientes = [
        {
            'id': paciente.pk,
            'nombre_completo': paciente.getNombre_completo(),
            'run': paciente.getRun(),
            'edad': paciente.get_age_display(hoy),
            'telefono': paciente.telefono or '-',
            'ultima_consulta_fecha': paciente.ultima_consulta_fecha,
            'ultima_consulta_hora': paciente.ultima_consulta_hora,
            'siguiente_consulta_fecha': paciente.siguiente_consulta_fecha,
            'siguiente_consulta_hora': paciente.siguiente_consulta_hora,
        }
        for paciente in page_obj
    ]
    pagination_params = request.GET.copy()
    pagination_params.pop('page', None)

    template = 'agenda/pacientes.html'
    context = {
        'pacientes': pacientes,
        'page_obj': page_obj,
        'pagination_query': pagination_params.urlencode(),
        'busqueda': busqueda,
        'filtro_proxima': filtro_proxima,
        'especialidad': base_f.getEspecialidad_medico(request),
        'tiene_foto_perfil': base_f.hasFoto_perfil(request)
        }
    return render(request, template, context)

@login_required
def editar_consulta(request, consulta_id):
    consulta = Consulta.objects.filter(pk=consulta_id, medico=request.user.perfil_medico).first()
    if not consulta:
        messages.error(request, 'Consulta no encontrada o sin permisos.')
        return redirect('calendario')

    if request.method == 'POST':
        form = ConsultaEditForm(
            request.POST,
            instance=consulta,
            fecha_seleccionada=request.POST.get('fecha') or consulta.fecha,
        )
        if form.is_valid():
            nueva_fecha = form.cleaned_data['fecha']
            nueva_hora = form.cleaned_data['hora']
            conflict = Consulta.objects.filter(
                medico=request.user.perfil_medico,
                fecha=nueva_fecha,
                hora=nueva_hora
            ).exclude(pk=consulta.pk)
            if conflict.exists():
                messages.error(request, 'El horario seleccionado ya está ocupado.')
            else:
                form.save()
                messages.success(request, 'Consulta actualizada correctamente.')
                return redirect(f"{reverse('calendario')}?fecha={nueva_fecha}")
    else:
        datos_iniciales = {
            'fecha': consulta.fecha.strftime('%Y-%m-%d'),
            'hora': consulta.hora.strftime('%H:%M'),
            'estado': consulta.estado,
            'motivo': consulta.motivo,
        }
        form = ConsultaEditForm(
            instance=consulta,
            initial=datos_iniciales,
            fecha_seleccionada=consulta.fecha,
        )

    return render(request, 'agenda/consulta_form.html', {
        'form': form,
        'fecha': consulta.fecha,
        'hora': consulta.hora.strftime('%H:%M'),
        'editar': True,
        'consulta': consulta,
        'especialidad': base_f.getEspecialidad_medico(request),
        'tiene_foto_perfil': base_f.hasFoto_perfil(request)
    })


@login_required
def eliminar_consulta(request, consulta_id):
    consulta = Consulta.objects.filter(pk=consulta_id, medico=request.user.perfil_medico).first()
    if not consulta:
        messages.error(request, 'Consulta no encontrada o sin permisos.')
        return redirect('calendario')

    if request.method == 'POST':
        fecha = consulta.fecha
        consulta.delete()
        messages.success(request, 'Consulta eliminada correctamente.')
        return redirect(f"{reverse('calendario')}?fecha={fecha}")

    messages.error(request, 'Solicitud de eliminación inválida.')
    return redirect('calendario')


@login_required
def marcar_consulta_realizada(request, consulta_id):
    consulta = Consulta.objects.filter(pk=consulta_id, medico=request.user.perfil_medico).first()
    if not consulta:
        messages.error(request, 'Consulta no encontrada o sin permisos.')
        return redirect('calendario')

    if request.method == 'POST' and consulta.estado == 'PROGRAMADA':
        consulta.estado = 'REALIZADA'
        consulta.save(update_fields=['estado'])
        messages.success(request, 'Consulta marcada como realizada.')
        return redirect(f"{reverse('calendario')}?fecha={consulta.fecha}")

    messages.error(request, 'La consulta no se puede marcar como realizada.')
    return redirect(f"{reverse('calendario')}?fecha={consulta.fecha}")


def base_sidebar(request):

    return render(request, 'agenda/base_sidebar.html')

def base_header(request):

    return render(request, 'agenda/base_header.html')