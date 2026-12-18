import os

from urllib.parse import urlparse

from playwright.sync_api import (
    sync_playwright,
    expect
)


# ==================================================
# TEST CONFIGURATION
# ==================================================

BASE_URL = os.environ.get(
    'BLOODLINK_E2E_URL',
    'http://127.0.0.1:8000'
).rstrip('/')

USERNAME = os.environ['BLOODLINK_TEST_USERNAME']

PASSWORD = os.environ['BLOODLINK_TEST_PASSWORD']

REFRESH_COOKIE_NAME = 'bloodlink_refresh'

REFRESH_COOKIE_PATH = '/api/auth/browser/'

LEGACY_REFRESH_KEY = 'bloodlink.refresh'

SESSION_KEY = 'bloodlink.browser-session'

BROWSER_LOGIN_PATH = '/api/auth/browser/login/'

BROWSER_REFRESH_PATH = '/api/auth/browser/refresh/'

BROWSER_LOGOUT_PATH = '/api/auth/browser/logout/'


# ==================================================
# HELPER FUNCTIONS
# ==================================================

def matches_response(response, path, status=None):

    return (
        urlparse(response.url).path == path
        and response.request.method == 'POST'
        and (
            status is None
            or response.status == status
        )
    )


def get_refresh_cookie(context):

    cookies = context.cookies(
        f'{BASE_URL}{BROWSER_REFRESH_PATH}'
    )

    return next(

        (
            cookie
            for cookie in cookies
            if cookie['name'] == REFRESH_COOKIE_NAME
        ),

        None

    )


def assert_refresh_cookie(context):

    cookie = get_refresh_cookie(context)

    assert cookie is not None, (
        'Refresh cookie was not created.'
    )

    assert cookie['value'], (
        'Refresh cookie is empty.'
    )

    assert cookie['httpOnly'] is True, (
        'Refresh cookie must be HttpOnly.'
    )

    assert cookie['sameSite'] == 'Strict', (
        'Refresh cookie must use SameSite Strict.'
    )

    assert cookie['path'] == REFRESH_COOKIE_PATH, (
        'Refresh cookie path is incorrect.'
    )

    if BASE_URL.startswith('https://'):

        assert cookie['secure'] is True, (
            'HTTPS refresh cookie must be Secure.'
        )

    return cookie


def assert_no_stored_refresh_token(page):

    assert page.evaluate(

        """
        key => sessionStorage.getItem(key) === null
        """,

        LEGACY_REFRESH_KEY

    ), 'Legacy refresh token exists in sessionStorage.'

    assert page.evaluate(

        """
        key => localStorage.getItem(key) === null
        """,

        LEGACY_REFRESH_KEY

    ), 'Legacy refresh token exists in localStorage.'


def get_session_marker(page):

    return page.evaluate(

        """
        key => localStorage.getItem(key)
        """,

        SESSION_KEY

    )


def assert_session_marker(page):

    marker = get_session_marker(page)

    assert marker, (
        'Browser session marker is missing.'
    )

    return marker


def assert_no_refresh_token_response(response):

    data = response.json()

    assert isinstance(data, dict), (
        'Authentication response must be a JSON object.'
    )

    assert 'refresh' not in data, (
        'Refresh token exposed in JSON response.'
    )

    assert 'refresh_token' not in data, (
        'Refresh token exposed in JSON response.'
    )

    return data


def assert_donor_dashboard(page):

    expect(page).to_have_url(

        f'{BASE_URL}/dashboard/donor/',

        timeout=30000

    )

    expect(

        page.locator('#protectedContent')

    ).to_be_visible(timeout=30000)

    expect(

        page.locator('#dashboardRole')

    ).to_have_text(

        'Donor',

        timeout=30000

    )


# ==================================================
# BROWSER SMOKE TESTS
# ==================================================

