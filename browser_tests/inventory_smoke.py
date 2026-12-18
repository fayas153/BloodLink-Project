
import os
import re

from uuid import uuid4
from getpass import getpass
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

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

RUN_CRUD = os.environ.get(
    'BLOODLINK_TEST_INVENTORY_CRUD',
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


            # 2. Protected inventory page

            page.goto(f'{BASE_URL}/inventory/')

            expect(
                page.locator('#protectedContent')
            ).to_be_visible()

            passed('Inventory page loads')


            can_manage = (
                ROLE in ['Hospital', 'Blood Bank']
                and VERIFIED
            )

            allowed = can_manage or ROLE == 'ADMIN'


            # 3. Role-based access

            if not allowed:

                expect(
                    page.locator('#inventoryAccessDenied')
                ).to_be_visible()

                expect(
                    page.locator('#inventoryContent')
                ).to_be_hidden()

                passed('Restricted inventory access')

            else:

                expect(
                    page.locator('#inventoryContent')
                ).to_be_visible()

                expect(
                    page.locator('#inventoryLoading')
                ).to_be_hidden(timeout=30000)

                expect(
                    page.locator('#inventoryTotalBatches')
                ).to_have_text(
                    re.compile(r'^\d+$'),
                    timeout=30000
                )

                passed('Authorized inventory access')


                # 4. Role-specific creation control

                add_button = page.locator(
                    '#inventoryAddButton'
                )

                if can_manage:

                    expect(add_button).to_be_visible()

                else:

                    expect(add_button).to_be_hidden()

                    expect(
                        page.locator('#inventoryReadOnly')
                    ).to_be_visible()

                passed('Role-based creation control')


                # 5. Summary cards

                for selector in [

                    '#inventoryAvailableUnits',

                    '#inventoryTotalBatches',

                    '#inventoryExpiringBatches',

                    '#inventoryExpiredBatches'

                ]:

                    expect(
                        page.locator(selector)
                    ).to_have_text(
                        re.compile(r'^\d+$')
                    )

                passed('Inventory summary cards')


                # 6. Chart.js library

                assert page.evaluate(
                    "typeof window.Chart === 'function'"
                )

                expect(
                    page.locator('#inventoryGroupChart')
                ).to_be_visible()

                expect(
                    page.locator('#inventoryComponentChart')
                ).to_be_visible()

                passed('Chart.js integration')


                # 7. Blood group filter

                page.locator(
                    '#inventoryGroupFilter'
                ).select_option('A+')

                page.locator(
                    '#inventoryFilterButton'
                ).click()

                groups = page.locator(
                    '#inventoryTableBody .inventory-group'
                ).all_text_contents()

                assert all(
                    group.strip() == 'A+'
                    for group in groups
                )

                passed('Blood group filtering')


                # 8. Component filter

                page.locator(
                    '#inventoryComponentFilter'
                ).select_option('Red Cells')

                page.locator(
                    '#inventoryFilterButton'
                ).click()

                components = page.locator(
                    '#inventoryTableBody tr td:nth-child(3)'
                ).all_text_contents()

                assert all(
                    component.strip() == 'Red Cells'
                    for component in components
                )

                passed('Component filtering')


                # 9. Expired status filter

                page.locator(
                    '#inventoryResetButton'
                ).click()

                page.locator(
                    '#inventoryStatusFilter'
                ).select_option('expired')

                page.locator(
                    '#inventoryFilterButton'
                ).click()

                statuses = page.locator(
                    '#inventoryTableBody tr td:nth-child(6)'
                ).all_text_contents()

                assert all(
                    'Expired' in status
                    for status in statuses
                )

                passed('Expired stock filtering')


                # 10. Empty search

                page.locator(
                    '#inventorySearch'
                ).fill(f'NONEXISTENT-{uuid4().hex}')

                page.locator(
                    '#inventoryFilterButton'
                ).click()

                expect(
                    page.locator('#inventoryEmpty')
                ).to_be_visible()

                passed('Empty inventory search')


                # 11. Reset filters

                page.locator(
                    '#inventoryResetButton'
                ).click()

                expect(
                    page.locator('#inventorySearch')
                ).to_have_value('')

                expect(
                    page.locator('#inventoryGroupFilter')
                ).to_have_value('')

                expect(
                    page.locator('#inventoryStatusFilter')
                ).to_have_value('')

                passed('Reset inventory filters')


                # 12. Pagination

                rows = page.locator(
                    '#inventoryTableBody tr'
                )

                assert rows.count() <= 10

                next_button = page.locator(
                    '#inventoryNext'
                )

                if next_button.is_enabled():

                    next_button.click()

                    expect(
                        page.locator('#inventoryPageInfo')
                    ).to_contain_text('Page 2')

                    page.locator(
                        '#inventoryPrevious'
                    ).click()

                    expect(
                        page.locator('#inventoryPageInfo')
                    ).to_contain_text('Page 1')

                else:

                    expect(next_button).to_be_disabled()

                passed('Inventory pagination')


                # 13. Optional create and edit tests

                if can_manage and RUN_CRUD:

                    batch_number = (

                        f'P16G-{uuid4().hex[:12]}'

                    )

                    expiry = (

                        datetime.now(
                            ZoneInfo('Asia/Kolkata')
                        ).date()

                        + timedelta(days=20)

                    ).isoformat()

                    add_button.click()

                    expect(
                        page.locator('#inventoryModal')
                    ).to_be_visible()

                    page.locator(
                        '#inventoryBatchNumber'
                    ).fill(batch_number)

                    page.locator(
                        '#inventoryBloodGroup'
                    ).select_option('A+')

                    page.locator(
                        '#inventoryBloodComponent'
                    ).select_option('Red Cells')

                    page.locator(
                        '#inventoryUnits'
                    ).fill('-1')

                    page.locator(
                        '#inventoryExpiryDate'
                    ).fill(expiry)

                    assert not page.locator(
                        '#inventoryUnits'
                    ).evaluate(
                        'element => element.checkValidity()'
                    )

                    passed('Negative units validation')


                    page.locator(
                        '#inventoryUnits'
                    ).fill('10')

                    with page.expect_response(

                        lambda response: (

                            response.url.endswith(
                                '/api/blood/inventory/'
                            )

                            and response.request.method == 'POST'

                        ),

                        timeout=30000

                    ) as created:

                        page.locator(
                            '#inventorySaveButton'
                        ).click()

                    assert created.value.status == 201, (
                        created.value.text()
                    )

                    expect(
                        page.locator('#inventoryModal')
                    ).to_be_hidden()

                    expect(
                        page.locator('#inventoryLoading')
                    ).to_be_hidden(timeout=30000)

                    passed('Create inventory batch')


                    page.locator(
                        '#inventorySearch'
                    ).fill(batch_number)

                    page.locator(
                        '#inventoryFilterButton'
                    ).click()

                    row = page.locator(
                        '#inventoryTableBody tr'
                    ).filter(
                        has_text=batch_number
                    )

                    expect(row).to_have_count(1)

                    row.get_by_role(
                        'button',
                        name='Edit',
                        exact=True
                    ).click()

                    expect(
                        page.locator('#inventoryModal')
                    ).to_be_visible()

                    for selector in [

                        '#inventoryBatchNumber',

                        '#inventoryBloodGroup',

                        '#inventoryBloodComponent',

                        '#inventoryExpiryDate'

                    ]:

                        expect(
                            page.locator(selector)
                        ).to_be_disabled()

                    passed('Immutable batch fields')


                    page.locator(
                        '#inventoryUnits'
                    ).fill('4')

                    with page.expect_response(

                        lambda response: (

                            '/api/blood/inventory/' in response.url

                            and response.request.method == 'PATCH'

                        ),

                        timeout=30000

                    ) as updated:

                        page.locator(
                            '#inventorySaveButton'
                        ).click()

                    assert updated.value.status == 200, (
                        updated.value.text()
                    )

                    assert updated.value.request.post_data_json == {

                        'units_available': 4

                    }

                    expect(
                        page.locator('#inventoryModal')
                    ).to_be_hidden()

                    expect(
                        page.locator('#inventoryLoading')
                    ).to_be_hidden(timeout=30000)

                    passed('Update available units')


                    expect(row).to_contain_text('Low stock')

                    passed('Low-stock indicator')

                    print(
                        'Created fictional test batch:',
                        batch_number
                    )



                # ==========================================
                # Responsive layout
                # ==========================================

                page.set_viewport_size({

                    'width': 390,

                    'height': 844

                })

                try:

                    # Allow responsive containers and
                    # Chart.js charts to finish resizing.

                    page.wait_for_function(
                        """
                        () => (
                            document.documentElement.scrollWidth
                            <= window.innerWidth + 1
                        )
                        """,
                        timeout=5000
                    )

                except Exception:

                    # Identify elements causing
                    # horizontal overflow.

                    diagnostics = page.evaluate(
                        """
                        () => {

                            const viewportWidth =
                                window.innerWidth;

                            return {

                                viewportWidth: viewportWidth,

                                documentWidth:
                                    document.documentElement.scrollWidth,

                                bodyWidth:
                                    document.body.scrollWidth,

                                overflowingElements:

                                    Array.from(
                                        document.querySelectorAll('*')
                                    )

                                    .map(element => {

                                        const rect =
                                            element.getBoundingClientRect();

                                        return {

                                            tag: element.tagName,

                                            id: element.id,

                                            className:
                                                element.getAttribute('class'),

                                            width: Math.round(rect.width),

                                            right: Math.round(rect.right),

                                            left: Math.round(rect.left)

                                        };

                                    })

                                    .filter(element =>

                                        element.right > viewportWidth + 1

                                        || element.left < -1

                                    )

                                    .slice(0, 30)

                            };

                        }
                        """
                    )

                    print(
                        '\nMobile layout diagnostics:',
                        diagnostics
                    )

                    page.screenshot(
                        path='inventory_mobile_failure.png',
                        full_page=True
                    )

                    raise AssertionError(
                        'Inventory page has horizontal overflow: '
                        f'{diagnostics["documentWidth"]}px '
                        'document width exceeds '
                        f'{diagnostics["viewportWidth"]}px '
                        'viewport width.'
                    )

                passed('Mobile responsive layout')



            # JavaScript errors

            assert not errors, errors

            passed('No uncaught JavaScript errors')


            # Anonymous access

            anonymous = browser.new_context()

            try:

                anonymous_page = anonymous.new_page()

                anonymous_page.goto(
                    f'{BASE_URL}/inventory/'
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
                f'\nAll {checks} inventory smoke checks '
                f'passed for {ROLE}.'
            )

        finally:

            context.close()

            browser.close()


if __name__ == '__main__':

    run_tests()
