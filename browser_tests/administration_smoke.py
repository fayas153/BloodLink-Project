import json
import os

from datetime import datetime, timezone
from urllib.parse import urlparse, parse_qs
from uuid import uuid4

from playwright.sync_api import (
    sync_playwright,
    expect,
)


BASE_URL = os.getenv(

    'BLOODLINK_BASE_URL',

    'http://127.0.0.1:8000'

)

REPORT_UUID = '11111111-1111-4111-8111-111111111111'

AUDIT_UUID = '22222222-2222-4222-8222-222222222222'

NOW = datetime.now(timezone.utc).isoformat()

checks = 0


def passed(label):

    global checks

    checks += 1

    print(f'PASS {checks}: {label}')


def reply(route, data, status=200):

    route.fulfill(

        status=status,

        content_type='application/json',

        body=json.dumps(data)

    )


def page_data(records):

    return {

        'count': len(records),

        'next': None,

        'previous': None,

        'results': records

    }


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


def chart():

    return {

        'labels': ['First', 'Second'],

        'datasets': [

            {

                'label': 'Total',

                'data': [5, 8]

            }

        ]

    }


def dashboard():

    return {

        'generated_at': NOW,

        'users': {

            'total_users': 20,

            'chart': chart()

        },

        'institutions': {

            'chart': chart()

        },

        'donors': {

            'verified_donors': 10,

            'available_donors': 8,

            'chart': chart()

        },

        'blood_requests': {

            'total_requests': 15,

            'emergency_requests': 3,

            'status_chart': chart(),

            'urgency_chart': chart()

        },

        'inventory': {

            'blood_group_chart': chart(),

            'component_chart': chart()

        },

        'donations': {

            'completed_donations': 7,

            'verified_fulfilled_units': 9,

            'chart': chart()

        },

        'reports': {

            'pending_reports': 1,

            'chart': chart()

        },

        'monthly_activity': chart()

    }


