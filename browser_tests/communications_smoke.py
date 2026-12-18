import json
import os
from uuid import uuid4

from datetime import datetime, timezone
from urllib.parse import urlparse, parse_qs

from playwright.sync_api import (
    sync_playwright,
    expect,
)


# ==================================================
# TEST CONFIGURATION
# ==================================================

BASE_URL = os.getenv(
    'BLOODLINK_BASE_URL',
    'http://127.0.0.1:8000'
)

NOTIFICATION_UUID = (
    '11111111-1111-4111-8111-111111111111'
)

SECOND_NOTIFICATION_UUID = (
    '22222222-2222-4222-8222-222222222222'
)

REQUEST_UUID = (
    '33333333-3333-4333-8333-333333333333'
)

REPORT_UUID = (
    '44444444-4444-4444-8444-444444444444'
)

NEW_REPORT_UUID = (
    '55555555-5555-4555-8555-555555555555'
)

NOW = datetime.now(
    timezone.utc
).isoformat()

checks = 0


# ==================================================
# TEST HELPERS
# ==================================================

def passed(label):

    global checks

    checks += 1

    print(f'PASS {checks}: {label}')


def reply(route, payload, status=200):

    route.fulfill(
        status=status,
        content_type='application/json',
        body=json.dumps(payload)
    )


def paginated(records):

    return {
        'count': len(records),
        'next': None,
        'previous': None,
        'results': records
    }


# ==================================================
# MOCK SESSION
# ==================================================

def prepare_session(context):

    marker = str(uuid4())

    context.add_init_script(f"""

        sessionStorage.removeItem(
            'bloodlink.refresh'
        );

        if (!localStorage.getItem(
            'bloodlink.browser-session'
        )) {{

            localStorage.setItem(
                'bloodlink.browser-session',
                '{marker}'
            );

        }}

    """)


# ==================================================
# MOCK API
# ==================================================

