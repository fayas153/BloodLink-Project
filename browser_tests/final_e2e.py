
import os
import sys
import uuid

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from playwright.sync_api import sync_playwright, expect


# ==================================================
# CONFIGURATION
# ==================================================

BASE_URL = os.getenv(
    'BLOODLINK_E2E_URL',
    'http://127.0.0.1:8001'
).rstrip('/')

PASSWORD = os.getenv(
    'BLOODLINK_TEST_PASSWORD'
)

if not PASSWORD:
    raise RuntimeError(
        'Set BLOODLINK_TEST_PASSWORD first.'
    )

if BASE_URL != 'http://127.0.0.1:8001':
    raise RuntimeError(
        'Run E2E tests against the isolated local server.'
    )

CHECKS = 0

BROWSER_ENGINES = [
    'chromium',
    'firefox',
    'webkit'
]

TEST_USERS = [
    'e2e_donor',
    'e2e_requester',
    'e2e_hospital',
    'e2e_bank',
    'e2e_admin'
]

DASHBOARD_ROUTES = {
    'e2e_donor': '/dashboard/donor/',
    'e2e_requester': '/dashboard/requester/',
    'e2e_hospital': '/dashboard/hospital/',
    'e2e_bank': '/dashboard/blood-bank/',
    'e2e_admin': '/dashboard/admin/'
}


# ==================================================
# TEST UTILITIES
# ==================================================

def passed(message):

    global CHECKS

    CHECKS += 1

    print(f'PASS {CHECKS}: {message}')


def require_status(response, expected):

    if response.status not in expected:

        raise AssertionError(
            f'Unexpected HTTP {response.status}: '
            f'{response.text()[:500]}'
        )

    return response


# ==================================================
# REAL API AUTHENTICATION
# ==================================================

def api_login(playwright, username):

    client = playwright.request.new_context(
        base_url=BASE_URL
    )

    try:

        response = client.post(
            '/api/auth/login/',
            data={
                'username': username,
                'password': PASSWORD
            }
        )

        if response.status != 200:

            raise AssertionError(
                f'API login failed for {username}. '
                f'HTTP status: {response.status}'
            )

        data = response.json()

        access = data['access_token']
        refresh = data['refresh_token']
        user = data['user']

    finally:

        client.dispose()

    authenticated = playwright.request.new_context(
        base_url=BASE_URL,
        extra_http_headers={
            'Authorization': f'Bearer {access}'
        }
    )

    return authenticated, refresh, user


# ==================================================
# PAGINATED API RECORDS
# ==================================================

def records(response):

    require_status(response, [200])

    data = response.json()

    if isinstance(data, list):

        return data

    return data.get('results', [])


# ==================================================
# AUTHENTICATED DASHBOARD READINESS
# ==================================================

def wait_for_dashboard_ready(page, username):

    expected_route = DASHBOARD_ROUTES[username]

    page.wait_for_url(
        f'{BASE_URL}{expected_route}',
        wait_until='domcontentloaded',
        timeout=30000
    )

    expect(
        page.locator('#main-content')
    ).to_be_visible(
        timeout=15000
    )

    # Wait until the authenticated profile has been
    # applied to the navigation.
    #
    # Do not require the username to be visible because
    # it may be inside a collapsed navigation menu.

    page.wait_for_function(
        """
        username => Array.from(
            document.querySelectorAll('[data-user-name]')
        ).some(
            element =>
                element.textContent.trim() === username
        )
        """,
        arg=username,
        timeout=30000
    )

    # Confirm that authenticated navigation has been
    # enabled by the frontend authentication module.

    page.wait_for_function(
        """
        () => Array.from(
            document.querySelectorAll('[data-auth-only]')
        ).some(
            element => !element.hidden
        )
        """,
        timeout=30000
    )


# ==================================================
# REAL BROWSER LOGIN
# ==================================================

