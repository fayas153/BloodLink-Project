from pathlib import Path

from django.test import SimpleTestCase
from django.urls import reverse, resolve
from django.contrib.staticfiles import finders

from frontend.views import (
    NotificationsPageView,
    ReportsPageView,
)


class CommunicationFrontendTests(SimpleTestCase):

    def setUp(self):
        self.notifications_url = reverse(
            'frontend:notifications'
        )

        self.reports_url = reverse(
            'frontend:reports'
        )

    def read_static(self, filename):
        path = finders.find(filename)

        self.assertIsNotNone(path)

        return Path(path).read_text(
            encoding='utf-8'
        )

    def test_01_notifications_page_loads(self):
        response = self.client.get(
            self.notifications_url
        )

        self.assertEqual(
            response.status_code,
            200
        )

    def test_02_reports_page_loads(self):
        response = self.client.get(
            self.reports_url
        )

        self.assertEqual(
            response.status_code,
            200
        )

    def test_03_notifications_view(self):
        self.assertEqual(
            resolve(
                self.notifications_url
            ).func.view_class,

            NotificationsPageView
        )

    def test_04_reports_view(self):
        self.assertEqual(
            resolve(
                self.reports_url
            ).func.view_class,

            ReportsPageView
        )

    def test_05_notifications_template(self):
        self.assertTemplateUsed(
            self.client.get(
                self.notifications_url
            ),
            'frontend/pages/notifications.html'
        )

    def test_06_reports_template(self):
        self.assertTemplateUsed(
            self.client.get(
                self.reports_url
            ),
            'frontend/pages/reports.html'
        )


TEMPLATE_CHECKS = [
    (
        'notification_records',
        'notifications',
        'id="notificationRecords"'
    ),
    (
        'unread_counter',
        'notifications',
        'id="unreadNotificationCount"'
    ),
    (
        'mark_all_read',
        'notifications',
        'id="markAllRead"'
    ),
    (
        'category_filter',
        'notifications',
        'id="notificationCategory"'
    ),
    (
        'read_filter',
        'notifications',
        'id="notificationReadFilter"'
    ),
    (
        'notification_detail_modal',
        'notifications',
        'id="notificationModal"'
    ),
    (
        'notification_detail_message',
        'notifications',
        'id="notificationDetailMessage"'
    ),
    (
        'notification_delete_modal',
        'notifications',
        'id="deleteNotificationModal"'
    ),
    (
        'notification_delete_confirmation',
        'notifications',
        'id="confirmDeleteNotification"'
    ),
    (
        'notification_request_link',
        'notifications',
        'id="notificationRequestLink"'
    ),
    (
        'notification_empty_state',
        'notifications',
        'id="communicationEmpty"'
    ),
    (
        'notification_loading_state',
        'notifications',
        'id="communicationLoading"'
    ),
    (
        'notification_pagination',
        'notifications',
        'id="communicationPagination"'
    ),
    (
        'notification_error_state',
        'notifications',
        'id="communicationMessage"'
    ),
    (
        'report_form',
        'reports',
        'id="reportForm"'
    ),
    (
        'report_title',
        'reports',
        'id="reportTitle"'
    ),
    (
        'report_description',
        'reports',
        'id="reportDescription"'
    ),
    (
        'report_character_count',
        'reports',
        'id="reportCharacterCount"'
    ),
    (
        'report_type',
        'reports',
        'id="reportType"'
    ),
    (
        'report_request_uuid',
        'reports',
        'id="reportRequestUuid"'
    ),
    (
        'report_participant_selection',
        'reports',
        'id="reportedParticipant"'
    ),
    (
        'report_confirmation',
        'reports',
        'id="reportConfirmation"'
    ),
    (
        'report_status_filter',
        'reports',
        'id="reportStatusFilter"'
    ),
    (
        'report_records',
        'reports',
        'id="reportRecords"'
    ),
    (
        'report_detail_modal',
        'reports',
        'id="reportDetailModal"'
    ),
    (
        'report_timeline',
        'reports',
        'id="reportTimeline"'
    ),
]


def create_template_test(route_name, expected):

    def test(self):
        response = self.client.get(
            reverse(f'frontend:{route_name}')
        )

        self.assertContains(
            response,
            expected
        )

    return test


for index, (
    name,
    route_name,
    expected
) in enumerate(TEMPLATE_CHECKS, start=7):

    setattr(
        CommunicationFrontendTests,

        f'test_{index:02d}_{name}',

        create_template_test(
            route_name,
            expected
        )
    )


STATIC_CHECKS = [
    (
        'central_api_client',
        'js/modules/communications-api.js',
        'from "../api.js"'
    ),
    (
        'unread_count_endpoint',
        'js/modules/communications-api.js',
        'notifications/unread-count/'
    ),
    (
        'notification_polling_interval',
        'js/modules/notification-counter.js',
        '30000'
    ),
    (
        'notification_polling_cleanup',
        'js/modules/notification-counter.js',
        'clearInterval'
    ),
    (
        'emergency_indicator',
        'js/modules/notifications.js',
        'notification-emergency'
    ),
    (
        'participant_api_integration',
        'js/modules/communications-api.js',
        'report-participants/'
    ),
    (
        'safe_text_rendering',
        'js/modules/communications-ui.js',
        'textContent'
    ),
    (
        'communication_stylesheet',
        'css/communications.css',
        '@media (max-width: 767px)'
    ),
]


def create_static_test(filename, expected):

    def test(self):
        source = self.read_static(filename)

        self.assertIn(
            expected,
            source
        )

    return test


for index, (
    name,
    filename,
    expected
) in enumerate(STATIC_CHECKS, start=33):

    setattr(
        CommunicationFrontendTests,

        f'test_{index:02d}_{name}',

        create_static_test(
            filename,
            expected
        )
    )