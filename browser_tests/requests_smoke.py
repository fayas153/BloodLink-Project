
import os
import re

from datetime import datetime, timedelta

from playwright.sync_api import sync_playwright, expect


BASE_URL = 'http://127.0.0.1:8000'

USERNAME = os.environ['BLOODLINK_TEST_USERNAME']

PASSWORD = os.environ['BLOODLINK_TEST_PASSWORD']

ROLE = os.environ.get(
    'BLOODLINK_TEST_ROLE',
    'Requester'
)

VERIFIED = os.environ.get(
    'BLOODLINK_TEST_VERIFIED',
    'true'
).lower() == 'true'

RUN_CRUD = os.environ.get(
    'BLOODLINK_TEST_REQUEST_CRUD',
    'false'
).lower() == 'true'


def request_response(response):

    return (
        '/api/blood/requests/' in response.url
        and response.request.method == 'GET'
        and response.status == 200
    )


def run_crud_test(page):

    if ROLE != 'Requester':

        raise RuntimeError(
            'CRUD smoke test requires a requester account.'
        )

    page.locator('#newRequestButton').click()

    expect(
        page.locator('#saveRequestButton')
    ).to_be_enabled(timeout=20000)

    hospital_options = page.locator(
        '#requestHospital option'
    )

    assert hospital_options.count() > 1, (
        'No verified hospital available.'
    )

    hospital_uuid = hospital_options.nth(1).get_attribute(
        'value'
    )

    page.locator('#requestHospital').select_option(
        hospital_uuid
    )

    page.locator('#patientName').fill(
        'Phase 16E Browser Test'
    )

    page.locator('#requestContact').fill(
        '9000000165'
    )

    page.locator('#requestBloodGroup').select_option(
        'A+'
    )

    page.locator('#requestComponent').select_option(
        'Red Cells'
    )

    page.locator('#requestUnits').fill('2')

    page.locator('#requestUrgency').select_option(
        'Normal'
    )

    required_date = page.evaluate(
        """
        () => {
            const date = new Date(Date.now() + 86400000 * 3);
            const pad = n => String(n).padStart(2, '0');

            return [
                date.getFullYear(),
                pad(date.getMonth() + 1),
                pad(date.getDate())
            ].join('-') + 'T' + [
                pad(date.getHours()),
                pad(date.getMinutes())
            ].join(':');
        }
        """
    )

    page.locator('#requestRequiredDate').fill(
        required_date
    )

    page.locator('#requestDescription').fill(
        'Fictional automated browser test.'
    )

    with page.expect_response(
        lambda response:
            response.url.endswith('/api/blood/requests/')
            and response.request.method == 'POST'
    ) as created:

        page.locator('#saveRequestButton').click()

    response = created.value

    assert response.status == 201, response.text()

    data = response.json()

    item = data.get(
        'blood_request',
        data.get('request', data)
    )

    uuid = item['uuid']

    print('PASS: Create blood request')

    expect(
        page.locator('#requestFormModal')
    ).to_be_hidden()

    card = page.locator(
        f'[data-request-uuid="{uuid}"]'
    )

    expect(card).to_be_visible(timeout=20000)

    card.get_by_role(
        'button',
        name='View Details'
    ).click()

    page.get_by_role(
        'button',
        name='Edit Request',
        exact=True
    ).click()

    expect(
        page.locator('#saveRequestButton')
    ).to_be_enabled(timeout=20000)

    expect(
        page.locator('#requestHospital')
    ).to_be_disabled()

    page.locator('#requestUnits').fill('3')

    with page.expect_response(
        lambda response:
            f'/requests/{uuid}/' in response.url
            and response.request.method == 'PATCH'
    ) as updated:

        page.locator('#saveRequestButton').click()

    assert updated.value.status == 200, (
        updated.value.text()
    )

    print('PASS: Edit blood request')

    expect(
        page.locator('#requestFormModal')
    ).to_be_hidden()

    expect(card).to_contain_text('3 unit(s)')

    card.get_by_role(
        'button',
        name='View Details'
    ).click()

    page.once(
        'dialog',
        lambda dialog: dialog.accept()
    )

    with page.expect_response(
        lambda response:
            f'/requests/{uuid}/' in response.url
            and response.request.method == 'DELETE'
    ) as deleted:

        page.get_by_role(
            'button',
            name='Delete Pending Request'
        ).click()

    assert deleted.value.status == 204, (
        deleted.value.text()
    )

    expect(card).to_have_count(0)

    print('PASS: Delete pending request')