def browser_login(page, username):

    page.goto(
        f'{BASE_URL}/login/',
        wait_until='domcontentloaded',
        timeout=30000
    )

    username_input = page.locator(
        'input[name="username"], #username'
    ).first

    password_input = page.locator(
        'input[type="password"]'
    ).first

    submit_button = page.locator(
        'form button[type="submit"]'
    ).first

    expect(username_input).to_be_visible(
        timeout=15000
    )

    expect(password_input).to_be_visible(
        timeout=15000
    )

    expect(submit_button).to_be_enabled(
        timeout=15000
    )

    username_input.fill(username)
    password_input.fill(PASSWORD)

    try:

        with page.expect_response(
            lambda response: (
                response.url ==
                f'{BASE_URL}/api/auth/browser/login/'
                and
                response.request.method == 'POST'
            ),
            timeout=30000
        ) as response_info:

            submit_button.click()

        response = response_info.value

        if response.status != 200:

            raise AssertionError(
                f'Browser login failed for {username}. '
                f'HTTP status: {response.status}'
            )

        # Wait for the real authenticated dashboard,
        # not merely the initial HTML document.

        wait_for_dashboard_ready(
            page,
            username
        )

    except Exception as error:

        raise AssertionError(
            f'Browser login verification failed '
            f'for {username}. '
            f'Current URL: {page.url}. '
            f'Error type: {type(error).__name__}. '
            f'Error: {error}'
        ) from error


# ==================================================
# AUTHENTICATION AND JWT TESTS
# ==================================================

def test_authentication(playwright):

    clients = []

    try:

        # ==========================================
        # REAL DONOR AUTHENTICATION
        # ==========================================

        client, refresh, user = api_login(
            playwright,
            'e2e_donor'
        )

        clients.append(client)

        assert user['role'] == 'Donor'

        passed('Real donor authentication')


        # ==========================================
        # AUTHENTICATED PROFILE ACCESS
        # ==========================================

        require_status(
            client.get('/api/auth/profile/'),
            [200]
        )

        passed('Authenticated profile access')


        # ==========================================
        # JWT REFRESH TOKEN ROTATION
        # ==========================================

        response = client.post(
            '/api/auth/token/refresh/',
            data={
                'refresh': refresh
            }
        )

        require_status(response, [200])

        rotated = response.json()

        assert rotated['access']

        assert rotated['refresh']

        assert rotated['refresh'] != refresh

        passed('JWT refresh token rotation')


        # ==========================================
        # ROTATED ACCESS TOKEN VALIDATION
        # ==========================================

        rotated_client = (
            playwright.request.new_context(
                base_url=BASE_URL,
                extra_http_headers={
                    'Authorization': (
                        f"Bearer {rotated['access']}"
                    )
                }
            )
        )

        clients.append(rotated_client)

        require_status(
            rotated_client.get(
                '/api/auth/profile/'
            ),
            [200]
        )

        passed(
            'Rotated access token works before replay'
        )


        # ==========================================
        # REFRESH TOKEN REPLAY PROTECTION
        # ==========================================

        anonymous_client = (
            playwright.request.new_context(
                base_url=BASE_URL
            )
        )

        clients.append(anonymous_client)

        require_status(
            anonymous_client.post(
                '/api/auth/token/refresh/',
                data={
                    'refresh': refresh
                }
            ),
            [401]
        )

        passed(
            'Old refresh token replay rejected'
        )


        # ==========================================
        # ORIGINAL ACCESS TOKEN REVOCATION
        # ==========================================

        require_status(
            client.get(
                '/api/auth/profile/'
            ),
            [401]
        )

        passed(
            'Original access token revoked after replay'
        )


        # ==========================================
        # ROTATED ACCESS TOKEN REVOCATION
        # ==========================================

        require_status(
            rotated_client.get(
                '/api/auth/profile/'
            ),
            [401]
        )

        passed(
            'Rotated access token revoked after replay'
        )


        # ==========================================
        # ROTATED REFRESH TOKEN REVOCATION
        # ==========================================

        require_status(
            anonymous_client.post(
                '/api/auth/token/refresh/',
                data={
                    'refresh': rotated['refresh']
                }
            ),
            [401]
        )

        passed(
            'Rotated refresh token revoked after replay'
        )


        # ==========================================
        # REAUTHENTICATION AFTER SESSION REVOCATION
        # ==========================================

        fresh_client, fresh_refresh, fresh_user = (
            api_login(
                playwright,
                'e2e_donor'
            )
        )

        clients.append(fresh_client)

        assert fresh_user['role'] == 'Donor'

        assert fresh_user['id'] == user['id']

        assert fresh_refresh != refresh

        assert fresh_refresh != rotated['refresh']

        passed(
            'Fresh login succeeds after session revocation'
        )


        # ==========================================
        # NEW SESSION VALIDATION
        # ==========================================

        require_status(
            fresh_client.get(
                '/api/auth/profile/'
            ),
            [200]
        )

        passed(
            'Fresh authentication session is valid'
        )


        # ==========================================
        # REAL LOGOUT
        # ==========================================

        require_status(
            fresh_client.post(
                '/api/auth/logout/',
                data={
                    'refresh_token': fresh_refresh
                }
            ),
            [200]
        )

        passed('Real logout succeeds')


        # ==========================================
        # LOGGED-OUT ACCESS TOKEN PROTECTION
        # ==========================================

        require_status(
            fresh_client.get(
                '/api/auth/profile/'
            ),
            [401]
        )

        passed(
            'Logged-out access token rejected'
        )


        # ==========================================
        # LOGGED-OUT REFRESH TOKEN PROTECTION
        # ==========================================

        require_status(
            anonymous_client.post(
                '/api/auth/token/refresh/',
                data={
                    'refresh': fresh_refresh
                }
            ),
            [401]
        )

        passed(
            'Logged-out refresh token rejected'
        )


    finally:

        for client in reversed(clients):

            client.dispose()