def create_mock_api(context, role='Requester'):

    state = {

        'role': role,

        'notifications': [
            {
                'uuid': NOTIFICATION_UUID,
                'title': 'Emergency blood request',
                'message': 'A+ Red Cells required.',
                'notification_type': 'Blood Request',
                'request_uuid': REQUEST_UUID,
                'is_read': False,
                'created_at': NOW
            },
            {
                'uuid': SECOND_NOTIFICATION_UUID,
                'title': 'Account verified',
                'message': 'Your account is verified.',
                'notification_type': 'Verification',
                'request_uuid': None,
                'is_read': False,
                'created_at': NOW
            }
        ],

        'reports': [
            {
                'uuid': REPORT_UUID,
                'title': 'Existing report',
                'description': 'Existing fictional report.',
                'status': 'Under Review',
                'request_uuid': REQUEST_UUID,
                'created_at': NOW,
                'reviewed_at': NOW
            }
        ],

        'last_report': None,

        'fail_notifications': False,

        'count_requests': 0
    }


    def handler(route):

        request = route.request

        parsed = urlparse(request.url)

        path = parsed.path

        filters = parse_qs(parsed.query)

        method = request.method


        # ==========================================
        # STRICT JSON PAYLOAD VALIDATION
        # ==========================================

        payload = {}

        if method in ['POST', 'PATCH', 'PUT']:

            try:

                payload = request.post_data_json

            except (ValueError, TypeError):

                return reply(
                    route,
                    {
                        'detail': 'Invalid JSON payload'
                    },
                    400
                )

            if not isinstance(payload, dict):

                error_message = (
                    'Expected a JSON object, '
                    f'got {type(payload).__name__}. '
                    'Check for double JSON encoding.'
                )

                print(f'ERROR: {error_message}')

                return reply(
                    route,
                    {'detail': error_message},
                    400
                )


        # ==========================================
        # AUTHENTICATION PROFILE
        # ==========================================

        if path == '/api/auth/profile/':

            return reply(route, {
                'user': {
                    'id': 1,
                    'username': 'testuser',
                    'role': state['role'],
                    'is_verified': True,
                    'is_active': True
                }
            })


        # ==========================================
        # BROWSER SESSION AUTHENTICATION
        # ==========================================

        # ==========================================
        # SECURE BROWSER AUTHENTICATION
        # ==========================================

        if path == '/api/auth/browser/csrf/':

            if method != 'GET':

                return reply(
                    route,
                    {'detail': 'Method not allowed.'},
                    405
                )

            return reply(route, {

                'csrf_token': 'mock-csrf-token'

            })


        if path == '/api/auth/browser/refresh/':

            if method != 'POST':

                return reply(
                    route,
                    {'detail': 'Method not allowed.'},
                    405
                )

            if request.headers.get(
                'x-csrftoken'
            ) != 'mock-csrf-token':

                return reply(
                    route,
                    {'detail': 'CSRF verification failed.'},
                    403
                )

            return reply(route, {

                'access': 'mock-access'

            })


        # ==========================================
        # UNREAD NOTIFICATION COUNT
        # ==========================================

        if path == (
            '/api/blood/notifications/unread-count/'
        ):

            state['count_requests'] += 1

            return reply(route, {
                'unread_count': sum(
                    not item['is_read']
                    for item in state['notifications']
                )
            })


        # ==========================================
        # MARK ALL NOTIFICATIONS AS READ
        # ==========================================

        if path == (
            '/api/blood/notifications/mark-all-read/'
        ):

            for item in state['notifications']:

                item['is_read'] = True

            return reply(route, {
                'message': 'All marked read'
            })


        # ==========================================
        # NOTIFICATION LIST AND FILTERING
        # ==========================================

        if path == '/api/blood/notifications/':

            if state['fail_notifications']:

                return reply(
                    route,
                    {
                        'detail':
                            'Notification service unavailable'
                    },
                    500
                )

            records = list(
                state['notifications']
            )

            category = filters.get(
                'notification_type',
                ['']
            )[0]

            read_status = filters.get(
                'is_read',
                ['']
            )[0]

            if category:

                records = [
                    item for item in records

                    if item['notification_type']
                    == category
                ]

            if read_status:

                records = [
                    item for item in records

                    if item['is_read']
                    == (read_status == 'true')
                ]

            return reply(
                route,
                paginated(records)
            )


        # ==========================================
        # NOTIFICATION DETAIL AND MUTATIONS
        # ==========================================

        if path.startswith(
            '/api/blood/notifications/'
        ):

            parts = path.strip('/').split('/')

            notification_id = parts[3]

            record = next(
                (
                    item
                    for item in state['notifications']

                    if item['uuid']
                    == notification_id
                ),
                None
            )

            if record is None:

                return reply(
                    route,
                    {'detail': 'Not found'},
                    404
                )


            # Mark read or unread.

            if path.endswith('/read/'):

                record['is_read'] = payload[
                    'is_read'
                ]

                return reply(route, {
                    'notification': record
                })


            # Delete notification.

            if path.endswith('/delete/'):

                state['notifications'].remove(
                    record
                )

                return route.fulfill(
                    status=204,
                    body=''
                )


            # Notification detail.

            return reply(route, record)


        # ==========================================
        # REPORT LIST AND SUBMISSION
        # ==========================================

        if path == '/api/blood/reports/':

            if method == 'POST':

                state['last_report'] = payload

                record = {
                    'uuid': NEW_REPORT_UUID,
                    'title': payload['title'],
                    'description': payload['description'],
                    'status': 'Pending',

                    'request_uuid': payload.get(
                        'blood_request_uuid'
                    ),

                    'created_at': NOW,
                    'reviewed_at': None
                }

                state['reports'].insert(
                    0,
                    record
                )

                return reply(
                    route,
                    {'report': record},
                    201
                )


            # Report status filtering.

            report_status = filters.get(
                'status',
                ['']
            )[0]

            records = [
                item for item in state['reports']

                if not report_status
                or item['status'] == report_status
            ]

            return reply(
                route,
                paginated(records)
            )


        # ==========================================
        # REPORT DETAIL
        # ==========================================

        if path.startswith(
            '/api/blood/reports/'
        ):

            report_id = path.strip('/').split('/')[3]

            record = next(
                (
                    item
                    for item in state['reports']

                    if item['uuid'] == report_id
                ),
                None
            )

            if record:

                return reply(route, record)

            return reply(
                route,
                {'detail': 'Not found'},
                404
            )


        # ==========================================
        # BLOOD REQUEST DETAIL
        # ==========================================

        if path == (
            f'/api/blood/requests/{REQUEST_UUID}/'
        ):

            return reply(route, {
                'uuid': REQUEST_UUID,
                'blood_group': 'A+',
                'blood_component': 'Red Cells',
                'status': 'Accepted'
            })


        # ==========================================
        # AUTHORIZED REPORT PARTICIPANTS
        # ==========================================

        if path.endswith('/report-participants/'):

            return reply(route, {
                'request_uuid': REQUEST_UUID,

                'participants': [
                    {
                        'id': 2,
                        'role': 'Donor',
                        'label': 'Donor participant #2'
                    },
                    {
                        'id': 3,
                        'role': 'Hospital',
                        'label': 'Hospital participant #3'
                    }
                ]
            })


        # ==========================================
        # UNKNOWN MOCK ENDPOINT
        # ==========================================

        return reply(
            route,
            {
                'detail': 'Mock endpoint not configured'
            },
            404
        )


    context.route(
        '**/api/**',
        handler
    )

    return state