def run_tests():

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

            # 1. Login

            page.goto(f'{BASE_URL}/login/')

            page.locator('#username').fill(USERNAME)

            page.locator('#password').fill(PASSWORD)

            page.locator(
                '#loginForm button[type="submit"]'
            ).click()

            expect(page).to_have_url(
                re.compile(r'/dashboard/')
            )

            print('PASS: Authentication')


            # 2. Request page loads

            with page.expect_response(
                request_response
            ):

                page.goto(
                    f'{BASE_URL}/blood-requests/'
                )

            expect(
                page.locator('#protectedContent')
            ).to_be_visible()

            print('PASS: Blood request page')


            # 3. Request list loads

            expect(
                page.locator('#requestListLoading')
            ).to_be_hidden(timeout=20000)

            expect(
                page.locator('#requestCount')
            ).to_contain_text('request record(s)')

            print('PASS: API request list')


            # 4. Role-based creation control

            can_create = (
                ROLE == 'Requester'
                or (
                    ROLE in ['Hospital', 'Blood Bank']
                    and VERIFIED
                )
            )

            button = page.locator('#newRequestButton')

            if can_create:

                expect(button).to_be_visible()

            else:

                expect(button).to_be_hidden()

            print('PASS: Role-based creation control')


            # 5. Blood group filter

            page.locator(
                '#filterBloodGroup'
            ).select_option('A+')

            with page.expect_response(
                lambda response:
                    request_response(response)
                    and 'blood_group=A%2B' in response.url
            ):

                page.locator('#applyFilters').click()

            expect(
                page.locator('#requestListLoading')
            ).to_be_hidden()

            print('PASS: Blood group filtering')


            # 6. Status filter

            page.locator(
                '#filterStatus'
            ).select_option('Pending')

            with page.expect_response(
                lambda response:
                    request_response(response)
                    and 'status=Pending' in response.url
            ):

                page.locator('#applyFilters').click()

            print('PASS: Status filtering')


            # 7. Reset filters

            with page.expect_response(
                request_response
            ):

                page.locator('#resetFilters').click()

            expect(
                page.locator('#filterBloodGroup')
            ).to_have_value('')

            expect(
                page.locator('#filterStatus')
            ).to_have_value('')

            print('PASS: Reset filters')


            # 8. My requests visibility

            own_button = page.locator(
                '#myRequestsButton'
            )

            if ROLE in [
                'Requester',
                'Hospital',
                'Blood Bank'
            ]:

                expect(own_button).to_be_visible()

            else:

                expect(own_button).to_be_hidden()

            print('PASS: Own request navigation')


            # 9. Empty search result

            page.locator('#requestSearch').fill(
                'BL_NONEXISTENT_HOSPITAL_16E_987654'
            )

            with page.expect_response(
                request_response
            ):

                page.locator('#applyFilters').click()

            expect(
                page.locator('#requestList')
            ).to_contain_text(
                'No blood requests match your selection.'
            )

            print('PASS: Empty search state')

            with page.expect_response(
                request_response
            ):

                page.locator('#resetFilters').click()

            expect(
                page.locator('#requestListLoading')
            ).to_be_hidden()


            # 10. Responsive layout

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

            print('PASS: Mobile responsive layout')

            page.set_viewport_size({
                'width': 1440,
                'height': 900
            })


            # Optional mutation tests

            if RUN_CRUD:

                run_crud_test(page)


            # 11. No uncaught JavaScript errors

            assert not errors, errors

            print('PASS: No uncaught JavaScript errors')


            # 12. Anonymous access protection

            anonymous = browser.new_context()

            try:

                anonymous_page = anonymous.new_page()

                anonymous_page.goto(
                    f'{BASE_URL}/blood-requests/'
                )

                expect(
                    anonymous_page
                ).to_have_url(
                    re.compile(r'/login/')
                )

            finally:

                anonymous.close()

            print('PASS: Anonymous access protection')

            total = 15 if RUN_CRUD else 12

            print(
                f'\nAll {total} request smoke checks '
                f'passed for {ROLE}.'
            )

        finally:

            context.close()

            browser.close()


if __name__ == '__main__':

    run_tests()
