
import os
import re

from getpass import getpass

from playwright.sync_api import (
    sync_playwright,
    expect
)


BASE_URL = 'http://127.0.0.1:8000'

USERNAME = os.environ.get(
    'BLOODLINK_TEST_USERNAME',
    'hospital01'
)

PASSWORD = (
    os.environ.get('BLOODLINK_TEST_PASSWORD')
    or getpass(f'Password for {USERNAME}: ')
)

ROLE = os.environ.get(
    'BLOODLINK_TEST_ROLE',
    'Hospital'
)

VERIFIED = os.environ.get(
    'BLOODLINK_TEST_VERIFIED',
    'true'
).lower() == 'true'

REQUEST_UUID = os.environ.get(
    'BLOODLINK_TEST_REQUEST_UUID',
    ''
)

RUN_AI = os.environ.get(
    'BLOODLINK_TEST_RUN_AI',
    'false'
).lower() == 'true'


def run_tests():

    checks = 0

    errors = []

    def passed(message):

        nonlocal checks

        checks += 1

        print(f'PASS: {message}')


    with sync_playwright() as playwright:

        browser = playwright.chromium.launch(
            headless=True
        )

        context = browser.new_context(
            viewport={
                'width': 1440,
                'height': 900
            }
        )

        page = context.new_page()

        page.on(
            'pageerror',
            lambda error: errors.append(str(error))
        )

        try:

            # 1. Authentication

            page.goto(f'{BASE_URL}/login/')

            page.locator('#username').fill(USERNAME)

            page.locator('#password').fill(PASSWORD)

            page.locator(
                '#loginForm button[type="submit"]'
            ).click()

            expect(page).to_have_url(
                re.compile(r'/dashboard/')
            )

            passed('Authentication')


            # 2. Matching page

            url = f'{BASE_URL}/donor-matching/'

            if REQUEST_UUID:

                url += f'?request={REQUEST_UUID}'

            page.goto(url)

            expect(
                page.locator('#protectedContent')
            ).to_be_visible()

            passed('Matching page loads')


            # 3. Role access

            allowed = (
                ROLE == 'ADMIN'
                or (
                    ROLE in ['Hospital', 'Blood Bank']
                    and VERIFIED
                )
                or (
                    ROLE == 'Requester'
                    and bool(REQUEST_UUID)
                )
            )

            if not allowed:

                expect(
                    page.locator('#matchingAccessDenied')
                ).to_be_visible()

                expect(
                    page.locator('#matchingWorkspace')
                ).to_be_hidden()

                passed('Restricted role access')

            else:

                expect(
                    page.locator('#matchingWorkspace')
                ).to_be_visible()

                expect(
                    page.locator('#matchingSearchButton')
                ).to_be_enabled(timeout=20000)

                passed('Authorized role access')


                # 4. Map initialization

                expect(
                    page.locator('#matchingMap.leaflet-container')
                ).to_be_visible()

                passed('Leaflet map initialization')


                # 5. Search mode

                if REQUEST_UUID:

                    expect(
                        page.locator('#matchingRequestContext')
                    ).to_be_visible()

                    expect(
                        page.locator('#matchingBloodGroup')
                    ).to_be_disabled()

                    expect(
                        page.locator('#matchingAISection')
                    ).to_be_visible()

                else:

                    expect(
                        page.locator('#matchingAISection')
                    ).to_be_hidden()

                    page.locator(
                        '#matchingBloodGroup'
                    ).select_option('A+')

                passed('Matching search mode')


                # 6. Radius input

                page.locator('#matchingRadius').evaluate(
                    """
                    element => {
                        element.value = '20';
                        element.dispatchEvent(
                            new Event('input', {bubbles: true})
                        );
                    }
                    """
                )

                expect(
                    page.locator('#matchingRadiusValue')
                ).to_have_text('20 km')

                passed('Radius selection')


                # 7. Reference hospital

                if ROLE == 'ADMIN' and not REQUEST_UUID:

                    expect(
                        page.locator('#matchingHospital')
                    ).to_be_visible()

                    options = page.locator(
                        '#matchingHospital option'
                    )

                    assert options.count() > 1, (
                        'No verified hospital available'
                    )

                    page.locator(
                        '#matchingHospital'
                    ).select_option(
                        options.nth(1).get_attribute('value')
                    )

                else:

                    expect(
                        page.locator('#matchingHospitalSection')
                    ).to_be_hidden()

                passed('Reference hospital control')


                # 8. Search API

                if REQUEST_UUID:

                    page.locator('#matchingUseAI').uncheck()

                    def is_matching_response(response):

                        return (
                            '/ai-priority/' in response.url
                            and response.request.method == 'POST'
                        )

                else:

                    def is_matching_response(response):

                        return (
                            '/donors/search/' in response.url
                            and response.request.method == 'GET'
                        )

                with page.expect_response(
                    is_matching_response,
                    timeout=30000
                ) as result:

                    page.locator(
                        '#matchingSearchButton'
                    ).click()

                response = result.value

                assert response.status == 200, (
                    response.text()
                )

                passed('Matching API integration')


                # 9. Results and loading

                expect(
                    page.locator('#matchingLoading')
                ).to_be_hidden(timeout=30000)

                expect(
                    page.locator('#matchingCount')
                ).to_contain_text('matching donor(s)')

                expect(
                    page.locator('#matchingSource')
                ).to_be_visible()

                passed('Matching result rendering')


                # 10. Privacy presentation

                results = page.locator(
                    '#matchingResults'
                )

                expect(results).not_to_contain_text(
                    re.compile(
                        r'latitude|longitude|date_of_birth',
                        re.IGNORECASE
                    )
                )

                expect(
                    results.locator('a[href^="tel:"]')
                ).to_have_count(0)

                expect(
                    results.locator('a[href^="mailto:"]')
                ).to_have_count(0)

                passed('Basic donor privacy presentation')


                # 11. Source verification

                if REQUEST_UUID:

                    plan = response.json()['plan']

                    assert plan['source'] in [
                        'fallback',
                        'no_candidates'
                    ]

                    assert plan['ai_used'] is False

                else:

                    assert 'blood_group=A%2B' in response.url

                passed('Matching source and query encoding')


                # Optional live AI check

                if REQUEST_UUID and RUN_AI:

                    page.locator('#matchingUseAI').check()

                    with page.expect_response(
                        is_matching_response,
                        timeout=60000
                    ) as ai_result:

                        page.locator(
                            '#matchingSearchButton'
                        ).click()

                    ai_response = ai_result.value

                    assert ai_response.status == 200

                    plan = ai_response.json()['plan']

                    assert plan['source'] in [
                        'gemini',
                        'fallback',
                        'no_candidates'
                    ]

                    expect(
                        page.locator('#matchingLoading')
                    ).to_be_hidden(timeout=60000)

                    print(
                        'AI source:',
                        plan['source']
                    )

                    passed('AI or deterministic fallback')


                # 12. Reset preferences

                page.locator('#matchingResetButton').click()

                expect(
                    page.locator('#matchingRadius')
                ).to_have_value('10')

                expect(
                    page.locator('#matchingRadiusValue')
                ).to_have_text('10 km')

                passed('Reset matching preferences')


                # 13. Responsive layout

                page.set_viewport_size({
                    'width': 390,
                    'height': 844
                })

                assert page.evaluate(
                    """
                    document.documentElement.scrollWidth
                    <= window.innerWidth + 1
                    """
                ), 'Horizontal overflow detected'

                passed('Mobile responsive layout')


            # 14. JavaScript errors

            assert not errors, errors

            passed('No uncaught JavaScript errors')


            # 15. Anonymous protection

            anonymous = browser.new_context()

            try:

                anonymous_page = anonymous.new_page()

                anonymous_page.goto(
                    f'{BASE_URL}/donor-matching/'
                )

                expect(anonymous_page).to_have_url(
                    re.compile(r'/login/')
                )

            finally:

                anonymous.close()

            passed('Anonymous access protection')

            print(
                f'\nAll {checks} matching smoke checks '
                f'passed for {ROLE}.'
            )

        finally:

            context.close()

            browser.close()


if __name__ == '__main__':

    run_tests()