def mock_api(context, role='ADMIN', staff=True):

    state = {

        'users': [

            {

                'id': 1,

                'username': 'admin',

                'role': 'ADMIN',

                'is_staff': True,

                'is_superuser': True,

                'is_verified': True,

                'is_active': True

            },

            {

                'id': 2,

                'username': 'donor01',

                'role': 'Donor',

                'is_staff': False,

                'is_superuser': False,

                'is_verified': False,

                'is_active': True,

                'email': 'donor@example.com'

            },

            {

                'id': 3,

                'username': 'hospital01',

                'role': 'Hospital',

                'is_staff': False,

                'is_superuser': False,

                'is_verified': False,

                'is_active': True

            }

        ],

        'report': {

            'uuid': REPORT_UUID,

            'title': 'Incorrect request information',

            'description': 'Fictional report for testing.',

            'status': 'Pending',

            'reported_by_id': 2,

            'reported_user_id': 3,

            'created_at': NOW,

            'admin_remarks': ''

        },

        'audits': [],

        'last_filters': {},

        'fail_dashboard': False,

        'mutation_count': 0

    }


    def add_audit(action, target, previous, new):

        state['audits'].append({

            'uuid': str(uuid4()),

            'action': action,

            'actor_id': 1,

            'target_type': 'Test resource',

            'target_identifier': str(target),

            'previous_value': previous,

            'new_value': new,

            'created_at': NOW

        })


    def handler(route):

        request = route.request

        parsed = urlparse(request.url)

        path = parsed.path

        filters = parse_qs(parsed.query)

        method = request.method

        payload = {}

        if method in ['POST', 'PATCH', 'PUT']:

            try:

                payload = request.post_data_json

            except (ValueError, TypeError):

                print(
                    f'ERROR: Invalid JSON payload: {path}'
                )

                return reply(

                    route,

                    {'detail': 'Invalid JSON payload.'},

                    400

                )

            if not isinstance(payload, dict):

                print(
                    f'ERROR: Expected JSON object: {path}'
                )

                return reply(

                    route,

                    {
                        'detail':
                            'Expected a dictionary, not a string.'
                    },

                    400

                )


        if path == '/api/auth/profile/':

            return reply(route, {

                'user': {

                    'id': 1,

                    'username': 'testadmin',

                    'role': role,

                    'is_staff': staff,

                    'is_active': True

                }

            })


        # Secure browser authentication mocks.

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


        if path == '/api/blood/notifications/unread-count/':

            return reply(route, {

                'unread_count': 0

            })


        if '/admin/' in path:

            if role != 'ADMIN' or not staff:

                return reply(

                    route,

                    {'detail': 'Permission denied'},

                    403

                )


        if path == '/api/blood/admin/dashboard/':

            state['last_filters'] = filters

            if state['fail_dashboard']:

                return reply(

                    route,

                    {'detail': 'Analytics unavailable'},

                    500

                )

            return reply(route, {

                'dashboard': dashboard()

            })


        if path == '/api/auth/admin/users/':

            records = list(state['users'])

            selected_role = filters.get(

                'role', ['']

            )[0]

            search = filters.get(

                'search', ['']

            )[0].lower()

            if selected_role:

                records = [

                    user for user in records

                    if user['role'] == selected_role

                ]

            if search:

                records = [

                    user for user in records

                    if search in user['username'].lower()

                ]

            for key in ['is_verified', 'is_active']:

                value = filters.get(key, [''])[0]

                if value:

                    records = [

                        user for user in records

                        if user[key] == (value == 'true')

                    ]

            return reply(route, page_data(records))


        if path.startswith('/api/auth/admin/users/'):

            parts = path.strip('/').split('/')

            user_id = int(parts[4])

            user = next(

                (

                    user for user in state['users']

                    if user['id'] == user_id

                ),

                None

            )

            if user is None:

                return reply(route, {}, 404)

            if method == 'PATCH':

                if user['role'] == 'ADMIN':

                    return reply(

                        route,

                        {'detail': 'Protected account'},

                        400

                    )

                key = (

                    'is_verified'

                    if path.endswith('/verify/')

                    else 'is_active'

                )

                previous = user[key]

                user[key] = payload[key]

                state['mutation_count'] += 1

                add_audit(

                    'Account Verification'

                    if key == 'is_verified'

                    else 'Account Status',

                    user_id,

                    previous,

                    user[key]

                )

            return reply(route, {'user': user})


        if path == '/api/blood/admin/reports/':

            records = [state['report']]

            selected_status = filters.get(

                'status', ['']

            )[0]

            if selected_status:

                records = [

                    report for report in records

                    if report['status'] == selected_status

                ]

            return reply(route, page_data(records))


        if path.startswith('/api/blood/admin/reports/'):

            report = state['report']

            if path.endswith('/review/'):

                previous = report['status']

                transitions = {

                    'Pending': ['Under Review'],

                    'Under Review': ['Resolved', 'Rejected'],

                    'Resolved': [],

                    'Rejected': []

                }

                if payload['status'] not in transitions[previous]:

                    return reply(

                        route,

                        {'detail': 'Invalid transition'},

                        400

                    )

                report['status'] = payload['status']

                report['admin_remarks'] = payload['admin_remarks']

                state['mutation_count'] += 1

                add_audit(

                    'Report Review',

                    REPORT_UUID,

                    previous,

                    report['status']

                )

            return reply(route, {'report': report})


        if path == '/api/auth/admin/audit-logs/':

            records = list(state['audits'])

            action = filters.get('action', [''])[0]

            if action:

                records = [

                    record for record in records

                    if record['action'] == action

                ]

            return reply(route, page_data(records))


        if path.startswith('/api/auth/admin/audit-logs/'):

            audit_uuid = path.strip('/').split('/')[-1]

            record = next(

                (

                    item for item in state['audits']

                    if item['uuid'] == audit_uuid

                ),

                None

            )

            if record is None:

                return reply(

                    route,

                    {'detail': 'Audit record not found.'},

                    404

                )

            return reply(route, record)


        return reply(

            route,

            {'detail': 'Mock endpoint unavailable'},

            404

        )


    context.route('**/api/**', handler)

    return state


def confirm_action(page, remarks=None):

    expect(

        page.locator('#adminConfirmModal')

    ).to_be_visible()

    if remarks is not None:

        page.locator('#adminRemarks').fill(remarks)

    page.locator('#adminActionConfirmation').check()

    page.locator('#adminConfirmAction').click()

    expect(

        page.locator('#adminConfirmModal')

    ).to_be_hidden()

    expect(

        page.locator('#adminSectionLoading')

    ).to_be_hidden()