# ==================================================
# REAL BLOODLINK WORKFLOW TESTS
# ==================================================

def test_workflows(playwright):

    clients = []

    try:

        admin, _, admin_user = api_login(
            playwright,
            'e2e_admin'
        )

        clients.append(admin)

        donor, _, donor_user = api_login(
            playwright,
            'e2e_donor'
        )

        clients.append(donor)

        requester, _, requester_user = api_login(
            playwright,
            'e2e_requester'
        )

        clients.append(requester)

        hospital, _, hospital_user = api_login(
            playwright,
            'e2e_hospital'
        )

        clients.append(hospital)

        bank, _, bank_user = api_login(
            playwright,
            'e2e_bank'
        )

        clients.append(bank)

        unverified, _, unverified_user = api_login(
            playwright,
            'e2e_unverified'
        )

        clients.append(unverified)


        # ==================================================
        # ADMINISTRATOR AUTHORIZATION
        # ==================================================

        require_status(
            admin.get('/api/auth/admin/users/'),
            [200]
        )

        passed('Administrator user API access')

        for client, role in [

            (donor, 'Donor'),

            (requester, 'Requester'),

            (hospital, 'Hospital'),

            (bank, 'Blood Bank')

        ]:

            require_status(
                client.get('/api/auth/admin/users/'),
                [403]
            )

            passed(
                f'{role} administrator API denied'
            )


        # ==================================================
        # VERIFIED HOSPITAL DIRECTORY
        # ==================================================

        hospitals = records(
            requester.get('/api/blood/hospitals/')
        )

        hospital_record = next(
            item for item in hospitals
            if item['name'] == 'E2E Fictional Hospital'
        )

        hospital_uuid = hospital_record['uuid']

        passed('Verified hospital directory')


        # ==================================================
        # CREATE REAL BLOOD REQUEST
        # ==================================================

        required_date = (
            datetime.now(timezone.utc)
            + timedelta(days=2)
        ).isoformat()

        request_response = requester.post(
            '/api/blood/requests/',
            data={
                'hospital': hospital_uuid,
                'patient_name': 'Fictional E2E Patient',
                'blood_group': 'A+',
                'blood_component': 'Red Cells',
                'units_required': 1,
                'urgency': 'Urgent',
                'required_date': required_date,
                'contact_number': '9000000003',
                'description': 'Fictional E2E workflow.'
            }
        )

        require_status(request_response, [201])

        result = request_response.json()

        blood_request = result.get(
            'blood_request',
            result
        )

        request_uuid = blood_request['uuid']

        request_path = (
            f'/api/blood/requests/{request_uuid}/'
        )

        passed('Real blood request created')


        # ==================================================
        # HOSPITAL ACCEPTS REQUEST
        # ==================================================

        require_status(
            hospital.patch(
                request_path + 'status/',
                data={'status': 'Accepted'}
            ),
            [200]
        )

        passed('Hospital accepts blood request')


        # ==================================================
        # SMART DONOR MATCHING
        # ==================================================

        response = hospital.get(
            request_path + 'matching-donors/',
            params={
                'radius_km': 10,
                'limit': 10
            }
        )

        require_status(response, [200])

        passed('Real smart donor matching')


        # ==================================================
        # DETERMINISTIC AI FALLBACK
        # ==================================================

        response = hospital.post(
            request_path + 'ai-priority/',
            data={
                'radius_km': 10,
                'limit': 10,
                'use_ai': False
            }
        )

        require_status(response, [200])

        plan = response.json()['plan']

        assert plan['ai_used'] is False

        assert plan['source'] in [
            'fallback',
            'no_candidates'
        ]

        passed('Deterministic coordination fallback')


        # ==================================================
        # DONOR ACCEPTS BLOOD REQUEST
        # ==================================================

        require_status(
            donor.post(
                request_path + 'respond/',
                data={
                    'status': 'Accepted',
                    'message': 'Fictional donor response.'
                }
            ),
            [200, 201]
        )

        passed('Verified donor accepts request')


        # ==================================================
        # HOSPITAL STARTS PROCESSING
        # ==================================================

        require_status(
            hospital.patch(
                request_path + 'status/',
                data={'status': 'In Progress'}
            ),
            [200]
        )

        passed('Request enters In Progress')


        # ==================================================
        # PREVENT MANUAL COMPLETION BYPASS
        # ==================================================

        require_status(
            hospital.patch(
                request_path + 'status/',
                data={'status': 'Completed'}
            ),
            [400, 403]
        )

        passed('Manual completion bypass prevented')


        # ==================================================
        # REQUEST TRACKING AND DONOR RESPONSES
        # ==================================================

        require_status(
            hospital.get(
                request_path + 'responses/'
            ),
            [200]
        )

        passed('Hospital can inspect donor responses')

        require_status(
            requester.get(
                request_path + 'tracking/'
            ),
            [200]
        )

        passed(
            'Requester can inspect tracking history'
        )


        # ==================================================
        # PART K - VERIFIED DONATION AND FULFILLMENT
        # ==================================================

        response = donor.get(
            '/api/blood/donors/me/'
        )

        require_status(response, [200])

        donor_data = response.json()

        donor_profile = donor_data.get(
            'donor_profile',
            donor_data.get('donor', donor_data)
        )

        donor_uuid = donor_profile['uuid']

        passed('Real donor profile retrieved')

        donation_date = datetime.now(
            ZoneInfo('Asia/Kolkata')
        ).date().isoformat()


        # ==================================================
        # SCHEDULE REQUEST-LINKED DONATION
        # ==================================================

        response = hospital.post(
            '/api/blood/donations/',
            data={
                'donor_uuid': donor_uuid,
                'blood_request_uuid': request_uuid,
                'blood_component': 'Red Cells',
                'units_donated': 1,
                'donation_date': donation_date,
                'remarks': (
                    'Fictional E2E donation appointment.'
                )
            }
        )

        require_status(response, [201])

        donation_data = response.json()

        donation_record = donation_data['donation']

        donation_uuid = donation_record['uuid']

        donation_path = (
            f'/api/blood/donations/{donation_uuid}/'
        )

        assert donation_record['status'] == 'Scheduled'

        passed('Hospital schedules real donation')


        # ==================================================
        # REJECT DONATION WITHOUT MEDICAL SCREENING
        # ==================================================

        require_status(
            hospital.patch(
                donation_path + 'complete/',
                data={
                    'donation_date': donation_date,
                    'units_donated': 1,
                    'medical_screening_confirmed': False
                }
            ),
            [400, 403]
        )

        passed(
            'Donation without medical screening denied'
        )


        # ==================================================
        # COMPLETE VERIFIED DONATION
        # ==================================================

        response = hospital.patch(
            donation_path + 'complete/',
            data={
                'donation_date': donation_date,
                'units_donated': 1,
                'medical_screening_confirmed': True,
                'remarks': (
                    'Fictional E2E medical screening '
                    'and donation completed.'
                )
            }
        )

        require_status(response, [200])

        completed_donation = response.json()['donation']

        assert completed_donation['uuid'] == donation_uuid

        assert completed_donation['status'] == 'Completed'

        assert completed_donation['units_donated'] == 1

        passed('Hospital completes verified donation')


        # ==================================================
        # REQUEST REMAINS OPEN BEFORE FULFILLMENT
        # ==================================================

        response = requester.get(request_path)

        require_status(response, [200])

        request_data = response.json()

        pending_fulfillment_request = request_data.get(
            'blood_request',
            request_data
        )

        assert (
            pending_fulfillment_request['status']
            == 'In Progress'
        )

        passed(
            'Request remains open before verified fulfillment'
        )


        # ==================================================
        # REJECT UNCONFIRMED BLOOD RELEASE
        # ==================================================

        require_status(
            hospital.post(
                request_path + 'fulfillments/',
                data={
                    'donation_uuid': donation_uuid,
                    'units_fulfilled': 1,
                    'blood_release_confirmed': False
                }
            ),
            [400, 403]
        )

        passed('Unconfirmed blood release denied')


        # ==================================================
        # RECORD VERIFIED FULFILLMENT
        # ==================================================

        response = hospital.post(
            request_path + 'fulfillments/',
            data={
                'donation_uuid': donation_uuid,
                'units_fulfilled': 1,
                'blood_release_confirmed': True,
                'remarks': (
                    'Fictional E2E blood release verified.'
                )
            }
        )

        require_status(response, [201])

        fulfillment_data = response.json()

        assert fulfillment_data['units_required'] == 1

        assert fulfillment_data['units_fulfilled'] == 1

        assert fulfillment_data['units_remaining'] == 0

        assert (
            fulfillment_data['request_status']
            == 'Completed'
        )

        passed('Verified fulfillment recorded')


        # ==================================================
        # REQUESTER FULFILLMENT SUMMARY
        # ==================================================

        response = requester.get(
            request_path + 'fulfillment-summary/'
        )

        require_status(response, [200])

        passed('Fulfillment summary available')


        # ==================================================
        # AUTOMATIC REQUEST COMPLETION
        # ==================================================

        response = requester.get(request_path)

        require_status(response, [200])

        request_data = response.json()

        completed_request = request_data.get(
            'blood_request',
            request_data
        )

        assert completed_request['status'] == 'Completed'

        passed('Request automatically completed')


        # ==================================================
        # VERIFIED DONOR DONATION HISTORY
        # ==================================================

        response = donor.get(
            '/api/blood/donors/me/donations/'
        )

        donation_history = records(response)

        history_record = next(
            (
                item for item in donation_history
                if item['uuid'] == donation_uuid
            ),
            None
        )

        assert history_record is not None, (
            'Completed donation missing from donor history.'
        )

        assert history_record['status'] == 'Completed'

        passed('Donor verified donation history')


        # ==================================================
        # PREVENT DUPLICATE FULFILLMENT
        # ==================================================

        require_status(
            hospital.post(
                request_path + 'fulfillments/',
                data={
                    'donation_uuid': donation_uuid,
                    'units_fulfilled': 1,
                    'blood_release_confirmed': True
                }
            ),
            [400, 403]
        )

        passed('Duplicate fulfillment prevented')

        print(f'E2E donation UUID: {donation_uuid}')


        # ==================================================
        # BLOOD INVENTORY CREATION
        # ==================================================

        expiry_date = (
            datetime.now(timezone.utc)
            + timedelta(days=20)
        ).date().isoformat()

        batch = f'E2E-{uuid.uuid4().hex[:12]}'

        response = bank.post(
            '/api/blood/inventory/',
            data={
                'blood_group': 'A+',
                'blood_component': 'Red Cells',
                'units_available': 5,
                'expiry_date': expiry_date,
                'batch_number': batch
            }
        )

        require_status(response, [201])

        passed('Blood bank creates real inventory')


        # ==================================================
        # INVENTORY SUMMARY
        # ==================================================

        require_status(
            bank.get(
                '/api/blood/inventory/summary/'
            ),
            [200]
        )

        passed('Inventory summary available')


        # ==================================================
        # BLOOD STOCK DISCOVERY
        # ==================================================

        require_status(
            requester.get(
                '/api/blood/inventory/search/',
                params={
                    'blood_group': 'A+',
                    'min_units': 1
                }
            ),
            [200]
        )

        passed('Requester can discover blood stock')


        # ==================================================
        # NOTIFICATION INTEGRATION
        # ==================================================

        require_status(
            donor.get(
                '/api/blood/notifications/'
            ),
            [200]
        )

        passed('Donor notification center API')

        require_status(
            donor.get(
                '/api/blood/notifications/unread-count/'
            ),
            [200]
        )

        passed('Real unread notification count')


        # ==================================================
        # REPORT SUBMISSION
        # ==================================================

        response = requester.post(
            '/api/blood/reports/',
            data={
                'title': 'Fictional E2E report',
                'description': (
                    'This is a fictional integration test report.'
                ),
                'blood_request_uuid': request_uuid
            }
        )

        require_status(response, [201])

        report_data = response.json()

        report = report_data.get(
            'report',
            report_data
        )

        report_uuid = report['uuid']

        passed('Participant report submitted')


        # ==================================================
        # ADMINISTRATIVE REPORT REVIEW
        # ==================================================

        review_path = (
            f'/api/blood/admin/reports/'
            f'{report_uuid}/review/'
        )

        require_status(
            admin.patch(
                review_path,
                data={
                    'status': 'Under Review',
                    'admin_remarks': (
                        'Fictional report investigation.'
                    )
                }
            ),
            [200]
        )

        passed('Administrator starts report review')


        # ==================================================
        # ADMINISTRATOR RESOLVES REPORT
        # ==================================================

        require_status(
            admin.patch(
                review_path,
                data={
                    'status': 'Resolved',
                    'admin_remarks': (
                        'Fictional report resolved.'
                    )
                }
            ),
            [200]
        )

        passed('Administrator resolves report')


        # ==================================================
        # ADMINISTRATIVE AUDIT HISTORY
        # ==================================================

        require_status(
            admin.get(
                '/api/auth/admin/audit-logs/'
            ),
            [200]
        )

        passed('Real administrative audit history')


        # ==================================================
        # ADMINISTRATIVE DASHBOARD ANALYTICS
        # ==================================================

        require_status(
            admin.get(
                '/api/blood/admin/dashboard/',
                params={
                    'months': 6,
                    'blood_group': 'A+'
                }
            ),
            [200]
        )

        passed('Real filtered dashboard analytics')


        # ==================================================
        # PROTECTED ADMINISTRATOR ACCOUNT
        # ==================================================

        require_status(
            admin.patch(
                f"/api/auth/admin/users/{admin_user['id']}/status/",
                data={'is_active': False}
            ),
            [400, 403]
        )

        passed('Administrator self-deactivation prevented')


        # ==================================================
        # ACCOUNT VERIFICATION
        # ==================================================

        user_path = (
            f"/api/auth/admin/users/{unverified_user['id']}/"
        )

        require_status(
            admin.patch(
                user_path + 'verify/',
                data={'is_verified': True}
            ),
            [200]
        )

        passed('Real account verification')


        # ==================================================
        # ACCOUNT DEACTIVATION
        # ==================================================

        require_status(
            admin.patch(
                user_path + 'status/',
                data={'is_active': False}
            ),
            [200]
        )

        passed('Real account deactivation')


        # ==================================================
        # DEACTIVATED ACCOUNT ACCESS DENIED
        # ==================================================

        require_status(
            unverified.get(
                '/api/auth/profile/'
            ),
            [401, 403]
        )

        passed('Deactivated account loses API access')


        # ==================================================
        # ACCOUNT REACTIVATION
        # ==================================================

        require_status(
            admin.patch(
                user_path + 'status/',
                data={'is_active': True}
            ),
            [200]
        )

        passed('Real account reactivation')


        # ==================================================
        # DISPLAY GENERATED RECORD IDENTIFIERS
        # ==================================================

        print(f'E2E request UUID: {request_uuid}')

        print(f'E2E report UUID: {report_uuid}')

    finally:

        for client in clients:

            client.dispose()


