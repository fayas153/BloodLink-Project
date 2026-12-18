from pathlib import Path

from django.test import SimpleTestCase
from django.urls import reverse, resolve
from django.contrib.staticfiles import finders

from frontend.views import AdministrationPageView


class AdministrationFrontendTests(SimpleTestCase):

    def setUp(self):

        self.url = reverse(
            'frontend:administration'
        )

    def test_01_administration_page_loads(self):

        response = self.client.get(self.url)

        self.assertEqual(
            response.status_code,
            200
        )

    def test_02_administration_template(self):

        self.assertTemplateUsed(

            self.client.get(self.url),

            'frontend/pages/administration.html'

        )

    def test_03_administration_route(self):

        self.assertEqual(

            resolve(self.url).func.view_class,

            AdministrationPageView

        )

    def test_04_workspace_initially_hidden(self):

        response = self.client.get(self.url)

        self.assertContains(

            response,

            '<div id="adminWorkspace" hidden>',

            html=False

        )

    def test_05_page_title(self):

        self.assertContains(

            self.client.get(self.url),

            'Administration Center'

        )

    def read_static(self, filename):

        path = finders.find(filename)

        self.assertIsNotNone(path)

        return Path(path).read_text(
            encoding='utf-8'
        )


TEMPLATE_CHECKS = [

    ('access_denied', 'id="adminAccessDenied"'),

    ('initial_loading', 'id="adminLoading"'),

    ('section_loading', 'id="adminSectionLoading"'),

    ('error_message', 'id="adminMessage"'),

    ('overview_navigation', 'data-admin-section="overview"'),

    ('user_navigation', 'data-admin-section="users"'),

    ('report_navigation', 'data-admin-section="reports"'),

    ('audit_navigation', 'data-admin-section="audit"'),

    ('analytics_filters', 'id="analyticsFilters"'),

    ('analytics_start_date', 'id="analyticsStart"'),

    ('analytics_end_date', 'id="analyticsEnd"'),

    ('analytics_blood_group', 'id="analyticsGroup"'),

    ('analytics_role', 'id="analyticsRole"'),

    ('analytics_city', 'id="analyticsCity"'),

    ('analytics_district', 'id="analyticsDistrict"'),

    ('analytics_months', 'id="analyticsMonths"'),

    ('statistics_cards', 'id="adminStatistics"'),

    ('chart_container', 'id="adminCharts"'),

    ('user_filters', 'id="userFilters"'),

    ('user_search', 'id="userSearch"'),

    ('user_role_filter', 'id="userRole"'),

    ('verification_filter', 'id="userVerified"'),

    ('active_filter', 'id="userActive"'),

    ('user_records', 'id="adminUserRecords"'),

    ('report_search', 'id="adminReportSearch"'),

    ('report_status_filter', 'id="adminReportStatus"'),

    ('report_records', 'id="adminReportRecords"'),

    ('audit_filter', 'id="auditAction"'),

    ('audit_records', 'id="adminAuditRecords"'),

    ('detail_modal', 'id="adminDetailModal"'),

    ('confirmation_modal', 'id="adminConfirmModal"'),

    ('administrative_remarks', 'id="adminRemarks"'),

    ('action_confirmation', 'id="adminActionConfirmation"'),

    ('empty_state', 'id="adminEmpty"'),

    ('pagination', 'id="adminPagination"'),

]


def create_template_test(expected):

    def test(self):

        response = self.client.get(self.url)

        self.assertContains(
            response,
            expected
        )

    return test


for index, (name, expected) in enumerate(

    TEMPLATE_CHECKS,

    start=6

):

    setattr(

        AdministrationFrontendTests,

        f'test_{index:02d}_{name}',

        create_template_test(expected)

    )


STATIC_CHECKS = [

    (

        'central_api_client',

        'js/modules/administration-api.js',

        'from "../api.js"'

    ),

    (

        'user_verification_api',

        'js/modules/administration-api.js',

        '/verify/'

    ),

    (

        'user_status_api',

        'js/modules/administration-api.js',

        '/status/'

    ),

    (

        'report_review_api',

        'js/modules/administration-api.js',

        '/review/'

    ),

    (

        'audit_log_api',

        'js/modules/administration-api.js',

        'auth/admin/audit-logs/'

    ),

    (

        'protected_accounts',

        'js/modules/administration.js',

        'user.is_superuser === true'

    ),

    (

        'administrator_api_probe',

        'js/modules/administration.js',

        'await API.listUsers({ page: 1 })'

    ),

    (

        'report_status_transitions',

        'js/modules/administration.js',

        '"Pending": ["Under Review"]'

    ),

    (

        'chart_cleanup',

        'js/modules/administration-charts.js',

        'chart.destroy()'

    ),

    (

        'responsive_administration',

        'css/administration.css',

        '@media (max-width: 767px)'

    ),

]


def create_static_test(filename, expected):

    def test(self):

        self.assertIn(

            expected,

            self.read_static(filename)

        )

    return test


for index, (

    name,

    filename,

    expected

) in enumerate(

    STATIC_CHECKS,

    start=41

):

    setattr(

        AdministrationFrontendTests,

        f'test_{index:02d}_{name}',

        create_static_test(

            filename,

            expected

        )

    )