def run():

    with sync_playwright() as playwright:

        browser = playwright.chromium.launch(

            headless=True

        )

        context = browser.new_context()

        prepare_session(context)

        state = mock_api(context)

        page = context.new_page()

        page.goto(f'{BASE_URL}/administration/')

        expect(

            page.locator('#adminWorkspace')

        ).to_be_visible()

        passed('Administrator workspace loads')

        expect(

            page.locator('.admin-stat-card')

        ).to_have_count(8)

        passed('Eight statistics cards rendered')

        expect(

            page.locator('#adminStatistics')

        ).to_contain_text('Registered users')

        passed('User statistics rendered')

        expect(

            page.locator('.admin-chart-panel')

        ).to_have_count(10)

        passed('Ten analytics panels rendered')

        expect(

            page.locator('#monthlyActivityChart')

        ).to_be_visible()

        passed('Monthly activity chart rendered')

        page.locator('#analyticsGroup').select_option('A+')

        page.locator('#analyticsMonths').select_option('12')

        page.locator(

            '#analyticsFilters button[type=submit]'

        ).click()

        expect(

            page.locator('#adminSectionLoading')

        ).to_be_hidden()

        assert state['last_filters']['blood_group'] == ['A+']

        passed('Blood group filter submitted')

        assert state['last_filters']['months'] == ['12']

        passed('Monthly period filter submitted')

        page.locator('#analyticsStart').fill('2026-11-30')

        page.locator('#analyticsEnd').fill('2026-11-01')

        page.locator(

            '#analyticsFilters button[type=submit]'

        ).click()

        expect(

            page.locator('#adminMessage')

        ).to_contain_text('Start date')

        passed('Invalid date range rejected')

        page.locator(

            '[data-admin-section="users"]'

        ).click()

        expect(

            page.locator('#adminUserRecords tr')

        ).to_have_count(3)

        passed('User management loads')

        admin_row = page.locator(

            '#adminUserRecords tr'

        ).filter(has_text='admin')

        expect(admin_row).to_contain_text('Protected')

        passed('Administrator account protected')

        expect(

            admin_row.get_by_role(

                'button',

                name='Deactivate',

                exact=True

            )

        ).to_have_count(0)

        passed('Administrator deactivation unavailable')

        page.locator('#userRole').select_option('Donor')

        page.locator(

            '#userFilters button[type=submit]'

        ).click()

        expect(

            page.locator('#adminUserRecords tr')

        ).to_have_count(1)

        passed('Role filtering works')

        expect(

            page.locator('#adminUserRecords')

        ).to_contain_text('donor01')

        passed('Correct donor returned')

        page.get_by_role(

            'button',

            name='View',

            exact=True

        ).click()

        expect(

            page.locator('#adminDetailModal')

        ).to_be_visible()

        passed('User details open')

        expect(

            page.locator('#adminDetailBody')

        ).to_contain_text('donor@example.com')

        passed('Authorized account details displayed')

        page.locator(

            '#adminDetailModal .btn-close'

        ).click()

        expect(

            page.locator('#adminDetailModal')

        ).to_be_hidden()

        page.get_by_role(

            'button',

            name='Verify account',

            exact=True

        ).click()

        expect(

            page.locator('#adminConfirmModal')

        ).to_be_visible()

        passed('Verification requires confirmation')

        page.locator(

            '#adminConfirmModal .btn-close'

        ).click()

        expect(

            page.locator('#adminConfirmModal')

        ).to_be_hidden()

        assert state['mutation_count'] == 0

        passed('Cancelled verification preserves account')

        page.get_by_role(

            'button',

            name='Verify account',

            exact=True

        ).click()

        confirm_action(page)

        expect(

            page.locator('#adminUserRecords')

        ).to_contain_text('Revoke verification')

        passed('Account verification succeeds')

        assert state['users'][1]['is_verified'] is True

        passed('Verification payload applied')

        page.get_by_role(

            'button',

            name='Deactivate',

            exact=True

        ).click()

        confirm_action(page)

        expect(

            page.locator('#adminUserRecords')

        ).to_contain_text('Inactive')

        passed('Account deactivation succeeds')

        page.get_by_role(

            'button',

            name='Activate',

            exact=True

        ).click()

        confirm_action(page)

        assert state['users'][1]['is_active'] is True

        passed('Account reactivation succeeds')

        page.locator('#userSearch').fill('not-found')

        page.locator(

            '#userFilters button[type=submit]'

        ).click()

        expect(

            page.locator('#adminEmpty')

        ).to_be_visible()

        passed('Empty user search state')

        page.locator(

            '[data-admin-section="reports"]'

        ).click()

        expect(

            page.locator('#adminReportRecords')

        ).to_contain_text('Pending')

        passed('Report management loads')

        expect(

            page.locator('#adminReportRecords').get_by_role(

                'button',

                name='Resolved',

                exact=True

            )

        ).to_have_count(0)

        passed('Invalid direct resolution unavailable')

        page.get_by_role(

            'button',

            name='View details',

            exact=True

        ).click()

        expect(

            page.locator('#adminDetailModal')

        ).to_be_visible()

        passed('Report details open')

        page.locator(

            '#adminDetailModal .btn-close'

        ).click()

        expect(

            page.locator('#adminDetailModal')

        ).to_be_hidden()

        page.get_by_role(

            'button',

            name='Under Review',

            exact=True

        ).click()

        expect(

            page.locator('#adminRemarks')

        ).to_be_visible()

        passed('Administrative remarks required')

        confirm_action(

            page,

            'Investigating fictional report.'

        )

        expect(

            page.locator('#adminReportRecords')

        ).to_contain_text('Under Review')

        passed('Report enters review')

        page.get_by_role(

            'button',

            name='Resolved',

            exact=True

        ).click()

        confirm_action(

            page,

            'Fictional issue resolved.'

        )

        expect(

            page.locator('#adminReportRecords')

        ).to_contain_text('Resolved')

        passed('Report resolution succeeds')

        expect(

            page.locator('#adminReportRecords').get_by_role(

                'button',

                name='Rejected',

                exact=True

            )

        ).to_have_count(0)

        passed('Terminal report protected')

        page.locator(

            '[data-admin-section="audit"]'

        ).click()

        expect(

            page.locator('#adminAuditRecords tr')

        ).to_have_count(5)

        passed('Audit history displayed')

        page.get_by_role(

            'button',

            name='View audit',

            exact=True

        ).first.click()

        expect(

            page.locator('#adminDetailBody')

        ).to_contain_text('Previous value')

        passed('Audit previous value displayed')

        expect(

            page.locator('#adminDetailBody')

        ).to_contain_text('New value')

        passed('Audit new value displayed')

        page.locator(

            '#adminDetailModal .btn-close'

        ).click()

        expect(

            page.locator('#adminDetailModal')

        ).to_be_hidden()

        page.locator('#auditAction').select_option('Report Review')

        page.locator(

            '#auditFilters button[type=submit]'

        ).click()

        expect(

            page.locator('#adminAuditRecords tr')

        ).to_have_count(2)

        passed('Audit action filtering works')

        state['fail_dashboard'] = True

        page.locator(

            '[data-admin-section="overview"]'

        ).click()

        page.locator('#analyticsStart').fill('')

        page.locator('#analyticsEnd').fill('')

        page.locator(

            '#analyticsFilters button[type=submit]'

        ).click()

        expect(

            page.locator('#adminMessage')

        ).to_be_visible()

        passed('Analytics API failure handled')

        context.close()


        for role in [

            'Donor',

            'Requester',

            'Hospital',

            'Blood Bank'

        ]:

            denied_context = browser.new_context()

            prepare_session(denied_context)

            mock_api(

                denied_context,

                role=role,

                staff=False

            )

            denied_page = denied_context.new_page()

            denied_page.goto(

                f'{BASE_URL}/administration/'

            )

            expect(

                denied_page.locator('#adminAccessDenied')

            ).to_be_visible()

            expect(

                denied_page.locator('#adminWorkspace')

            ).to_be_hidden()

            passed(f'{role} administration access denied')

            denied_context.close()


        mobile_context = browser.new_context(

            viewport={

                'width': 390,

                'height': 844

            },

            is_mobile=True,

            has_touch=True

        )

        prepare_session(mobile_context)

        mock_api(mobile_context)

        mobile_page = mobile_context.new_page()

        mobile_page.goto(

            f'{BASE_URL}/administration/'

        )

        expect(

            mobile_page.locator('#adminWorkspace')

        ).to_be_visible()

        passed('Mobile administrator workspace loads')

        expect(

            mobile_page.locator('.admin-stat-card')

        ).to_have_count(8)

        passed('Mobile statistics displayed')

        assert mobile_page.evaluate("""

            document.documentElement.scrollWidth

            <= window.innerWidth + 1

        """)

        passed('Mobile overview fits viewport')

        mobile_page.locator(

            '[data-admin-section="users"]'

        ).click()

        expect(

            mobile_page.locator('#adminUserRecords tr')

        ).to_have_count(3)

        passed('Mobile user management loads')

        assert mobile_page.evaluate("""

            document.documentElement.scrollWidth

            <= window.innerWidth + 1

        """)

        passed('Mobile user table remains responsive')

        mobile_context.close()

        browser.close()


    print(

        f'\\nAll {checks} administration browser checks passed.'

    )


if __name__ == '__main__':

    run()