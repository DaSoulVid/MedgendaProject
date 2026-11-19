from django.db import models
from django.contrib.auth.models import AbstractUser
# Create your models here.

# 1. MODELO USUARIO (Extendiendo el sistema de Django)
class Usuario(AbstractUser):
    # AbstractUser ya incluye: username, password, email, first_name, last_name
    
    # Campo para la foto de perfil del usuario
    foto_perfil = models.ImageField(upload_to='', blank=True, null=True)

    # Flags para saber qué tipo de usuario es
    es_medico = models.BooleanField(default=False)
    es_paciente = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.username})"

# 2. MODELO MEDICO
class Medico(models.Model):
    #Un médico es exactamente un usuario del sistema.
    usuario = models.OneToOneField(Usuario, on_delete=models.CASCADE, related_name='perfil_medico')
    especialidad = models.CharField(max_length=40, default='General')
    
    def __str__(self):
        return f"Dr/a. {self.usuario.first_name} {self.usuario.last_name} - {self.especialidad}"

# 3. MODELO PACIENTE
class Paciente(models.Model):
    # TODO: Cuando los pacientes puedan iniciar sesión, descomentar esta linea:
    # usuario = models.OneToOneField(Usuario, on_delete=models.SET_NULL, null=True, blank=True)

    rut = models.CharField(primary_key=True, max_length=10)
    dv = models.CharField(max_length=1)
    nombre = models.CharField(max_length=25)
    apPaterno = models.CharField(max_length=30)
    apMaterno = models.CharField(max_length=30)
    fecha_nacimiento = models.DateField()
    telefono = models.CharField(max_length=25, blank=True, null=True)

    def __str__(self):
        return f"{self.nombre} {self.apPaterno}, {self.rut}-{self.dv}"
    
    def getNombre_completo(self):
        return f"{self.nombre} {self.apPaterno} {self.apMaterno}"

    ## Funcion para obtener la edad del paciente en meses segun la fecha entregada.
    def getEdad_en_meses(self, on_date):
        if on_date < self.fecha_nacimiento:
            return 0

        years = on_date.year - self.fecha_nacimiento.year
        months = on_date.month - self.fecha_nacimiento.month
        days = on_date.day - self.fecha_nacimiento.day

        total_months = years * 12 + months
        if days < 0:
            total_months -= 1
        return total_months

    def get_age_display(self, on_date):
        if on_date < self.fecha_nacimiento:
            return '0 días'

        total_months = self.getEdad_en_meses(on_date)
        if total_months >= 1:
            return f"{total_months} mes" if total_months == 1 else f"{total_months} meses"

        days = (on_date - self.fecha_nacimiento).days
        if days < 0:
            days = 0
        return f"{days} día" if days == 1 else f"{days} días"

    def getRun(self):
        return f"{self.rut}-{self.dv}"

# 4. MODELO CONSULTA
class Consulta(models.Model):
    
    id_consulta = models.AutoField(primary_key=True)
    
    paciente = models.ForeignKey(Paciente, on_delete=models.CASCADE, related_name='consultas_paciente')
    medico = models.ForeignKey(Medico, on_delete=models.CASCADE, related_name='consultas_medico')
    
    fecha = models.DateField()
    hora = models.TimeField() # Hora de inicio 
    
    # Opciones de estado
    DETALLE = [
        ('PROGRAMADA', 'Programada'),
        ('REALIZADA', 'Realizada'),
        ('NO_ASISTIO', 'No Asistió'),
        ('CANCELADA', 'Cancelada'),
        ('NO_LLAMAR', 'No Llamar'),
    ]

    estado = models.CharField(max_length=15, choices=DETALLE, default='PROGRAMADA')
    motivo = models.CharField(max_length=100, blank=True, null=True) # Ej: "Control de rutina"

    class Meta:
        unique_together = ('medico', 'fecha', 'hora')
        indexes = [
            models.Index(fields=['medico', 'paciente', 'fecha', 'hora'], name='cons_med_pac_fecha_hr_idx'),
        ]

    def __str__(self):
        return f"Cita: {self.paciente.nombre} con {self.medico} | {self.fecha} {self.hora}"