from datetime import timedelta

from django.contrib.auth import get_user_model

from django.core.cache import cache

from django.test import override_settings

from django.utils import timezone

from rest_framework.test import APITestCase

from rest_framework_simplejwt.tokens import (
    AccessToken,
    RefreshToken
)

from rest_framework.test import APIClient

from .models import AuthenticationSession

from .security import (
    login_failure_key,
    get_login_failures,
    record_login_failure,
    clear_login_failures
)

from .session_services import (
    issue_session_tokens,
    revoke_all_user_sessions
)


User = get_user_model()


class AuthenticationHardeningTests(APITestCase):

    PASSWORD = 'Fictional-Hardening-2026!'


    @classmethod
    def setUpTestData(cls):

        cls.user = User.objects.create_user(

            username='hardening_user',

            email='hardening@example.test',

            password=cls.PASSWORD,

            role='Donor',

            is_verified=True

        )


    def setUp(self):

        cache.clear()

        self.addCleanup(cache.clear)


    def login(self, password=None):

        return self.client.post(

            '/api/auth/login/',

            {

                'username': self.user.username,

                'password': (

                    self.PASSWORD

                    if password is None

                    else password

                )

            },

            format='json'

        )


    def refresh(self, token):

        return self.client.post(

            '/api/auth/token/refresh/',

            {'refresh': token},

            format='json'

        )


    def profile(self, access):

        self.client.credentials(

            HTTP_AUTHORIZATION=f'Bearer {access}'

        )

        response = self.client.get(
            '/api/auth/profile/'
        )

        self.client.credentials()

        return response


    def test_username_cache_key_normalized(self):

        self.assertEqual(

            login_failure_key('Hardening_User'),

            login_failure_key('hardening_user')

        )


    def test_cache_key_does_not_expose_username(self):

        self.assertNotIn(

            self.user.username,

            login_failure_key(
                self.user.username
            )

        )


    def test_failure_counter_increments(self):

        record_login_failure(
            self.user.username
        )

        record_login_failure(
            self.user.username
        )

        self.assertEqual(

            get_login_failures(
                self.user.username
            ),

            2

        )


    def test_failure_counter_can_be_cleared(self):

        record_login_failure(
            self.user.username
        )

        clear_login_failures(
            self.user.username
        )

        self.assertEqual(

            get_login_failures(
                self.user.username
            ),

            0

        )


    @override_settings(AUTH_MAX_LOGIN_FAILURES=3)
    def test_account_login_throttled(self):

        for _ in range(3):

            response = self.login(
                'wrong-password'
            )

            self.assertIn(
                response.status_code,
                [400, 401]
            )

        response = self.login()

        self.assertEqual(
            response.status_code,
            429
        )


    def test_successful_login_clears_failures(self):

        self.login('wrong-password')

        response = self.login()

        self.assertEqual(
            response.status_code,
            200
        )

        self.assertEqual(

            get_login_failures(
                self.user.username
            ),

            0

        )


    def test_login_creates_session(self):

        response = self.login()

        self.assertEqual(
            response.status_code,
            200
        )

        self.assertTrue(

            AuthenticationSession.objects.filter(

                user=self.user,

                revoked_at__isnull=True

            ).exists()

        )


    def test_access_token_contains_session_id(self):

        tokens = issue_session_tokens(
            self.user
        )

        access = AccessToken(
            tokens['access_token']
        )

        self.assertIn('sid', access)


    def test_refresh_token_contains_session_id(self):

        tokens = issue_session_tokens(
            self.user
        )

        refresh = RefreshToken(
            tokens['refresh_token']
        )

        self.assertIn('sid', refresh)


    def test_valid_session_access_allowed(self):

        tokens = issue_session_tokens(
            self.user
        )

        response = self.profile(
            tokens['access_token']
        )

        self.assertEqual(
            response.status_code,
            200
        )


    def test_expired_access_token_rejected(self):

        tokens = issue_session_tokens(
            self.user
        )

        access = AccessToken(
            tokens['access_token']
        )

        access.set_exp(

            from_time=timezone.now(),

            lifetime=timedelta(seconds=-60)

        )

        response = self.profile(str(access))

        self.assertEqual(
            response.status_code,
            401
        )


    def test_revoked_session_access_rejected(self):

        tokens = issue_session_tokens(
            self.user
        )

        revoke_all_user_sessions(
            self.user
        )

        response = self.profile(
            tokens['access_token']
        )

        self.assertEqual(
            response.status_code,
            401
        )


    def test_expired_session_access_rejected(self):

        tokens = issue_session_tokens(
            self.user
        )

        AuthenticationSession.objects.filter(

            user=self.user

        ).update(

            expires_at=(
                timezone.now()
                - timedelta(seconds=1)
            )

        )

        response = self.profile(
            tokens['access_token']
        )

        self.assertEqual(
            response.status_code,
            401
        )


    def test_session_refresh_rotation(self):

        tokens = issue_session_tokens(
            self.user
        )

        response = self.refresh(
            tokens['refresh_token']
        )

        self.assertEqual(
            response.status_code,
            200
        )

        self.assertNotEqual(

            response.data['refresh'],

            tokens['refresh_token']

        )


    def test_refresh_replay_revokes_session(self):

        tokens = issue_session_tokens(
            self.user
        )

        first = self.refresh(
            tokens['refresh_token']
        )

        self.assertEqual(
            first.status_code,
            200
        )

        second = self.refresh(
            tokens['refresh_token']
        )

        self.assertEqual(
            second.status_code,
            401
        )

        session = AuthenticationSession.objects.get(
            user=self.user
        )

        self.assertIsNotNone(
            session.revoked_at
        )

        self.assertEqual(

            session.revocation_reason,

            'refresh_replay'

        )


    def test_replay_invalidates_new_access_token(self):

        tokens = issue_session_tokens(
            self.user
        )

        rotated = self.refresh(
            tokens['refresh_token']
        )

        self.assertEqual(
            rotated.status_code,
            200
        )

        self.refresh(
            tokens['refresh_token']
        )

        response = self.profile(
            rotated.data['access']
        )

        self.assertEqual(
            response.status_code,
            401
        )


    def test_revoked_session_refresh_rejected(self):

        tokens = issue_session_tokens(
            self.user
        )

        revoke_all_user_sessions(
            self.user
        )

        response = self.refresh(
            tokens['refresh_token']
        )

        self.assertEqual(
            response.status_code,
            401
        )


    def test_multiple_sessions_can_be_created(self):

        issue_session_tokens(self.user)

        issue_session_tokens(self.user)

        self.assertEqual(

            AuthenticationSession.objects.filter(
                user=self.user
            ).count(),

            2

        )


    def test_all_sessions_revoked(self):

        issue_session_tokens(self.user)

        issue_session_tokens(self.user)

        revoke_all_user_sessions(
            self.user
        )

        self.assertFalse(

            AuthenticationSession.objects.filter(

                user=self.user,

                revoked_at__isnull=True

            ).exists()

        )


    @override_settings(AUTH_REQUIRE_SESSION=True)
    def test_legacy_access_rejected_in_strict_mode(self):

        token = RefreshToken.for_user(
            self.user
        )

        response = self.profile(
            str(token.access_token)
        )

        self.assertEqual(
            response.status_code,
            401
        )


    @override_settings(AUTH_REQUIRE_SESSION=True)
    def test_legacy_refresh_rejected_in_strict_mode(self):

        token = RefreshToken.for_user(
            self.user
        )

        response = self.refresh(str(token))

        self.assertEqual(
            response.status_code,
            401
        )


    def test_access_token_cannot_refresh_session(self):

        tokens = issue_session_tokens(
            self.user
        )

        response = self.refresh(
            tokens['access_token']
        )

        self.assertEqual(
            response.status_code,
            401
        )


    def test_invalid_refresh_token_rejected(self):

        response = self.refresh(
            'invalid-refresh-token'
        )

        self.assertEqual(
            response.status_code,
            401
        )


    def test_inactive_user_session_access_rejected(self):

        tokens = issue_session_tokens(
            self.user
        )

        User.objects.filter(
            pk=self.user.pk
        ).update(
            is_active=False
        )

        response = self.profile(
            tokens['access_token']
        )

        self.assertEqual(
            response.status_code,
            401
        )


    def test_inactive_user_session_refresh_rejected(self):

        tokens = issue_session_tokens(
            self.user
        )

        User.objects.filter(
            pk=self.user.pk
        ).update(
            is_active=False
        )

        response = self.refresh(
            tokens['refresh_token']
        )

        self.assertEqual(
            response.status_code,
            401
        )


