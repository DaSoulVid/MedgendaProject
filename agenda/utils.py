from .models import Consulta, Medico, Usuario
# Funciones de uso general
class BaseFunctions:
    
    # Si el usuario es un médico, obtener su especialidad
    def getEspecialidad_medico(request):
        if request.user.es_medico:

            especialidad = request.user.perfil_medico.especialidad
        else:

            especialidad = None

        return especialidad
    
    def hasFoto_perfil(request):
        if request.user.foto_perfil != None:
            return True
        else:
            return False
        
    