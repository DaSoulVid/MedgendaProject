from datetime import date, time, timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from agenda.forms import ConsultaEditForm
from agenda.models import Consulta, Medico, Paciente
from agenda.utils import BaseFunctions


class LoginAccessTests(TestCase):
    def setUp(self):
        self.User = get_user_model()
        self.medico = self.User.objects.create_user(
            username='doctor',
            password='secret123',
            es_medico=True,
            es_paciente=False,
        )
        self.paciente = self.User.objects.create_user(
            username='paciente',
            password='secret123',
            es_medico=False,
            es_paciente=True,
        )

    def test_non_medico_cannot_login(self):
        response = self.client.post(
            reverse('login'),
            {'username': 'paciente', 'password': 'secret123'},
            follow=True,
        )

        self.assertContains(response, 'Solo los médicos pueden acceder')
        self.assertNotIn('_auth_user_id', self.client.session)


class AgendaIntervalTests(TestCase):
    def test_calendar_and_edit_form_share_the_requested_intervals(self):
        intervals = BaseFunctions.get_intervals_for_day(date(2026, 11, 19))
        choices = [value for value, _label in ConsultaEditForm().fields['hora'].choices]

        self.assertEqual(len(intervals), 35)
        self.assertEqual(intervals[0], time(9, 0))
        self.assertEqual(intervals[28], time(16, 0))
        self.assertEqual(intervals[29], time(16, 30))
        self.assertEqual(intervals[-1], time(19, 0))
        self.assertEqual(choices, [interval.strftime('%H:%M') for interval in intervals])

    def test_edit_form_generates_intervals_for_the_selected_consultation_date(self):
        fecha_consulta = date(2026, 11, 19)
        consulta = Consulta(fecha=fecha_consulta, hora=time(10, 0))

        with patch.object(BaseFunctions, 'get_intervals_for_day', return_value=[]) as generar_intervalos:
            ConsultaEditForm(instance=consulta, fecha_seleccionada=fecha_consulta)

        generar_intervalos.assert_called_once_with(fecha_consulta)

    def test_bound_edit_form_uses_the_submitted_consultation_date(self):
        fecha_consulta = date(2026, 11, 20)
        consulta = Consulta(fecha=date(2026, 11, 19), hora=time(10, 0))
        datos = {
            'fecha': fecha_consulta.isoformat(),
            'hora': '16:00',
            'estado': 'PROGRAMADA',
            'motivo': '',
        }

        with patch.object(BaseFunctions, 'get_intervals_for_day', return_value=[]) as generar_intervalos:
            ConsultaEditForm(data=datos, instance=consulta, fecha_seleccionada=fecha_consulta)

        generar_intervalos.assert_called_once_with(fecha_consulta)