class BrowserAuthenticationTests(APITestCase):

    PASSWORD = 'Fictional-Browser-2026!'


    @classmethod
    def setUpTestData(cls):

        cls.user = User.objects.create_user(

            username='browser_security_user',

            email='browser-security@example.test',

            password=cls.PASSWORD,

            role='Requester'

        )


    def setUp(self):

        cache.clear()

        self.addCleanup(cache.clear)

        self.client = APIClient(
            enforce_csrf_checks=True
        )


    def csrf(self):

        response = self.client.get(
            '/api/auth/browser/csrf/'
        )

        return response.json()['csrf_token']


    def login(self):

        csrf = self.csrf()

        return self.client.post(

            '/api/auth/browser/login/',

            {

                'username': self.user.username,

                'password': self.PASSWORD

            },

            format='json',

            HTTP_X_CSRFTOKEN=csrf

        )


    def test_csrf_endpoint_available(self):

        response = self.client.get(
            '/api/auth/browser/csrf/'
        )

        self.assertEqual(
            response.status_code,
            200
        )

        self.assertIn(
            'csrf_token',
            response.json()
        )


    def test_browser_login_requires_csrf(self):

        response = self.client.post(

            '/api/auth/browser/login/',

            {

                'username': self.user.username,

                'password': self.PASSWORD

            },

            format='json'

        )

        self.assertEqual(
            response.status_code,
            403
        )


    def test_browser_login_sets_refresh_cookie(self):

        response = self.login()

        self.assertEqual(
            response.status_code,
            200
        )

        self.assertIn(

            'bloodlink_refresh',

            response.cookies

        )


    def test_refresh_cookie_is_httponly(self):

        response = self.login()

        self.assertTrue(

            response.cookies[
                'bloodlink_refresh'
            ]['httponly']

        )


    def test_refresh_token_not_exposed_in_json(self):

        response = self.login()

        self.assertIn(
            'access_token',
            response.data
        )

        self.assertNotIn(
            'refresh_token',
            response.data
        )


    def test_refresh_cookie_path_restricted(self):

        response = self.login()

        self.assertEqual(

            response.cookies[
                'bloodlink_refresh'
            ]['path'],

            '/api/auth/browser/'

        )


    def test_refresh_cookie_samesite(self):

        response = self.login()

        self.assertEqual(

            response.cookies[
                'bloodlink_refresh'
            ]['samesite'],

            'Strict'

        )


    @override_settings(
        AUTH_REFRESH_COOKIE_SECURE=True
    )
    def test_production_cookie_secure_flag(self):

        response = self.login()

        self.assertTrue(

            response.cookies[
                'bloodlink_refresh'
            ]['secure']

        )


    def test_browser_refresh_requires_csrf(self):

        self.login()

        response = self.client.post(

            '/api/auth/browser/refresh/',

            {},

            format='json'

        )

        self.assertEqual(
            response.status_code,
            403
        )


    def test_browser_refresh_rotates_cookie(self):

        login = self.login()

        previous = login.cookies[
            'bloodlink_refresh'
        ].value

        response = self.client.post(

            '/api/auth/browser/refresh/',

            {},

            format='json',

            HTTP_X_CSRFTOKEN=self.csrf()

        )

        self.assertEqual(
            response.status_code,
            200
        )

        self.assertNotEqual(

            response.cookies[
                'bloodlink_refresh'
            ].value,

            previous

        )

        self.assertNotIn(
            'refresh',
            response.data
        )


    def test_browser_logout_requires_csrf(self):

        self.login()

        response = self.client.post(

            '/api/auth/browser/logout/',

            {},

            format='json'

        )

        self.assertEqual(
            response.status_code,
            403
        )


    def test_browser_logout_revokes_session(self):

        login = self.login()

        response = self.client.post(

            '/api/auth/browser/logout/',

            {},

            format='json',

            HTTP_X_CSRFTOKEN=self.csrf()

        )

        self.assertEqual(
            response.status_code,
            200
        )

        self.assertFalse(

            AuthenticationSession.objects.filter(

                user=self.user,

                revoked_at__isnull=True

            ).exists()

        )

        self.client.credentials(

            HTTP_AUTHORIZATION=(

                'Bearer '
                + login.data['access_token']

            )

        )

        profile = self.client.get(
            '/api/auth/profile/'
        )

        self.assertEqual(
            profile.status_code,
            401
        )        