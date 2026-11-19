from datetime import date, datetime
from django import forms
from .models import Consulta, Paciente
from .utils import BaseFunctions as base_f

# Estilo de formulario base compartido por casi todos los campos.
# Se usa para evitar repetir la misma 'class' en cada widget.
BASE_WIDGET_ATTRS = {
    'class': 'w-full rounded-xl border border-AlabasterGrey px-4 py-3 focus:ring-2 focus:ring-StormyTeal focus:border-StormyTeal outline-none text-YaleBlue bg-AlabasterGrey/10'
}

# Construye los atributos de un widget a partir del estilo base.
# Permite agregar o sobrescribir valores usando el diccionario 'extra'.
def build_widget_attrs(extra=None):
    attrs = dict(BASE_WIDGET_ATTRS)
    if extra:
        attrs.update(extra)
    return attrs

class ConsultaForm(forms.ModelForm):
    paciente = forms.ModelChoiceField(
        queryset=Paciente.objects.all(),
        label='Paciente',
        widget=forms.Select(attrs=build_widget_attrs())
    )
    motivo = forms.CharField(
        required=False,
        label='Motivo de Consulta',
        widget=forms.Textarea(attrs=build_widget_attrs({
            'rows': 4,
            'placeholder': 'Ej: Control de rutina, seguimiento de tratamiento, etc.'
        }))
    )

    class Meta:
        model = Consulta
        fields = ['paciente', 'motivo']


class PacienteForm(forms.ModelForm):
    run = forms.CharField(
        label='RUT',
        widget=forms.TextInput(attrs=build_widget_attrs({
            'placeholder': '12345678-9'
        }))
    )
    fecha_nacimiento = forms.DateField(
        widget=forms.DateInput(
            format='%Y-%m-%d',
            attrs=build_widget_attrs({'type': 'date'})
        ),
        label='Fecha de nacimiento'
    )

    class Meta:
        model = Paciente
        fields = ['run', 'nombre', 'apPaterno', 'apMaterno', 'fecha_nacimiento', 'telefono']
        widgets = {
            'nombre': forms.TextInput(attrs=build_widget_attrs()),
            'apPaterno': forms.TextInput(attrs=build_widget_attrs()),
            'apMaterno': forms.TextInput(attrs=build_widget_attrs()),
            'telefono': forms.TextInput(attrs=build_widget_attrs()),
        }

    # Validaciones y separacion del RUN en rut y dv
    def clean_run(self):
        raw = self.cleaned_data.get('run', '').strip()
        if '-' not in raw:
            raise forms.ValidationError('Ingrese el RUT en formato 12345678-9.')

        parts = raw.split('-')
        if len(parts) != 2:
            raise forms.ValidationError('Ingrese el RUT en formato 12345678-9.')

        rut_part = parts[0].replace('.', '').strip()
        dv_part = parts[1].strip().upper()
        
        if not rut_part.isdigit() or len(dv_part) == 0:
            raise forms.ValidationError('Ingrese un RUT válido con dígitos y DV.')
        if not (dv_part.isdigit() or dv_part == 'K'):
            raise forms.ValidationError('El dígito verificador debe ser numérico o K.')
        if not self.validar_run(rut_part, dv_part):
            raise forms.ValidationError('El RUT ingresado no es válido.')

        self.cleaned_data['rut'] = rut_part
        self.cleaned_data['dv'] = dv_part
        return raw

    def validar_run(self, rut, dv):
        total = 0
        multiplier = 2
        for digit in reversed(rut):
            total += int(digit) * multiplier
            multiplier = 2 if multiplier == 7 else multiplier + 1

        remainder = 11 - (total % 11)
        if remainder == 11:
            expected = '0'
        elif remainder == 10:
            expected = 'K'
        else:
            expected = str(remainder)

        return expected == dv

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.rut = self.cleaned_data.get('rut')
        instance.dv = self.cleaned_data.get('dv')
        if commit:
            instance.save()
        return instance


class PacienteEditForm(forms.ModelForm):
    run = forms.CharField(
        label='RUT',
        required=False,
        disabled=True,
        widget=forms.TextInput(attrs=build_widget_attrs())
    )
    fecha_nacimiento = forms.DateField(
        widget=forms.DateInput(
            format='%Y-%m-%d',
            attrs=build_widget_attrs({'type': 'date'})
        ),
        label='Fecha de nacimiento'
    )

    class Meta:
        model = Paciente
        fields = ['nombre', 'apPaterno', 'apMaterno', 'fecha_nacimiento', 'telefono']
        widgets = {
            'nombre': forms.TextInput(attrs=build_widget_attrs()),
            'apPaterno': forms.TextInput(attrs=build_widget_attrs()),
            'apMaterno': forms.TextInput(attrs=build_widget_attrs()),
            'telefono': forms.TextInput(attrs=build_widget_attrs()),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields['run'].initial = self.instance.getRun()


class ConsultaEditForm(forms.ModelForm):
    fecha = forms.DateField(
        widget=forms.DateInput(attrs=build_widget_attrs({
            'type': 'date'
        })),
        label='Fecha'
    )
    hora = forms.ChoiceField(
        choices=[],
        label='Hora',
        widget=forms.Select(attrs=build_widget_attrs())
    )
    estado = forms.ChoiceField(
        choices=Consulta.DETALLE,
        label='Estado',
        widget=forms.Select(attrs=build_widget_attrs())
    )
    motivo = forms.CharField(
        required=False,
        label='Motivo de Consulta',
        widget=forms.Textarea(attrs=build_widget_attrs({
            'rows': 4,
            'placeholder': 'Ej: Control de rutina, seguimiento de tratamiento, etc.'
        }))
    )

    class Meta:
        model = Consulta
        fields = ['fecha', 'hora', 'estado', 'motivo']

    def __init__(self, *args, fecha_seleccionada=None, **kwargs):
        super().__init__(*args, **kwargs)
        if not fecha_seleccionada:
            fecha_seleccionada = (
                (self.data.get('fecha') if self.is_bound else None)
                or self.initial.get('fecha')
                or getattr(self.instance, 'fecha', None)
            )
        if isinstance(fecha_seleccionada, str):
            try:
                fecha_seleccionada = date.fromisoformat(fecha_seleccionada)
            except ValueError:
                fecha_seleccionada = getattr(self.instance, 'fecha', None)
        if fecha_seleccionada is None:
            fecha_seleccionada = date.today()

        intervalos = base_f.get_intervals_for_day(fecha_seleccionada)
        self.fields['hora'].choices = [
            (hora.strftime('%H:%M'), hora.strftime('%H:%M'))
            for hora in intervalos
        ]

    def clean_hora(self):
        hora = self.cleaned_data.get('hora')
        if isinstance(hora, str):
            try:
                return datetime.strptime(hora, '%H:%M').time()
            except ValueError:
                raise forms.ValidationError('Hora inválida.')
        return hora