class PacientesSearchTests(TestCase):
    def setUp(self):
        User = get_user_model()
        user = User.objects.create_user(username='doctor', password='secret123', es_medico=True)
        self.medico = Medico.objects.create(usuario=user)
        self.client.force_login(user)

        self.paciente_con_proxima = Paciente.objects.create(
            rut='12345678',
            dv='9',
            nombre='Ana',
            apPaterno='Gomez',
            apMaterno='Diaz',
            fecha_nacimiento=date(1990, 1, 1),
            telefono='912345678',
        )
        self.paciente_sin_proxima = Paciente.objects.create(
            rut='98765432',
            dv='1',
            nombre='Luis',
            apPaterno='Perez',
            apMaterno='Rojas',
            fecha_nacimiento=date(1985, 1, 1),
            telefono='998765432',
        )
        Consulta.objects.create(
            paciente=self.paciente_con_proxima,
            medico=self.medico,
            fecha=date.today() + timedelta(days=1),
            hora=time(10, 0),
        )
        Consulta.objects.create(
            paciente=self.paciente_sin_proxima,
            medico=self.medico,
            fecha=date.today() - timedelta(days=1),
            hora=time(10, 0),
        )

    def test_search_matches_full_run(self):
        response = self.client.get(reverse('pacientes'), {'q': '12.345.678-9'})

        self.assertContains(response, 'ANA GOMEZ DIAZ')
        self.assertNotContains(response, 'LUIS PEREZ ROJAS')

    def test_search_matches_multiple_name_terms(self):
        response = self.client.get(reverse('pacientes'), {'q': 'Ana Gomez'})

        self.assertContains(response, 'ANA GOMEZ DIAZ')
        self.assertNotContains(response, 'LUIS PEREZ ROJAS')

    def test_phone_number_does_not_filter_patients(self):
        response = self.client.get(reverse('pacientes'), {'q': '912345678'})

        self.assertNotContains(response, 'ANA GOMEZ DIAZ')
        self.assertContains(response, 'No se encontraron pacientes con los filtros seleccionados.')

    def test_filter_without_upcoming_consultation(self):
        response = self.client.get(reverse('pacientes'), {'proxima': 'no'})

        self.assertContains(response, 'LUIS PEREZ ROJAS')
        self.assertNotContains(response, 'ANA GOMEZ DIAZ')

    def test_paginates_25_patients_with_bounded_database_queries(self):
        for index in range(24):
            paciente = Paciente.objects.create(
                rut=str(20000000 + index),
                dv='0',
                nombre=f'Paciente {index}',
                apPaterno='Prueba',
                apMaterno='Pagina',
                fecha_nacimiento=date(1990, 1, 1),
            )
            Consulta.objects.create(
                paciente=paciente,
                medico=self.medico,
                fecha=date.today() + timedelta(days=index + 2),
                hora=time(10, 0),
            )

        with CaptureQueriesContext(connection) as queries:
            response = self.client.get(reverse('pacientes'))

        self.assertEqual(len(response.context['pacientes']), 25)
        self.assertEqual(response.context['page_obj'].paginator.count, 26)
        self.assertContains(response, 'Página 1 de 2')
        self.assertContains(response, '?page=2')
        self.assertLessEqual(len(queries), 8)

        second_page = self.client.get(reverse('pacientes'), {'page': 2})
        self.assertEqual(len(second_page.context['pacientes']), 1)


class PacientesEditTests(TestCase):
    def setUp(self):
        User = get_user_model()
        user = User.objects.create_user(username='doctor_edit', password='secret123', es_medico=True)
        self.medico = Medico.objects.create(usuario=user)
        self.client.force_login(user)
        self.paciente = Paciente.objects.create(
            rut='12345678',
            dv='9',
            nombre='Ana',
            apPaterno='Gomez',
            apMaterno='Diaz',
            fecha_nacimiento=date(1990, 1, 1),
            telefono='912345678',
        )
        Consulta.objects.create(
            paciente=self.paciente,
            medico=self.medico,
            fecha=date.today() + timedelta(days=1),
            hora=time(10, 0),
        )

    def test_edit_page_shows_run_as_disabled_and_listing_has_edit_link(self):
        edit_response = self.client.get(reverse('editar_paciente', args=[self.paciente.pk]))
        listing_response = self.client.get(reverse('pacientes'))

        self.assertContains(edit_response, 'value="12345678-9"')
        self.assertContains(edit_response, 'type="date" name="fecha_nacimiento" value="1990-01-01"')
        self.assertContains(edit_response, 'disabled')
        self.assertContains(listing_response, reverse('editar_paciente', args=[self.paciente.pk]))

    def test_edit_updates_allowed_fields_without_changing_run(self):
        response = self.client.post(reverse('editar_paciente', args=[self.paciente.pk]), {
            'nombre': 'Ana Maria',
            'apPaterno': 'Lopez',
            'apMaterno': 'Soto',
            'fecha_nacimiento': '1991-02-03',
            'telefono': '987654321',
        })

        self.assertRedirects(response, reverse('pacientes'))
        self.paciente.refresh_from_db()
        self.assertEqual(self.paciente.nombre, 'Ana Maria')
        self.assertEqual(self.paciente.apPaterno, 'Lopez')
        self.assertEqual(self.paciente.apMaterno, 'Soto')
        self.assertEqual(self.paciente.fecha_nacimiento, date(1991, 2, 3))
        self.assertEqual(self.paciente.telefono, '987654321')
        self.assertEqual(self.paciente.getRun(), '12345678-9')

    def test_patient_without_association_is_not_editable(self):
        paciente_no_asociado = Paciente.objects.create(
            rut='87654321',
            dv='0',
            nombre='Luis',
            apPaterno='Perez',
            apMaterno='Rojas',
            fecha_nacimiento=date(1985, 1, 1),
        )

        response = self.client.get(reverse('editar_paciente', args=[paciente_no_asociado.pk]))

        self.assertRedirects(response, reverse('pacientes'))
