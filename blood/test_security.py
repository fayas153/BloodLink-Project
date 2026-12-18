from django.contrib.auth import get_user_model

from rest_framework.test import APITestCase

from rest_framework_simplejwt.tokens import RefreshToken

from authentication.session_services import issue_session_tokens


Profile = get_user_model()


class BloodAPISecurityTests(APITestCase):

    PASSWORD = 'Fictional-Blood-Test-2026!'


    @classmethod
    def setUpTestData(cls):

        cls.donor = Profile.objects.create_user(

            username='api_security_donor',

            email='api_security_donor@example.test',

            password=cls.PASSWORD,

            role='Donor',

            is_verified=True

        )

        cls.requester = Profile.objects.create_user(

            username='api_security_requester',

            email='api_security_requester@example.test',

            password=cls.PASSWORD,

            role='Requester'

        )

        cls.hospital = Profile.objects.create_user(

            username='api_security_hospital',

            email='api_security_hospital@example.test',

            password=cls.PASSWORD,

            role='Hospital',

            is_verified=False

        )

        cls.bank = Profile.objects.create_user(

            username='api_security_bank',

            email='api_security_bank@example.test',

            password=cls.PASSWORD,

            role='Blood Bank',

            is_verified=False

        )

        cls.admin = Profile.objects.create_superuser(

            username='api_security_admin',

            email='api_security_admin@example.test',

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


    def test_anonymous_request_list_denied(self):

        response = self.client.get(
            '/api/blood/requests/'
        )

        self.assertEqual(response.status_code, 401)


    def test_anonymous_notification_list_denied(self):

        response = self.client.get(
            '/api/blood/notifications/'
        )

        self.assertEqual(response.status_code, 401)


    def test_anonymous_donation_list_denied(self):

        response = self.client.get(
            '/api/blood/donations/'
        )

        self.assertEqual(response.status_code, 401)


    def test_anonymous_report_list_denied(self):

        response = self.client.get(
            '/api/blood/reports/'
        )

        self.assertEqual(response.status_code, 401)


    def test_anonymous_admin_dashboard_denied(self):

        response = self.client.get(
            '/api/blood/admin/dashboard/'
        )

        self.assertEqual(response.status_code, 401)


    def test_donor_admin_dashboard_denied(self):

        self.authenticate(self.donor)

        response = self.client.get(
            '/api/blood/admin/dashboard/'
        )

        self.assertEqual(response.status_code, 403)


    def test_requester_admin_dashboard_denied(self):

        self.authenticate(self.requester)

        response = self.client.get(
            '/api/blood/admin/dashboard/'
        )

        self.assertEqual(response.status_code, 403)


    def test_hospital_admin_dashboard_denied(self):

        self.authenticate(self.hospital)

        response = self.client.get(
            '/api/blood/admin/dashboard/'
        )

        self.assertEqual(response.status_code, 403)


    def test_bank_admin_dashboard_denied(self):

        self.authenticate(self.bank)

        response = self.client.get(
            '/api/blood/admin/dashboard/'
        )

        self.assertEqual(response.status_code, 403)


    def test_admin_dashboard_allowed(self):

        self.authenticate(self.admin)

        response = self.client.get(
            '/api/blood/admin/dashboard/'
        )

        self.assertEqual(response.status_code, 200)


    def test_donor_admin_analytics_denied(self):

        self.authenticate(self.donor)

        response = self.client.get(
            '/api/blood/admin/analytics/users/'
        )

        self.assertEqual(response.status_code, 403)


    def test_requester_admin_reports_denied(self):

        self.authenticate(self.requester)

        response = self.client.get(
            '/api/blood/admin/reports/'
        )

        self.assertEqual(response.status_code, 403)


    def test_donor_audit_logs_denied(self):

        self.authenticate(self.donor)

        response = self.client.get(
            '/api/auth/admin/audit-logs/'
        )

        self.assertEqual(response.status_code, 403)


    def test_admin_audit_logs_allowed(self):

        self.authenticate(self.admin)

        response = self.client.get(
            '/api/auth/admin/audit-logs/'
        )

        self.assertEqual(response.status_code, 200)


    def test_donor_cannot_create_blood_request(self):

        self.authenticate(self.donor)

        response = self.client.post(

            '/api/blood/requests/',

            {},

            format='json'

        )

        self.assertEqual(response.status_code, 403)


    def test_unverified_hospital_request_creation_denied(self):

        self.authenticate(self.hospital)

        response = self.client.post(

            '/api/blood/requests/',

            {},

            format='json'

        )

        self.assertEqual(response.status_code, 403)


    def test_unverified_bank_request_creation_denied(self):

        self.authenticate(self.bank)

        response = self.client.post(

            '/api/blood/requests/',

            {},

            format='json'

        )

        self.assertEqual(response.status_code, 403)


    def test_donor_inventory_creation_denied(self):

        self.authenticate(self.donor)

        response = self.client.post(

            '/api/blood/inventory/',

            {},

            format='json'

        )

        self.assertEqual(response.status_code, 403)


    def test_unverified_hospital_inventory_creation_denied(self):

        self.authenticate(self.hospital)

        response = self.client.post(

            '/api/blood/inventory/',

            {},

            format='json'

        )

        self.assertEqual(response.status_code, 403)


    def test_unverified_bank_inventory_creation_denied(self):

        self.authenticate(self.bank)

        response = self.client.post(

            '/api/blood/inventory/',

            {},

            format='json'

        )

        self.assertEqual(response.status_code, 403)