def run_tests():

    with sync_playwright() as playwright:

        browser = playwright.chromium.launch(
            headless=True
        )

        context = browser.new_context()

        page = context.new_page()

        page.set_default_timeout(30000)

        try:

            # ======================================
            # TEST 1: UNAUTHENTICATED DASHBOARD
            # ======================================

            page.goto(
                f'{BASE_URL}/dashboard/donor/'
            )

            expect(page).to_have_url(

                f'{BASE_URL}/login/',

                timeout=30000

            )

            expect(

                page.locator('#loginForm')

            ).to_be_visible()

            assert get_refresh_cookie(context) is None, (
                'Unauthenticated browser has a refresh cookie.'
            )

            assert get_session_marker(page) is None, (
                'Unauthenticated browser has a session marker.'
            )

            print('PASS: Protected page redirection')


            # ======================================
            # TEST 2: PASSWORD VISIBILITY
            # ======================================

            password = page.locator('#password')

            page.locator(
                '[data-password-toggle="password"]'
            ).click()

            expect(password).to_have_attribute(
                'type',
                'text'
            )

            page.locator(
                '[data-password-toggle="password"]'
            ).click()

            expect(password).to_have_attribute(
                'type',
                'password'
            )

            print('PASS: Password visibility')


            # ======================================
            # TEST 3: INVALID LOGIN
            # ======================================

            page.locator('#username').fill(
                USERNAME
            )

            password.fill(
                'Invalid-Test-Password-123!'
            )

            with page.expect_response(

                lambda response: matches_response(
                    response,
                    BROWSER_LOGIN_PATH
                )

            ) as invalid_login_info:

                page.locator(
                    '#loginForm button[type="submit"]'
                ).click()

            invalid_response = invalid_login_info.value

            assert invalid_response.status in (400, 401), (
                'Invalid login returned unexpected status: '
                f'{invalid_response.status}'
            )

            expect(

                page.locator('#authMessage')

            ).to_be_visible()

            expect(page).to_have_url(
                f'{BASE_URL}/login/'
            )

            assert get_refresh_cookie(context) is None, (
                'Invalid login created a refresh cookie.'
            )

            assert get_session_marker(page) is None, (
                'Invalid login created a session marker.'
            )

            print('PASS: Invalid login handling')


            # ======================================
            # TEST 4: SUCCESSFUL DONOR LOGIN
            # ======================================

            # Simulate an old browser refresh token.
            # The new authentication implementation
            # must remove it after successful login.

            page.evaluate(

                """
                key => sessionStorage.setItem(
                    key,
                    'obsolete-test-refresh-token'
                )
                """,

                LEGACY_REFRESH_KEY

            )

            password.fill(PASSWORD)

            with page.expect_response(

                lambda response: matches_response(
                    response,
                    BROWSER_LOGIN_PATH,
                    200
                )

            ) as login_info:

                page.locator(
                    '#loginForm button[type="submit"]'
                ).click()

            login_response = login_info.value

            login_data = assert_no_refresh_token_response(
                login_response
            )

            assert login_data.get('access_token'), (
                'Login response has no access token.'
            )

            assert_donor_dashboard(page)

            print('PASS: Successful login')


            # ======================================
            # TEST 5: SECURE REFRESH TOKEN STORAGE
            # ======================================

            assert_no_stored_refresh_token(page)

            assert_refresh_cookie(context)

            original_marker = assert_session_marker(
                page
            )

            # Check JavaScript cookie visibility on
            # a document whose URL matches the cookie
            # path, without sending a server request.

            cookie_probe = context.new_page()

            probe_url = (
                f'{BASE_URL}'
                f'{REFRESH_COOKIE_PATH}'
                'cookie-visibility-test/'
            )

            try:

                cookie_probe.route(

                    probe_url,

                    lambda route: route.fulfill(

                        status=200,

                        content_type='text/html',

                        body='<html><body>Cookie test</body></html>'

                    )

                )

                cookie_probe.goto(probe_url)

                assert cookie_probe.evaluate(

                    """
                    name => !document.cookie
                        .split(';')
                        .some(
                            cookie => cookie.trim()
                                .startsWith(name + '=')
                        )
                    """,

                    REFRESH_COOKIE_NAME

                ), 'Refresh cookie is accessible to JavaScript.'

            finally:

                cookie_probe.close()

            print('PASS: Secure refresh token storage')


            # ======================================
            # TEST 6: SESSION RESTORATION
            # ======================================

            previous_cookie = assert_refresh_cookie(
                context
            )

            with page.expect_response(

                lambda response: matches_response(
                    response,
                    BROWSER_REFRESH_PATH,
                    200
                )

            ) as refresh_info:

                page.reload()

            refresh_response = refresh_info.value

            refresh_data = assert_no_refresh_token_response(
                refresh_response
            )

            assert refresh_data.get('access'), (
                'Refresh response has no access token.'
            )

            assert_donor_dashboard(page)

            current_cookie = assert_refresh_cookie(
                context
            )

            assert (
                previous_cookie['value']
                != current_cookie['value']
            ), 'Refresh cookie was not rotated.'

            assert (
                assert_session_marker(page)
                == original_marker
            ), 'Session marker changed during refresh.'

            assert_no_stored_refresh_token(page)

            print('PASS: Session restoration and token rotation')


            # ======================================
            # TEST 7: ROLE-BASED REDIRECTION
            # ======================================

            page.goto(
                f'{BASE_URL}/dashboard/admin/'
            )

            assert_donor_dashboard(page)

            assert_refresh_cookie(context)

            assert (
                assert_session_marker(page)
                == original_marker
            ), 'Session changed after role redirection.'

            assert_no_stored_refresh_token(page)

            print('PASS: Role-based redirection')


            # ======================================
            # TEST 8: AUTHENTICATED PROFILE
            # ======================================

            page.goto(
                f'{BASE_URL}/profile/'
            )

            expect(page).to_have_url(

                f'{BASE_URL}/profile/',

                timeout=30000

            )

            expect(

                page.locator('#protectedContent')

            ).to_be_visible(timeout=30000)

            expect(

                page.locator('#profileForm')

            ).to_be_visible()

            expect(

                page.locator('#username')

            ).to_have_value(USERNAME)

            assert_refresh_cookie(context)

            assert (
                assert_session_marker(page)
                == original_marker
            ), 'Session changed while loading profile.'

            assert_no_stored_refresh_token(page)

            print('PASS: Authenticated profile')


            # ======================================
            # TEST 9: LOGOUT AND TOKEN REMOVAL
            # ======================================

            page.locator(
                '[data-auth-only] .dropdown-toggle'
            ).click()

            with page.expect_response(

                lambda response: matches_response(
                    response,
                    BROWSER_LOGOUT_PATH,
                    200
                )

            ):

                page.locator(
                    '[data-logout]'
                ).click()

            expect(page).to_have_url(

                f'{BASE_URL}/login/?logout=1',

                timeout=30000

            )

            expect(

                page.locator('#authMessage')

            ).to_contain_text(
                'You have been signed out.'
            )

            assert not any(

                cookie['name'] == REFRESH_COOKIE_NAME

                for cookie in context.cookies()

            ), 'Refresh cookie was not removed.'

            assert get_session_marker(page) is None, (
                'Browser session marker was not removed.'
            )

            assert_no_stored_refresh_token(page)

            print('PASS: Logout and secure token removal')


            # ======================================
            # TEST 10: PROTECTION AFTER LOGOUT
            # ======================================

            page.goto(
                f'{BASE_URL}/profile/'
            )

            expect(page).to_have_url(

                f'{BASE_URL}/login/',

                timeout=30000

            )

            expect(

                page.locator('#loginForm')

            ).to_be_visible()

            assert get_refresh_cookie(context) is None, (
                'Refresh cookie exists after logout.'
            )

            assert get_session_marker(page) is None, (
                'Session marker exists after logout.'
            )

            assert_no_stored_refresh_token(page)

            print('PASS: Protection after logout')


            # ======================================
            # FINAL TEST RESULT
            # ======================================

            print(
                '\nAll 10 browser smoke checks passed.'
            )

        finally:

            context.close()

            browser.close()


# ==================================================
# RUN TESTS
# ==================================================

if __name__ == '__main__':

    run_tests()