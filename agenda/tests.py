from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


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
