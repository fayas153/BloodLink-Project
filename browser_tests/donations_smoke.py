
import json
import os
from uuid import uuid4

from datetime import date, timedelta
from urllib.parse import urlparse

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

DONOR_UUID = '11111111-1111-4111-8111-111111111111'
REQUEST_UUID = '22222222-2222-4222-8222-222222222222'
DONATION_UUID = '33333333-3333-4333-8333-333333333333'
HOSPITAL_UUID = '44444444-4444-4444-8444-444444444444'

TODAY = date.today().isoformat()

FUTURE = (
    date.today() + timedelta(days=5)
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
# MOCK API
# ==================================================

def create_mock_api(
    context,
    role='Hospital',
    verified=True
):

    state = {
        'role': role,
        'verified': verified,
        'status': 'Scheduled',
        'fulfilled': 0,
        'request_status': 'In Progress',
        'records': [],
        'last_payload': None
    }

    def donation():
        return {
            'uuid': DONATION_UUID,
            'donor_uuid': DONOR_UUID,
            'request_uuid': REQUEST_UUID,
            'institution_name': 'Test Hospital',
            'institution_type': 'Hospital',
            'blood_group': 'A+',
            'blood_component': 'Red Cells',
            'units_donated': 2,
            'donation_date': TODAY,
            'status': state['status'],
            'is_verified': (
                state['status'] == 'Completed'
            ),
            'verified_at': (
                TODAY
                if state['status'] == 'Completed'
                else None
            )
        }

    def handler(route):

        request = route.request

        path = urlparse(request.url).path

        method = request.method

        # ==========================================
        # NORMALIZE REQUEST PAYLOAD
        # ==========================================

                # ==========================================
        # VALIDATE REQUEST PAYLOAD
        # ==========================================

        payload = {}

        if method in ['POST', 'PATCH', 'PUT']:

            payload = request.post_data_json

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
                    'is_verified': state['verified'],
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
        # DONATION SUMMARY
        # ==========================================

        if path == '/api/blood/donations/summary/':

            return reply(route, {
                'total_donations': 1,

                'scheduled_donations': int(
                    state['status'] == 'Scheduled'
                ),

                'completed_donations': int(
                    state['status'] == 'Completed'
                ),

                'cancelled_donations': int(
                    state['status'] == 'Cancelled'
                ),

                'total_verified_units': (
                    2
                    if state['status'] == 'Completed'
                    else 0
                )
            })

        # ==========================================
        # DONATION LIST AND CREATION
        # ==========================================

        if path == '/api/blood/donations/':

            if method == 'POST':

                state['last_payload'] = payload

                state['status'] = 'Scheduled'

                return reply(
                    route,
                    {'donation': donation()},
                    201
                )

            return reply(
                route,
                paginated([donation()])
            )

        # ==========================================
        # DONATION COMPLETION
        # ==========================================

        if path.endswith('/complete/'):

            if not payload.get(
                'medical_screening_confirmed'
            ):

                return reply(
                    route,
                    {'detail': 'Screening required'},
                    400
                )

            state['last_payload'] = payload

            state['status'] = 'Completed'

            return reply(route, {
                'donation': donation()
            })

        # ==========================================
        # DONATION CANCELLATION
        # ==========================================

        if path.endswith('/cancel/'):

            if not payload.get('remarks'):

                return reply(
                    route,
                    {'detail': 'Remarks required'},
                    400
                )

            state['last_payload'] = payload

            state['status'] = 'Cancelled'

            return reply(route, {
                'donation': donation()
            })

        # ==========================================
        # AUTHORIZED DONOR LIST
        # ==========================================

        if path == '/api/blood/donors/':

            return reply(route, paginated([
                {
                    'uuid': DONOR_UUID,
                    'blood_group': 'A+',
                    'city': 'Test City',
                    'is_available': True,
                    'is_verified': True
                },
                {
                    'uuid': (
                        '55555555-5555-4555-8555-555555555555'
                    ),
                    'blood_group': 'O+',
                    'is_available': False,
                    'is_verified': True
                }
            ]))

        # ==========================================
        # DONOR DONATION HISTORY
        # ==========================================

        if path == '/api/blood/donors/me/donations/':

            return reply(
                route,
                paginated([donation()])
            )

        # ==========================================
        # DONOR ELIGIBILITY
        # ==========================================

        if path == '/api/blood/donors/me/eligibility/':

            return reply(route, {
                'is_eligible': False,
                'last_donation_date': TODAY,
                'is_available': False,
                'reasons': [
                    'Medical review required'
                ]
            })

        # ==========================================
        # CURRENT HOSPITAL
        # ==========================================

        if path == '/api/blood/hospitals/me/':

            return reply(route, {
                'uuid': HOSPITAL_UUID,
                'name': 'Test Hospital'
            })

        # ==========================================
        # BLOOD REQUEST DETAILS
        # ==========================================

        if path == (
            f'/api/blood/requests/{REQUEST_UUID}/'
        ):

            return reply(route, {
                'uuid': REQUEST_UUID,
                'hospital': HOSPITAL_UUID,
                'hospital_name': 'Test Hospital',
                'blood_group': 'A+',
                'blood_component': 'Red Cells',
                'units_required': 2,
                'required_date': FUTURE + 'T12:00:00',
                'status': state['request_status']
            })

        # ==========================================
        # DONOR RESPONSES
        # ==========================================

        if path.endswith('/responses/'):

            return reply(route, paginated([
                {
                    'donor_uuid': DONOR_UUID,
                    'blood_group': 'A+',
                    'status': 'Accepted'
                },
                {
                    'donor_uuid': (
                        '66666666-6666-4666-8666-666666666666'
                    ),
                    'blood_group': 'A+',
                    'status': 'Rejected'
                }
            ]))

        # ==========================================
        # FULFILLMENT SUMMARY
        # ==========================================

        if path.endswith('/fulfillment-summary/'):

            return reply(route, {
                'units_required': 2,
                'units_fulfilled': state['fulfilled'],
                'units_remaining': (
                    2 - state['fulfilled']
                ),
                'fulfillments': state['records']
            })

        # ==========================================
        # VERIFIED FULFILLMENT
        # ==========================================

        if path.endswith('/fulfillments/'):

            if not payload.get(
                'blood_release_confirmed'
            ):

                return reply(
                    route,
                    {
                        'detail':
                            'Release confirmation required'
                    },
                    400
                )

            state['last_payload'] = payload

            state['fulfilled'] += payload[
                'units_fulfilled'
            ]

            state['records'].append({
                'donation_uuid': DONATION_UUID,

                'units_fulfilled': payload[
                    'units_fulfilled'
                ],

                'verified_at': TODAY
            })

            if state['fulfilled'] == 2:

                state['request_status'] = 'Completed'

            return reply(route, {
                'message': 'Fulfillment recorded'
            }, 201)

        # ==========================================
        # UNKNOWN MOCK ENDPOINT
        # ==========================================

        return reply(
            route,
            {'detail': 'Mock endpoint not configured'},
            404
        )

    context.route('**/api/**', handler)

    return state


# ==================================================
# STEP 25: PREPARE BROWSER SESSION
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
# RUN DONATION BROWSER TESTS
# ==================================================

def run():

    with sync_playwright() as playwright:

        browser = playwright.chromium.launch(
            headless=True
        )

        # ==========================================
        # VERIFIED HOSPITAL SESSION
        # ==========================================

        context = browser.new_context()

        prepare_session(context)

        state = create_mock_api(context)

        page = context.new_page()

        page.goto(f'{BASE_URL}/donations/')

        expect(
            page.locator('#donationContent')
        ).to_be_visible()

        passed('Donation page loads')

        expect(
            page.locator('#openSchedule')
        ).to_be_visible()

        passed('Verified institution scheduling enabled')

        expect(
            page.locator('#totalDonations')
        ).to_have_text('1')

        passed('Donation summary rendered')

        expect(
            page.locator('#donationRows')
        ).to_contain_text('Scheduled')

        passed('Scheduled record rendered')

        # ==========================================
        # STANDALONE DONATION SCHEDULING
        # ==========================================

        page.locator('#openSchedule').click()

        expect(
            page.locator('#scheduleModal')
        ).to_be_visible()

        passed('Scheduling modal opens')

        page.locator('#loadDonors').click()

        expect(
            page.locator('#selectedDonor option')
        ).to_have_count(2)

        passed('Unavailable donor excluded')

        page.locator('#selectedDonor').select_option(
            DONOR_UUID
        )

        page.locator('#donationComponent').select_option(
            'Red Cells'
        )

        page.locator('#donationDate').fill(FUTURE)

        page.locator('#submitSchedule').click()

        expect(
            page.locator('#scheduleModal')
        ).to_be_hidden()

        passed('Standalone scheduling succeeds')

        assert (
            state['last_payload']['donor_uuid']
            == DONOR_UUID
        )

        passed('Authorized donor UUID submitted')

        assert (
            'blood_request_uuid'
            not in state['last_payload']
        )

        passed('Standalone request association omitted')

        # ==========================================
        # REQUEST-LINKED DONATION SCHEDULING
        # ==========================================

        page.goto(
            f'{BASE_URL}/donations/?request={REQUEST_UUID}'
        )

        expect(
            page.locator('#scheduleModal')
        ).to_be_visible()

        passed('Request scheduling deep link opens')

        expect(
            page.locator('#selectedDonor option')
        ).to_have_count(2)

        passed('Rejected donor response excluded')

        expect(
            page.locator('#donationComponent')
        ).to_be_disabled()

        passed('Request component protected')

        page.locator('#selectedDonor').select_option(
            DONOR_UUID
        )

        page.locator('#donationDate').fill(FUTURE)

        page.locator('#submitSchedule').click()

        expect(
            page.locator('#scheduleModal')
        ).to_be_hidden()

        assert (
            state['last_payload']['blood_request_uuid']
            == REQUEST_UUID
        )

        passed('Request-linked scheduling succeeds')

        # ==========================================
        # DONATION COMPLETION
        # ==========================================

        page.get_by_role(
            'button',
            name='Complete',
            exact=True
        ).click()

        expect(
            page.locator('#actionModal')
        ).to_be_visible()

        passed('Completion confirmation modal opens')

        page.locator('#submitAction').click()

        assert state['status'] == 'Scheduled'

        passed('Missing screening blocks completion')

        page.locator('#medicalScreening').check()

        page.locator('#submitAction').click()

        expect(
            page.locator('#actionModal')
        ).to_be_hidden()

        expect(
            page.locator('#donationRows')
        ).to_contain_text('Completed')

        passed('Verified completion updates record')

        assert (
            state['last_payload'][
                'medical_screening_confirmed'
            ]
            is True
        )

        passed('Medical confirmation submitted')

        expect(
            page.locator('#verifiedUnits')
        ).to_have_text('2')

        passed('Verified units refreshed')

        expect(
            page.get_by_role(
                'button',
                name='Complete',
                exact=True
            )
        ).to_have_count(0)

        passed(
            'Completed donation has no completion action'
        )

        # ==========================================
        # BLOOD REQUEST FULFILLMENT
        # ==========================================

        page.goto(
            f'{BASE_URL}/requests/{REQUEST_UUID}/fulfillment/'
        )

        expect(
            page.locator('#fulfillmentManagement')
        ).to_be_visible()

        passed('Receiving hospital fulfillment enabled')

        expect(
            page.locator('#remainingUnits')
        ).to_have_text('2')

        passed('Remaining units displayed')

        page.locator(
            '#fulfillmentDonation'
        ).select_option(DONATION_UUID)

        expect(
            page.locator('#fulfillmentUnits')
        ).to_have_attribute('max', '2')

        passed('Release unit limit applied')

        page.locator('#submitFulfillment').click()

        assert state['fulfilled'] == 0

        passed('Missing release confirmation blocked')

        page.locator('#bloodReleaseConfirmed').check()

        page.locator('#submitFulfillment').click()

        expect(
            page.locator('#requestCompleted')
        ).to_be_visible()

        passed('Completed request displayed')

        expect(
            page.locator('#remainingUnits')
        ).to_have_text('0')

        passed('Remaining units become zero')

        expect(
            page.locator('#fulfillmentPercentage')
        ).to_have_text('100%')

        passed('Fulfillment progress reaches 100 percent')

        expect(
            page.locator('#fulfillmentManagement')
        ).to_be_hidden()

        passed('Completed request cannot be fulfilled again')

        # ==========================================
        # DONATION CANCELLATION
        # ==========================================

        state['status'] = 'Scheduled'

        page.goto(f'{BASE_URL}/donations/')

        page.get_by_role(
            'button',
            name='Cancel',
            exact=True
        ).click()

        page.locator('#submitAction').click()

        assert state['status'] == 'Scheduled'

        passed('Empty cancellation remarks rejected')

        page.locator('#actionRemarks').fill(
            'Fictional test cancellation'
        )

        page.locator('#submitAction').click()

        expect(
            page.locator('#donationRows')
        ).to_contain_text('Cancelled')

        passed('Cancellation updates record')

        context.close()

        # ==========================================
        # DONOR SESSION
        # ==========================================

        donor_context = browser.new_context()

        prepare_session(donor_context)

        create_mock_api(
            donor_context,
            role='Donor'
        )

        donor_page = donor_context.new_page()

        donor_page.goto(
            f'{BASE_URL}/donation-history/'
        )

        expect(
            donor_page.locator('#historyRecords')
        ).to_contain_text('Red Cells')

        passed('Donor history rendered')

        expect(
            donor_page.locator('#eligibilityStatus')
        ).to_contain_text('not currently satisfied')

        passed('Advisory eligibility displayed')

        donor_page.goto(f'{BASE_URL}/donations/')

        expect(
            donor_page.locator('#openSchedule')
        ).to_be_hidden()

        passed('Donor management actions blocked')

        donor_context.close()

        # ==========================================
        # ADMINISTRATOR SESSION
        # ==========================================

        admin_context = browser.new_context()

        prepare_session(admin_context)

        create_mock_api(
            admin_context,
            role='ADMIN'
        )

        admin_page = admin_context.new_page()

        admin_page.goto(f'{BASE_URL}/donations/')

        expect(
            admin_page.locator('#donationContent')
        ).to_be_visible()

        passed('Admin can view donation records')

        expect(
            admin_page.locator('#openSchedule')
        ).to_be_hidden()

        passed('Admin cannot schedule')

        expect(
            admin_page.get_by_role(
                'button',
                name='Complete',
                exact=True
            )
        ).to_have_count(0)

        passed('Admin cannot complete donations')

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

        mobile_page.goto(f'{BASE_URL}/donations/')

        expect(
            mobile_page.locator('#donationContent')
        ).to_be_visible()

        passed('Mobile donation interface loads')

        assert mobile_page.evaluate("""
            document.documentElement.scrollWidth
            <= window.innerWidth + 1
        """)

        passed('Mobile page has no horizontal overflow')

        mobile_context.close()

        browser.close()

    # ==============================================
    # FINAL TEST RESULT
    # ==============================================

    print(
        f'\nAll {checks} donation browser checks passed.'
    )


# ==================================================
# ENTRY POINT
# ==================================================

if __name__ == '__main__':
    run()