# ==================================================
# REAL CROSS-BROWSER TESTING
# ==================================================

def test_browsers(playwright, engines=None):

    if engines is None:

        engines = BROWSER_ENGINES

    for engine in engines:

        browser_type = getattr(
            playwright,
            engine
        )

        browser = browser_type.launch(
            headless=True
        )

        try:

            for username in TEST_USERS:

                context = browser.new_context()

                page = context.new_page()

                try:

                    # ======================================
                    # LANDING PAGE
                    # ======================================

                    page.goto(
                        BASE_URL,
                        wait_until='domcontentloaded',
                        timeout=30000
                    )

                    expect(
                        page.locator('#main-content')
                    ).to_be_visible(
                        timeout=15000
                    )

                    passed(
                        f'{engine}: landing page for {username}'
                    )


                    # ======================================
                    # REAL LOGIN AND SESSION READINESS
                    # ======================================

                    browser_login(
                        page,
                        username
                    )

                    passed(
                        f'{engine}: real login for {username}'
                    )


                    # ======================================
                    # ADMINISTRATOR AUTHORIZATION
                    # ======================================

                    page.goto(
                        f'{BASE_URL}/administration/',
                        wait_until='domcontentloaded',
                        timeout=30000
                    )

                    # Confirm that the session is still
                    # authenticated before evaluating
                    # administrative permissions.

                    page.wait_for_function(
                        """
                        username => Array.from(
                            document.querySelectorAll(
                                '[data-user-name]'
                            )
                        ).some(
                            element =>
                                element.textContent.trim()
                                === username
                        )
                        """,
                        arg=username,
                        timeout=30000
                    )

                    if username == 'e2e_admin':

                        expect(
                            page.locator('#adminWorkspace')
                        ).to_be_visible(
                            timeout=15000
                        )

                        expect(
                            page.locator('#adminAccessDenied')
                        ).to_be_hidden(
                            timeout=15000
                        )

                    else:

                        expect(
                            page.locator('#adminAccessDenied')
                        ).to_be_visible(
                            timeout=15000
                        )

                        expect(
                            page.locator('#adminWorkspace')
                        ).to_be_hidden(
                            timeout=15000
                        )

                    passed(
                        f'{engine}: admin authorization for {username}'
                    )


                    # ======================================
                    # MOBILE RESPONSIVENESS
                    # ======================================

                    page.set_viewport_size({
                        'width': 390,
                        'height': 844
                    })

                    page.goto(
                        BASE_URL,
                        wait_until='domcontentloaded',
                        timeout=30000
                    )

                    expect(
                        page.locator('#main-content')
                    ).to_be_visible(
                        timeout=15000
                    )

                    page.wait_for_load_state(
                        'load',
                        timeout=30000
                    )

                    assert page.evaluate(
                        'document.documentElement.scrollWidth '
                        '<= window.innerWidth + 1'
                    ), (
                        f'Mobile horizontal overflow detected '
                        f'for {username} in {engine}.'
                    )

                    passed(
                        f'{engine}: mobile viewport for {username}'
                    )

                except Exception:

                    print(
                        f'\nFAILED: {engine} / {username}'
                    )

                    print(
                        f'Current page: {page.url}'
                    )

                    raise

                finally:

                    context.close()

        finally:

            browser.close()


