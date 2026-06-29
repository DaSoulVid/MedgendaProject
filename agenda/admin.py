from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import Usuario, Medico, Paciente, Consulta

# Registramos los modelos básicos
class CustomUserAdmin(UserAdmin):
    # 1. Esto hace que las opciones aparezcan al EDITAR un usuario en la tabla
    fieldsets = UserAdmin.fieldsets + (('Información de Rol', 
                                        {'fields': ('es_medico', 
                                                    'es_paciente')}),
                                        ('Otros detalles',
                                        {'fields': ('foto_perfil',)}),)
    
    # 2. Esto hace que las opciones aparezcan al CREAR un nuevo usuario en la tabla
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Información de Rol', {
            'classes': ('wide',),
            'fields': ('es_medico', 'es_paciente'),
        }),
        ('Otros detalles', {
            'classes': ('wide',),
            'fields': ('foto_perfil',),
        }),
    )

# Aquí le decimos a Django que aplique este diseño a tu tabla Usuario de models.py
admin.site.register(Usuario, CustomUserAdmin)
admin.site.register(Medico)
admin.site.register(Paciente)
admin.site.register(Consulta)
