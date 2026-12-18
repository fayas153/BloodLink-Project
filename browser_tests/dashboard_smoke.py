
import os

from playwright.sync_api import (

    sync_playwright,

    expect

)


BASE_URL = 'http://127.0.0.1:8000'

USERNAME = os.environ['BLOODLINK_TEST_USERNAME']

PASSWORD = os.environ['BLOODLINK_TEST_PASSWORD']

ROLE = os.environ.get(

    'BLOODLINK_TEST_ROLE',

    'Donor'

)


DASHBOARD_ROUTES = {

    'Donor': 'donor',

    'Requester': 'requester',

    'Hospital': 'hospital',

    'Blood Bank': 'blood-bank',

    'ADMIN': 'admin'

}


DASHBOARD_TITLES = {

    'Donor': 'Donor Dashboard',

    'Requester': 'Requester Dashboard',

    'Hospital': 'Hospital Dashboard',

    'Blood Bank': 'Blood Bank Dashboard',

    'ADMIN': 'Administrator Dashboard'

}


def run_tests():

    route = DASHBOARD_ROUTES[ROLE]

    expected_url = (

        f'{BASE_URL}/dashboard/{route}/'

    )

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

        errors = []

        page.on(

            'pageerror',

            lambda error: errors.append(str(error))

        )

        try:

            # 1. Login and role redirection

            page.goto(f'{BASE_URL}/login/')

            page.locator('#username').fill(USERNAME)

            page.locator('#password').fill(PASSWORD)

            page.locator(

                '#loginForm button[type="submit"]'

            ).click()

            expect(page).to_have_url(expected_url)

            print('PASS: Role dashboard redirection')


            # 2. Dashboard title

            expect(

                page.locator('#dashboardTitle')

            ).to_have_text(

                DASHBOARD_TITLES[ROLE]

            )

            print('PASS: Dashboard title')


            # 3. Protected content

            expect(

                page.locator('#protectedContent')

            ).to_be_visible()

            print('PASS: Protected dashboard content')


            # 4. Sidebar

            expect(

                page.locator('#dashboardSidebar')

            ).to_be_visible()

            print('PASS: Desktop sidebar')


            # 5. Statistics cards

            expect(

                page.locator('.dashboard-stat')

            ).to_have_count(

                5 if ROLE == 'ADMIN' else 4,

                timeout=20000

            )

            print('PASS: Dashboard statistics cards')


            # 6. Quick actions

            expect(

                page.locator('#quickActions')

            ).to_be_visible()

            print('PASS: Quick actions')


            # 7. Role profile visibility

            profile_section = page.locator(

                '#roleProfileSection'

            )

            if ROLE in [

                'Donor',

                'Hospital',

                'Blood Bank'

            ]:

                expect(profile_section).to_be_visible()

                expect(

                    page.locator('#roleProfileForm')

                ).to_be_visible(

                    timeout=20000

                )

            else:

                expect(profile_section).to_be_hidden()

            print('PASS: Role profile visibility')


            # 8. Notification panel

            expect(

                page.locator('#notificationList')

            ).to_be_visible()

            print('PASS: Notification panel')


            # 9. Dashboard refresh

            refresh = page.locator('#refreshDashboard')

            expect(refresh).to_be_enabled(

                timeout=20000

            )

            with page.expect_response(

                lambda response:

                    '/notifications/unread-count/'

                    in response.url

                    and response.status == 200

            ):

                refresh.click()

            expect(refresh).to_be_enabled(

                timeout=20000

            )

            print('PASS: Dashboard refresh')


            # 10. Mobile sidebar opens

            page.set_viewport_size({

                'width': 390,

                'height': 844

            })

            page.locator('#sidebarToggle').click()

            expect(

                page.locator('#sidebarToggle')

            ).to_have_attribute(

                'aria-expanded',

                'true'

            )

            print('PASS: Mobile sidebar opens')


            # 11. Mobile sidebar closes

            page.keyboard.press('Escape')

            expect(

                page.locator('#sidebarToggle')

            ).to_have_attribute(

                'aria-expanded',

                'false'

            )

            print('PASS: Mobile sidebar closes')


            # 12. No horizontal overflow

            assert page.evaluate(

                """
                document.documentElement.scrollWidth
                <= window.innerWidth + 1
                """

            ), 'Horizontal overflow detected'

            print('PASS: Mobile responsive layout')


            # 13. Unauthorized dashboard access

            wrong_role = (

                'donor'

                if ROLE == 'ADMIN'

                else 'admin'

            )

            page.goto(

                f'{BASE_URL}/dashboard/{wrong_role}/'

            )

            expect(page).to_have_url(expected_url)

            print('PASS: Role access protection')


            # 14. No uncaught JavaScript errors

            expect(

                page.locator('#protectedContent')

            ).to_be_visible()

            assert not errors, errors

            print('PASS: No uncaught JavaScript errors')


            print(

                f'\nAll 14 dashboard smoke checks passed for {ROLE}.'

            )

        finally:

            context.close()

            browser.close()


if __name__ == '__main__':

    run_tests()
