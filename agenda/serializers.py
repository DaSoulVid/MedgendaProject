from rest_framework import serializers
from .models import Medico

class MedicoSerializer(serializers.ModelSerializer):
    
    class Meta:
        model = Medico
        fields = ['id_medico', 'email', 'password', 'nombre', 'apPaterno', 'especialidad']
        extra_kwargs = {'password': {'write_only': True}}