# ==================================================
# MAIN BROWSER TESTS
# ==================================================

def run():

    with sync_playwright() as playwright:

        browser = playwright.chromium.launch(
            headless=True
        )

        context = browser.new_context()

        prepare_session(context)

        state = create_mock_api(context)

        page = context.new_page()


        # ==========================================
        # NOTIFICATION CENTER
        # ==========================================

        page.goto(
            f'{BASE_URL}/notifications/'
        )

        expect(
            page.locator('#communicationContent')
        ).to_be_visible()

        passed('Notification center loads')


        expect(
            page.locator('#unreadNotificationCount')
        ).to_have_text('2')

        passed('Unread count displayed')


        expect(
            page.locator('.notification-card')
        ).to_have_count(2)

        passed('Notification records rendered')


        expect(
            page.locator('.notification-emergency')
        ).to_have_count(1)

        passed('Emergency indicator rendered')


        expect(
            page.locator('.notification-unread')
        ).to_have_count(2)

        passed('Unread styling rendered')


        # ==========================================
        # NOTIFICATION DETAIL MODAL
        # ==========================================

        page.get_by_role(
            'button',
            name='View',
            exact=True
        ).first.click()

        expect(
            page.locator('#notificationModal')
        ).to_be_visible()

        passed('Notification detail modal opens')


        expect(
            page.locator('#notificationDetailMessage')
        ).to_have_text('A+ Red Cells required.')

        passed('Notification detail displayed')


        # ==========================================
        # CORRECTED REQUEST DETAIL DEEP LINK
        # ==========================================

        expect(
            page.locator('#notificationRequestLink')
        ).to_have_attribute(
            'href',
            f'/blood-requests/?request={REQUEST_UUID}'
        )

        passed('Linked request navigation available')


        # ==========================================
        # MARK NOTIFICATION READ
        # ==========================================

        expect(
            page.locator('#unreadNotificationCount')
        ).to_have_text('1')

        passed('Opening notification marks it read')


        page.locator(
            '#notificationModal .btn-close'
        ).click()

        expect(
            page.locator('#notificationModal')
        ).to_be_hidden()


        # ==========================================
        # MARK NOTIFICATION UNREAD
        # ==========================================

        page.get_by_role(
            'button',
            name='Mark unread',
            exact=True
        ).click()

        expect(
            page.locator('#unreadNotificationCount')
        ).to_have_text('2')

        passed('Mark unread updates count')


        # ==========================================
        # NOTIFICATION CATEGORY FILTER
        # ==========================================

        page.locator(
            '#notificationCategory'
        ).select_option('Verification')

        page.locator(
            '#notificationFilters button[type=submit]'
        ).click()

        expect(
            page.locator('.notification-card')
        ).to_have_count(1)

        passed('Category filter works')


        expect(
            page.locator('#notificationRecords')
        ).to_contain_text('Account verified')

        passed('Correct category returned')


        # ==========================================
        # NOTIFICATION READ STATUS FILTER
        # ==========================================

        page.locator(
            '#notificationCategory'
        ).select_option('')

        page.locator(
            '#notificationReadFilter'
        ).select_option('true')

        page.locator(
            '#notificationFilters button[type=submit]'
        ).click()

        expect(
            page.locator('#communicationEmpty')
        ).to_be_visible()

        passed('Empty read filter state')


        page.locator(
            '#notificationReadFilter'
        ).select_option('')

        page.locator(
            '#notificationFilters button[type=submit]'
        ).click()

        expect(
            page.locator('.notification-card')
        ).to_have_count(2)


        # ==========================================
        # MARK ALL NOTIFICATIONS AS READ
        # ==========================================

        page.locator('#markAllRead').click()

        expect(
            page.locator('#unreadNotificationCount')
        ).to_have_text('0')

        passed('Mark all as read works')


        expect(
            page.locator('.notification-unread')
        ).to_have_count(0)

        passed('Unread styling removed')


        expect(
            page.locator('#markAllRead')
        ).to_be_disabled()

        passed('Mark all disabled when count is zero')


        # ==========================================
        # NOTIFICATION DELETION CONFIRMATION
        # ==========================================

        page.get_by_role(
            'button',
            name='Delete',
            exact=True
        ).first.click()

        expect(
            page.locator('#deleteNotificationModal')
        ).to_be_visible()

        passed('Deletion requires confirmation')


        page.locator(
            '#deleteNotificationModal .btn-close'
        ).click()

        expect(
            page.locator('#deleteNotificationModal')
        ).to_be_hidden()

        assert len(state['notifications']) == 2

        passed('Cancelling deletion preserves record')


        # ==========================================
        # CONFIRMED NOTIFICATION DELETION
        # ==========================================

        page.get_by_role(
            'button',
            name='Delete',
            exact=True
        ).first.click()

        page.locator(
            '#confirmDeleteNotification'
        ).click()

        expect(
            page.locator('.notification-card')
        ).to_have_count(1)

        passed('Confirmed deletion removes notification')


        assert len(state['notifications']) == 1

        passed('Deletion API called')


        # ==========================================
        # NOTIFICATION API ERROR HANDLING
        # ==========================================

        state['fail_notifications'] = True

        page.locator(
            '#notificationFilters button[type=submit]'
        ).click()

        expect(
            page.locator('#communicationMessage')
        ).to_be_visible()

        passed('Notification API error displayed')

        state['fail_notifications'] = False


        # ==========================================
        # REPORT HISTORY
        # ==========================================

        page.goto(f'{BASE_URL}/reports/')

        expect(
            page.locator('#communicationContent')
        ).to_be_visible()

        passed('Report history loads')


        expect(
            page.locator('#reportRecords')
        ).to_contain_text('Under Review')

        passed('Report status rendered')


        # ==========================================
        # REPORT DETAIL AND TIMELINE
        # ==========================================

        page.get_by_role(
            'button',
            name='View details',
            exact=True
        ).click()

        expect(
            page.locator('#reportDetailModal')
        ).to_be_visible()

        passed('Report detail modal opens')


        expect(
            page.locator('#reportTimeline')
        ).to_contain_text('Administrative review')

        passed('Report timeline displayed')


        page.locator(
            '#reportDetailModal .btn-close'
        ).click()

        expect(
            page.locator('#reportDetailModal')
        ).to_be_hidden()


        # ==========================================
        # REPORT SUBMISSION FORM
        # ==========================================

        page.locator('#openReportForm').click()

        expect(
            page.locator('#reportFormModal')
        ).to_be_visible()

        passed('Report submission modal opens')


        # ==========================================
        # SHORT TITLE VALIDATION
        # ==========================================

        page.locator('#reportTitle').fill('Bad')

        page.locator('#reportDescription').fill(
            'Fictional report description.'
        )

        page.locator('#reportConfirmation').check()

        page.locator('#submitReport').click()

        assert state['last_report'] is None

        passed('Short report title rejected')


        # ==========================================
        # REPORT CONFIRMATION VALIDATION
        # ==========================================

        page.locator('#reportTitle').fill(
            'Incorrect request information'
        )

        page.locator('#reportConfirmation').uncheck()

        page.locator('#submitReport').click()

        assert state['last_report'] is None

        passed('Report confirmation required')


        # ==========================================
        # GENERAL REPORT SUBMISSION
        # ==========================================

        page.locator('#reportConfirmation').check()

        page.locator('#submitReport').click()

        expect(
            page.locator('#reportFormModal')
        ).to_be_hidden()

        passed('General report submitted')


        expect(
            page.locator('#reportRecords')
        ).to_contain_text('Pending')

        passed('New report displays Pending status')


        assert (
            'reported_user_id'
            not in state['last_report']
        )

        passed('General report omits participant ID')


        # ==========================================
        # REQUEST-LINKED REPORT DEEP LINK
        # ==========================================

        page.goto(
            f'{BASE_URL}/reports/?request={REQUEST_UUID}'
        )

        expect(
            page.locator('#reportFormModal')
        ).to_be_visible()

        passed('Request-linked report deep link opens')


        # ==========================================
        # AUTHORIZED PARTICIPANT LOADING
        # ==========================================

        expect(
            page.locator('#reportedParticipant option')
        ).to_have_count(3)

        passed('Authorized participants loaded')


        page.locator(
            '#reportedParticipant'
        ).select_option('2')


        # ==========================================
        # PARTICIPANT-SPECIFIC REPORT
        # ==========================================

        page.locator('#reportTitle').fill(
            'Participant communication concern'
        )

        page.locator('#reportDescription').fill(
            'Fictional participant report for testing.'
        )

        page.locator('#reportConfirmation').check()

        page.locator('#submitReport').click()

        expect(
            page.locator('#reportFormModal')
        ).to_be_hidden()

        passed('Participant-specific report submitted')


        assert (
            state['last_report']['reported_user_id']
            == 2
        )

        passed('Authorized participant ID submitted')


        assert (
            state['last_report']['blood_request_uuid']
            == REQUEST_UUID
        )

        passed('Request UUID submitted')


        # ==========================================
        # REPORT STATUS FILTERING
        # ==========================================

        page.locator(
            '#reportStatusFilter'
        ).select_option('Under Review')

        page.locator(
            '#reportFilters button[type=submit]'
        ).click()

        expect(
            page.locator('.report-card')
        ).to_have_count(1)

        passed('Report status filtering works')

        context.close()


        # ==========================================
        # ADMIN REPORT SUBMISSION RESTRICTION
        # ==========================================

        admin_context = browser.new_context()

        prepare_session(admin_context)

        create_mock_api(
            admin_context,
            role='ADMIN'
        )

        admin_page = admin_context.new_page()

        admin_page.goto(f'{BASE_URL}/reports/')

        expect(
            admin_page.locator('#communicationMessage')
        ).to_be_visible()

        expect(
            admin_page.locator('#openReportForm')
        ).to_be_hidden()

        passed('Admin user report submission blocked')

        admin_context.close()


        # ==========================================
        # MOBILE RESPONSIVENESS
        # ==========================================

        mobile_context = browser.new_context(
            viewport={
                'width': 390,
                'height': 844
            },
            is_mobile=True,
            has_touch=True
        )

        prepare_session(mobile_context)

        create_mock_api(mobile_context)

        mobile_page = mobile_context.new_page()


        # ==========================================
        # MOBILE NOTIFICATION CENTER
        # ==========================================

        mobile_page.goto(
            f'{BASE_URL}/notifications/'
        )

        expect(
            mobile_page.locator('#communicationContent')
        ).to_be_visible()

        passed('Mobile notification center loads')


        assert mobile_page.evaluate("""
            document.documentElement.scrollWidth
            <= window.innerWidth + 1
        """)

        passed('Mobile notification layout fits viewport')


        # ==========================================
        # MOBILE REPORT PAGE
        # ==========================================

        mobile_page.goto(
            f'{BASE_URL}/reports/'
        )

        expect(
            mobile_page.locator('#communicationContent')
        ).to_be_visible()

        passed('Mobile report page loads')


        assert mobile_page.evaluate("""
            document.documentElement.scrollWidth
            <= window.innerWidth + 1
        """)

        passed('Mobile report layout fits viewport')


        # ==========================================
        # CLEANUP
        # ==========================================

        mobile_context.close()

        browser.close()


    print(
        f'\nAll {checks} communication browser checks passed.'
    )


if __name__ == '__main__':

    run()