# ==================================================
# COMMAND-LINE TEST MODE
# ==================================================

def get_test_mode():

    arguments = sys.argv[1:]

    if not arguments:

        return 'full'

    if arguments == ['--browser-only']:

        return 'browser'

    if arguments == ['--api-only']:

        return 'api'

    if arguments == ['--webkit-only']:

        return 'webkit'

    if arguments == ['--chromium-only']:

        return 'chromium'

    if arguments == ['--firefox-only']:

        return 'firefox'

    raise SystemExit(
        'Usage:\n'
        '  python browser_tests/final_e2e.py\n'
        '  python browser_tests/final_e2e.py --api-only\n'
        '  python browser_tests/final_e2e.py --browser-only\n'
        '  python browser_tests/final_e2e.py --webkit-only\n'
        '  python browser_tests/final_e2e.py --chromium-only\n'
        '  python browser_tests/final_e2e.py --firefox-only'
    )


# ==================================================
# MAIN TEST EXECUTION
# ==================================================

def main():

    global CHECKS

    CHECKS = 0

    mode = get_test_mode()

    print('\n' + '=' * 60)

    print('BLOODLINK REAL END-TO-END TESTING')

    print('=' * 60)

    print(f'Server: {BASE_URL}')

    print(f'Test mode: {mode}')

    print('=' * 60 + '\n')

    with sync_playwright() as playwright:

        if mode in ['full', 'api']:

            test_authentication(playwright)

            test_workflows(playwright)

        if mode in ['full', 'browser']:

            test_browsers(playwright)

        elif mode in BROWSER_ENGINES:

            test_browsers(
                playwright,
                engines=[mode]
            )

    expected_checks = {
        'full': 114,
        'api': 54,
        'browser': 60,
        'chromium': 20,
        'firefox': 20,
        'webkit': 20
    }

    expected = expected_checks[mode]

    assert CHECKS == expected, (
        f'Expected {expected} checks, '
        f'but executed {CHECKS}.'
    )

    print('\n' + '=' * 60)

    print(
        f'All {CHECKS} real integration checks passed.'
    )

    print('=' * 60)


if __name__ == '__main__':

    main()
