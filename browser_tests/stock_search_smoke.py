
import os
import re

from getpass import getpass
from urllib.parse import parse_qs, urlparse

from playwright.sync_api import (
    sync_playwright,
    expect
)


BASE_URL = 'http://127.0.0.1:8000'

USERNAME = os.environ.get(
    'BLOODLINK_TEST_USERNAME',
    'requester01'
)

PASSWORD = (
    os.environ.get('BLOODLINK_TEST_PASSWORD')
    or getpass(f'Password for {USERNAME}: ')
)

ROLE = os.environ.get(
    'BLOODLINK_TEST_ROLE',
    'Requester'
)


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


            page.goto(f'{BASE_URL}/stock-search/')

            expect(
                page.locator('#protectedContent')
            ).to_be_visible()

            passed('Stock search page loads')


            expect(
                page.locator('#stockSearchForm')
            ).to_be_visible()

            passed('Stock search form')


            # Validate minimum units.

            page.locator(
                '#stockBloodGroup'
            ).select_option('A+')

            page.locator(
                '#stockMinimumUnits'
            ).fill('0')

            assert not page.locator(
                '#stockMinimumUnits'
            ).evaluate(
                'element => element.checkValidity()'
            )

            passed('Minimum units validation')


            page.locator(
                '#stockMinimumUnits'
            ).fill('2')

            page.locator(
                '#stockComponent'
            ).select_option('Red Cells')


            def is_search_response(response):

                return (

                    '/api/blood/inventory/search/' in response.url

                    and response.request.method == 'GET'

                )


            with page.expect_response(

                is_search_response,

                timeout=30000

            ) as result:

                page.locator(
                    '#stockSearchButton'
                ).click()

            response = result.value

            assert response.status == 200, response.text()

            passed('Stock search API integration')


            query = parse_qs(
                urlparse(response.url).query
            )

            assert query['blood_group'] == ['A+']

            assert query['blood_component'] == ['Red Cells']

            assert query['min_units'] == ['2']

            passed('Search query encoding')


            expect(
                page.locator('#stockSearchLoading')
            ).to_be_hidden(timeout=30000)

            expect(
                page.locator('#stockResultCount')
            ).to_contain_text('matching stock result(s)')

            passed('Stock result rendering')


            cards = page.locator('.stock-card')

            for index in range(cards.count()):

                card = cards.nth(index)

                expect(
                    card.locator('.inventory-group')
                ).to_have_text('A+')

                units = int(
                    card.locator('.stock-units').inner_text()
                )

                assert units >= 2

            passed('Blood group and minimum stock presentation')


            # Location filters.

            page.locator(
                '#stockCity'
            ).fill('NonexistentCityP16G')

            page.locator(
                '#stockDistrict'
            ).fill('NonexistentDistrictP16G')

            with page.expect_response(

                is_search_response,

                timeout=30000

            ) as filtered:

                page.locator(
                    '#stockSearchButton'
                ).click()

            assert filtered.value.status == 200

            query = parse_qs(
                urlparse(filtered.value.url).query
            )

            assert query['city'] == [

                'NonexistentCityP16G'

            ]

            assert query['district'] == [

                'NonexistentDistrictP16G'

            ]

            passed('City and district filtering')


            expect(
                page.locator('#stockSearchResults')
            ).to_contain_text(
                'No available stock matches',
                timeout=30000
            )

            passed('Empty stock result state')


            page.locator(
                '#stockResetButton'
            ).click()

            expect(
                page.locator('#stockMinimumUnits')
            ).to_have_value('1')

            expect(
                page.locator('#stockCity')
            ).to_have_value('')

            expect(
                page.locator('#stockBloodGroup')
            ).to_have_value('')

            passed('Reset search preferences')


            # Simulated API failure.

            def fail_search(route):

                route.fulfill(

                    status=500,

                    content_type='application/json',

                    body='{"detail":"Simulated stock search failure."}'

                )

            page.route(
                '**/api/blood/inventory/search/**',
                fail_search
            )

            page.locator(
                '#stockBloodGroup'
            ).select_option('O+')

            page.locator(
                '#stockSearchButton'
            ).click()

            expect(
                page.locator('#stockSearchMessage')
            ).to_be_visible(timeout=30000)

            expect(
                page.locator('#stockSearchLoading')
            ).to_be_hidden()

            expect(
                page.locator('#stockSearchButton')
            ).to_be_enabled()

            page.unroute(
                '**/api/blood/inventory/search/**',
                fail_search
            )

            passed('API failure and loading recovery')


            # Pre-filled request search.

            page.goto(

                f'{BASE_URL}/stock-search/'

                '?blood_group=O%2B'

                '&blood_component=Red%20Cells'

                '&min_units=3'

            )

            expect(
                page.locator('#stockBloodGroup')
            ).to_have_value('O+')

            expect(
                page.locator('#stockComponent')
            ).to_have_value('Red Cells')

            expect(
                page.locator('#stockMinimumUnits')
            ).to_have_value('3')

            passed('Request-specific stock preferences')


            page.set_viewport_size({

                'width': 390,

                'height': 844

            })

            assert page.evaluate(
                """
                document.documentElement.scrollWidth
                <= window.innerWidth + 1
                """
            )

            passed('Mobile responsive layout')


            assert not errors, errors

            passed('No uncaught JavaScript errors')


            anonymous = browser.new_context()

            try:

                anonymous_page = anonymous.new_page()

                anonymous_page.goto(
                    f'{BASE_URL}/stock-search/'
                )

                expect(
                    anonymous_page
                ).to_have_url(
                    re.compile(r'/login/')
                )

            finally:

                anonymous.close()

            passed('Anonymous access protection')


            print(
                f'\nAll {checks} stock search smoke checks '
                f'passed for {ROLE}.'
            )

        finally:

            context.close()

            browser.close()


if __name__ == '__main__':

    run_tests()
