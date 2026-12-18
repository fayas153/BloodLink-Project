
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
    'donor01'
)

PASSWORD = (
    os.environ.get('BLOODLINK_TEST_PASSWORD')
    or getpass(f'Password for {USERNAME}: ')
)

PROFILE_URL = os.environ.get(
    'BLOODLINK_TEST_PROFILE_URL',
    f'{BASE_URL}/dashboard/'
)


with sync_playwright() as playwright:

    browser = playwright.chromium.launch(
        headless=True
    )

    context = browser.new_context(

        geolocation={
            'latitude': 8.5241,
            'longitude': 76.9366
        },

        permissions=['geolocation']

    )

    page = context.new_page()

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

        page.goto(PROFILE_URL)

        picker = page.locator(
            '.location-picker'
        ).first

        expect(picker).to_be_visible(timeout=20000)

        print('PASS: Profile location picker')

        expect(
            picker.locator(
                '.profile-location-map.leaflet-container'
            )
        ).to_be_visible()

        print('PASS: Profile map initialization')

        form = picker.locator(
            'xpath=ancestor::form[1]'
        )

        latitude = form.locator(
            '[name="latitude"]'
        )

        longitude = form.locator(
            '[name="longitude"]'
        )

        picker.locator(
            '.location-current'
        ).click()

        expect(latitude).to_have_value('8.524100')

        expect(longitude).to_have_value('76.936600')

        print('PASS: Geolocation and decimal precision')

        picker.locator(
            '.location-clear'
        ).click()

        expect(latitude).to_have_value('')

        expect(longitude).to_have_value('')

        print('PASS: Clear location')

        picker.locator(
            '.profile-location-map'
        ).click(position={
            'x': 100,
            'y': 100
        })

        expect(latitude).to_have_value(
            re.compile(r'^-?\d+\.\d{6}$')
        )

        expect(longitude).to_have_value(
            re.compile(r'^-?\d+\.\d{6}$')
        )

        print('PASS: Manual map selection')

        # Simulate geolocation permission denial.
        # Wrap the assignment to prevent Playwright
        # from invoking the mock during evaluation.

        page.evaluate(
            """
            () => {
                navigator.geolocation.getCurrentPosition =
                    (success, error, options) => {
                        if (typeof error === "function") {
                            error({
                                code: 1,
                                message: "User denied Geolocation"
                            });
                        }
                    };
            }
            """
        )

        picker.locator(
            '.location-current'
        ).click()

        expect(
            picker.locator('.location-message')
        ).to_contain_text('permission was denied')

        print('PASS: Geolocation permission handling')

        print('\nAll 6 location smoke checks passed.')

    finally:

        context.close()

        browser.close()
