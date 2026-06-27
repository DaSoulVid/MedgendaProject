from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import Usuario, Medico, Paciente, Consulta

# Registramos los modelos básicos
admin.site.register(Usuario, UserAdmin)
admin.site.register(Medico)
admin.site.register(Paciente)
admin.site.register(Consulta)