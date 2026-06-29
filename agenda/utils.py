from .models import Consulta, Medico, Usuario
# Funciones de uso general

# Si el usuario es un médico, obtener su especialidad
def get_especialidad_medico(request):
    if request.user.es_medico:
        
        especialidad = request.user.perfil_medico.especialidad
    else:
        
        especialidad = None
        
    return especialidad