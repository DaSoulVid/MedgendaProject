from django import forms
from .models import Consulta, Paciente


class ConsultaForm(forms.ModelForm):
    paciente = forms.ModelChoiceField(
        queryset=Paciente.objects.all(),
        label='Paciente',
        widget=forms.Select(attrs={
            'class': 'w-full rounded-xl border border-AlabasterGrey px-4 py-3 focus:ring-2 focus:ring-StormyTeal focus:border-StormyTeal outline-none text-YaleBlue bg-AlabasterGrey/10'
        })
    )
    motivo = forms.CharField(
        required=False,
        label='Motivo de Consulta',
        widget=forms.Textarea(attrs={
            'class': 'w-full rounded-xl border border-AlabasterGrey px-4 py-3 focus:ring-2 focus:ring-StormyTeal focus:border-StormyTeal outline-none text-YaleBlue bg-AlabasterGrey/10',
            'rows': 4,
            'placeholder': 'Ej: Control de rutina, seguimiento de tratamiento, etc.'
        })
    )

    class Meta:
        model = Consulta
        fields = ['paciente', 'motivo']


class PacienteForm(forms.ModelForm):
    run = forms.CharField(
        label='RUT',
        widget=forms.TextInput(attrs={
            'class': 'w-full rounded-xl border border-AlabasterGrey px-4 py-3 focus:ring-2 focus:ring-StormyTeal focus:border-StormyTeal outline-none text-YaleBlue bg-AlabasterGrey/10',
            'placeholder': '12345678-9'
        })
    )
    fecha_nacimiento = forms.DateField(
        widget=forms.DateInput(attrs={
            'type': 'date',
            'class': 'w-full rounded-xl border border-AlabasterGrey px-4 py-3 focus:ring-2 focus:ring-StormyTeal focus:border-StormyTeal outline-none text-YaleBlue bg-AlabasterGrey/10'
        }),
        label='Fecha de nacimiento'
    )

    class Meta:
        model = Paciente
        fields = ['run', 'nombre', 'apPaterno', 'apMaterno', 'fecha_nacimiento', 'telefono']
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'w-full rounded-xl border border-AlabasterGrey px-4 py-3 focus:ring-2 focus:ring-StormyTeal focus:border-StormyTeal outline-none text-YaleBlue bg-AlabasterGrey/10'}),
            'apPaterno': forms.TextInput(attrs={'class': 'w-full rounded-xl border border-AlabasterGrey px-4 py-3 focus:ring-2 focus:ring-StormyTeal focus:border-StormyTeal outline-none text-YaleBlue bg-AlabasterGrey/10'}),
            'apMaterno': forms.TextInput(attrs={'class': 'w-full rounded-xl border border-AlabasterGrey px-4 py-3 focus:ring-2 focus:ring-StormyTeal focus:border-StormyTeal outline-none text-YaleBlue bg-AlabasterGrey/10'}),
            'telefono': forms.TextInput(attrs={'class': 'w-full rounded-xl border border-AlabasterGrey px-4 py-3 focus:ring-2 focus:ring-StormyTeal focus:border-StormyTeal outline-none text-YaleBlue bg-AlabasterGrey/10'}),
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
