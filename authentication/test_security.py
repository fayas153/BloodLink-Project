from django.contrib.auth import get_user_model

from rest_framework import status

from rest_framework.test import APITestCase

from rest_framework_simplejwt.tokens import RefreshToken

from authentication.session_services import issue_session_tokens


Profile = get_user_model()


class AuthenticationSecurityTests(APITestCase):

    PASSWORD = 'Fictional-Security-Test-2026!'


    @classmethod
    def setUpTestData(cls):

        cls.donor = Profile.objects.create_user(

            username='security_donor',

            email='security_donor@example.test',

            password=cls.PASSWORD,

            role='Donor',

            is_verified=True

        )

        cls.requester = Profile.objects.create_user(

            username='security_requester',

            email='security_requester@example.test',

            password=cls.PASSWORD,

            role='Requester'

        )

        cls.admin = Profile.objects.create_superuser(

            username='security_admin',

            email='security_admin@example.test',

            password=cls.PASSWORD,

            role='ADMIN',

            is_verified=True

        )


    def authenticate(self, user):

        refresh = RefreshToken(issue_session_tokens(user)["refresh_token"])

        self.client.credentials(

            HTTP_AUTHORIZATION=(
                f'Bearer {refresh.access_token}'
            )

        )

        return refresh


    def login(self, username, password=None):

        return self.client.post(

            '/api/auth/login/',

            {

                'username': username,

                'password': (
                    password
                    if password is not None
                    else self.PASSWORD
                )

            },

            format='json'

        )


    def test_anonymous_profile_access_denied(self):

        response = self.client.get(
            '/api/auth/profile/'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )


    def test_invalid_jwt_rejected(self):

        self.client.credentials(
            HTTP_AUTHORIZATION='Bearer invalid-token'
        )

        response = self.client.get(
            '/api/auth/profile/'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )


    def test_valid_jwt_accepted(self):

        self.authenticate(self.donor)

        response = self.client.get(
            '/api/auth/profile/'
        )

        self.assertEqual(response.status_code, 200)


    def test_wrong_password_rejected(self):

        response = self.login(
            self.donor.username,
            'incorrect-password'
        )

        self.assertIn(
            response.status_code,
            [400, 401]
        )

        self.assertNotIn(
            'access_token',
            response.data
        )


    def test_unknown_username_rejected(self):

        response = self.login(
            'nonexistent-security-user'
        )

        self.assertIn(
            response.status_code,
            [400, 401]
        )


    def test_inactive_user_login_rejected(self):

        self.donor.is_active = False

        self.donor.save(
            update_fields=['is_active']
        )

        response = self.login(
            self.donor.username
        )

        self.assertIn(
            response.status_code,
            [400, 401]
        )


    def test_inactive_user_existing_token_rejected(self):

        self.authenticate(self.donor)

        self.donor.is_active = False

        self.donor.save(
            update_fields=['is_active']
        )

        response = self.client.get(
            '/api/auth/profile/'
        )

        self.assertIn(
            response.status_code,
            [401, 403]
        )


    def test_refresh_token_cannot_access_profile(self):

        refresh = RefreshToken(issue_session_tokens(self.donor)["refresh_token"])

        self.client.credentials(

            HTTP_AUTHORIZATION=(
                f'Bearer {refresh}'
            )

        )

        response = self.client.get(
            '/api/auth/profile/'
        )

        self.assertEqual(response.status_code, 401)


    def test_refresh_token_rotation(self):

        refresh = RefreshToken(issue_session_tokens(self.donor)["refresh_token"])

        response = self.client.post(

            '/api/auth/token/refresh/',

            {'refresh': str(refresh)},

            format='json'

        )

        self.assertEqual(response.status_code, 200)

        self.assertIn('access', response.data)

        self.assertIn('refresh', response.data)

        self.assertNotEqual(

            response.data['refresh'],

            str(refresh)

        )


    def test_rotated_refresh_token_rejected(self):

        refresh = RefreshToken(issue_session_tokens(self.donor)["refresh_token"])

        payload = {
            'refresh': str(refresh)
        }

        first = self.client.post(

            '/api/auth/token/refresh/',

            payload,

            format='json'

        )

        self.assertEqual(first.status_code, 200)

        second = self.client.post(

            '/api/auth/token/refresh/',

            payload,

            format='json'

        )

        self.assertEqual(second.status_code, 401)


    def test_logout_blacklists_refresh_token(self):

        refresh = self.authenticate(self.donor)

        response = self.client.post(

            '/api/auth/logout/',

            {'refresh_token': str(refresh)},

            format='json'

        )

        self.assertEqual(response.status_code, 200)

        self.client.credentials()

        response = self.client.post(

            '/api/auth/token/refresh/',

            {'refresh': str(refresh)},

            format='json'

        )

        self.assertEqual(response.status_code, 401)


    def test_logout_cannot_blacklist_another_user_token(self):

        self.authenticate(self.donor)

        other_refresh = RefreshToken(issue_session_tokens(self.requester)["refresh_token"])

        response = self.client.post(

            '/api/auth/logout/',

            {
                'refresh_token': str(other_refresh)
            },

            format='json'

        )

        self.assertIn(
            response.status_code,
            [400, 403]
        )

        self.client.credentials()

        response = self.client.post(

            '/api/auth/token/refresh/',

            {'refresh': str(other_refresh)},

            format='json'

        )

        self.assertEqual(response.status_code, 200)


    def test_public_admin_registration_rejected(self):

        response = self.client.post(

            '/api/auth/register/',

            {

                'username': 'illegal_admin',

                'email': 'illegal_admin@example.test',

                'password': self.PASSWORD,

                'confirm_password': self.PASSWORD,

                'role': 'ADMIN'

            },

            format='json'

        )

        self.assertEqual(response.status_code, 400)

        self.assertFalse(

            Profile.objects.filter(
                username='illegal_admin'
            ).exists()

        )


    def test_profile_role_escalation_prevented(self):

        self.authenticate(self.donor)

        self.client.patch(

            '/api/auth/profile/',

            {

                'role': 'ADMIN',

                'is_staff': True,

                'is_superuser': True

            },

            format='json'

        )

        self.donor.refresh_from_db()

        self.assertEqual(self.donor.role, 'Donor')

        self.assertFalse(self.donor.is_staff)

        self.assertFalse(self.donor.is_superuser)


    def test_profile_self_verification_prevented(self):

        self.requester.is_verified = False

        self.requester.save(
            update_fields=['is_verified']
        )

        self.authenticate(self.requester)

        self.client.patch(

            '/api/auth/profile/',

            {'is_verified': True},

            format='json'

        )

        self.requester.refresh_from_db()

        self.assertFalse(
            self.requester.is_verified
        )


    def test_non_admin_user_list_denied(self):

        self.authenticate(self.donor)

        response = self.client.get(
            '/api/auth/admin/users/'
        )

        self.assertEqual(response.status_code, 403)


    def test_non_admin_verification_denied(self):

        self.authenticate(self.donor)

        response = self.client.patch(

            f'/api/auth/admin/users/'
            f'{self.requester.pk}/verify/',

            {'is_verified': True},

            format='json'

        )

        self.assertEqual(response.status_code, 403)


    def test_non_admin_deactivation_denied(self):

        self.authenticate(self.donor)

        response = self.client.patch(

            f'/api/auth/admin/users/'
            f'{self.requester.pk}/status/',

            {'is_active': False},

            format='json'

        )

        self.assertEqual(response.status_code, 403)


    def test_admin_self_deactivation_prevented(self):

        self.authenticate(self.admin)

        response = self.client.patch(

            f'/api/auth/admin/users/'
            f'{self.admin.pk}/status/',

            {'is_active': False},

            format='json'

        )

        self.assertIn(
            response.status_code,
            [400, 403]
        )

        self.admin.refresh_from_db()

        self.assertTrue(self.admin.is_active)


    def test_password_hash_not_exposed(self):

        self.authenticate(self.donor)

        response = self.client.get(
            '/api/auth/profile/'
        )

        self.assertEqual(response.status_code, 200)

        self.assertNotIn(

            self.donor.password,

            response.content.decode()

        )

        self.assertNotIn(

            self.PASSWORD,

            response.content.decode()

        )