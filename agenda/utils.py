from datetime import datetime, time, timedelta
from .models import Consulta, Medico, Usuario
# Funciones de uso general
class BaseFunctions:
    """
    Funciones de uso general para la aplicación.
    """
    
    # Si el usuario es un médico, obtener su especialidad
    def getEspecialidad_medico(request):
        if request.user.es_medico:

            especialidad = request.user.perfil_medico.especialidad
        else:

            especialidad = None

        return especialidad

    # Verifica si el usuario tiene una foto de perfil
    def hasFoto_perfil(request):
        foto = getattr(request.user, 'foto_perfil', None)
        if not foto:
            return False
        return bool(getattr(foto, 'name', None))
        
    def get_intervals_for_day(fecha_actual):
        """
        Genera una lista de intervalos para un día específico.
        """

        inicio_jornada_1 = datetime.combine(fecha_actual, time(9, 0))
        fin_jornada_1 = datetime.combine(fecha_actual, time(16, 0))
        intervalos = []
        hora_actual = inicio_jornada_1

        while hora_actual <= fin_jornada_1:
            intervalos.append(hora_actual.time())
            hora_actual += timedelta(minutes=15)

        hora_actual = datetime.combine(fecha_actual, time(16, 30))
        fin_jornada_2 = datetime.combine(fecha_actual, time(19, 0))
        while hora_actual <= fin_jornada_2:
            intervalos.append(hora_actual.time())
            hora_actual += timedelta(minutes=30)

        return intervalos