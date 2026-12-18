
import os
import sys
import subprocess

from getpass import getpass
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent

TEST_DIRECTORY = ROOT / 'browser_tests'


# ---------------------------------------------------------
# Test account configuration
# ---------------------------------------------------------

TEST_ACCOUNTS = {

    'donor': {

        'username': 'donor01',

        'role': 'Donor',

        'verified': 'true',

        'password_variable': (
            'BLOODLINK_DONOR_PASSWORD'
        ),

    },

    'hospital': {

        'username': 'hospital01',

        'role': 'Hospital',

        'verified': 'true',

        'password_variable': (
            'BLOODLINK_HOSPITAL_PASSWORD'
        ),

    },

    'requester': {

        'username': 'requester01',

        'role': 'Requester',

        'verified': 'true',

        'password_variable': (
            'BLOODLINK_REQUESTER_PASSWORD'
        ),

    },

}


# ---------------------------------------------------------
# Script-specific account mapping
# ---------------------------------------------------------

SCRIPT_ACCOUNTS = {

    'administration_smoke.py': None,

    'auth_smoke.py': 'donor',

    'communications_smoke.py': None,

    'dashboard_smoke.py': 'donor',

    'donations_smoke.py': None,

    'inventory_smoke.py': 'hospital',

    'location_smoke.py': 'donor',

    'matching_smoke.py': 'hospital',

    'requests_smoke.py': 'requester',

    'stock_search_smoke.py': 'requester',

}


# ---------------------------------------------------------
# Load test account passwords
# ---------------------------------------------------------

def load_passwords(scripts):

    passwords = {}

    required_accounts = {

        SCRIPT_ACCOUNTS[script.name]

        for script in scripts

        if SCRIPT_ACCOUNTS[script.name] is not None

    }

    for account_key, account in TEST_ACCOUNTS.items():

        if account_key not in required_accounts:

            continue

        password = os.environ.get(

            account['password_variable']

        )

        if not password:

            password = getpass(

                f"Enter password for "
                f"{account['username']}: "

            )

        if not password:

            raise RuntimeError(

                f"Password is required for "
                f"{account['username']}."

            )

        passwords[account_key] = password

    return passwords


# ---------------------------------------------------------
# Build isolated environment for each test
# ---------------------------------------------------------

def build_test_environment(script_name, passwords):

    environment = os.environ.copy()

    # Remove inherited credentials and role configuration.

    for variable in (

        'BLOODLINK_TEST_USERNAME',

        'BLOODLINK_TEST_PASSWORD',

        'BLOODLINK_TEST_ROLE',

        'BLOODLINK_TEST_VERIFIED',

        'BLOODLINK_TEST_REQUEST_CRUD',

        'BLOODLINK_DONOR_PASSWORD',

        'BLOODLINK_HOSPITAL_PASSWORD',

        'BLOODLINK_REQUESTER_PASSWORD',

    ):

        environment.pop(variable, None)

    account_key = SCRIPT_ACCOUNTS[script_name]

    # Mock-based scripts do not require real credentials.

    if account_key is None:

        return environment

    account = TEST_ACCOUNTS[account_key]

    environment.update({

        'BLOODLINK_TEST_USERNAME': (
            account['username']
        ),

        'BLOODLINK_TEST_PASSWORD': (
            passwords[account_key]
        ),

        'BLOODLINK_TEST_ROLE': (
            account['role']
        ),

        'BLOODLINK_TEST_VERIFIED': (
            account['verified']
        ),

    })

    # Keep standard regression tests non-mutating.

    if script_name == 'requests_smoke.py':

        environment[
            'BLOODLINK_TEST_REQUEST_CRUD'
        ] = 'false'

    return environment


# ---------------------------------------------------------
# Display regression summary
# ---------------------------------------------------------

def display_summary(results):

    print('\n' + '=' * 60)

    print('REGRESSION TEST SUMMARY')

    print('=' * 60)

    for name, code in results:

        status = 'PASS' if code == 0 else 'FAIL'

        print(f'{status}: {name}')

    failures = [

        name

        for name, code in results

        if code != 0

    ]

    passed = len(results) - len(failures)

    print('-' * 60)

    print(f'Total scripts: {len(results)}')

    print(f'Passed scripts: {passed}')

    print(f'Failed scripts: {len(failures)}')

    if results:

        percentage = passed / len(results) * 100

        print(f'Success rate: {percentage:.1f}%')

    if failures:

        print('\nFailed test scripts:')

        for name in failures:

            print(f' - {name}')

    else:

        print(

            '\nAll browser regression scripts '
            'passed successfully.'

        )

    print('=' * 60)

    return failures


# ---------------------------------------------------------
# Main regression runner
# ---------------------------------------------------------

def main():

    scripts = sorted(

        TEST_DIRECTORY.glob('*_smoke.py')

    )

    if not scripts:

        raise RuntimeError(

            'No smoke-test scripts were found.'

        )

    # Prevent newly added tests from silently using
    # incorrect account credentials.

    unknown_scripts = [

        script.name

        for script in scripts

        if script.name not in SCRIPT_ACCOUNTS

    ]

    if unknown_scripts:

        raise RuntimeError(

            'Missing account configuration for: '

            + ', '.join(unknown_scripts)

        )

    print('=' * 60)

    print('BLOODLINK BROWSER REGRESSION TESTS')

    print('=' * 60)

    print(f'Test directory: {TEST_DIRECTORY}')

    print(f'Test scripts discovered: {len(scripts)}')

    print('\nLoading development test credentials...\n')

    passwords = load_passwords(scripts)

    results = []

    for index, script in enumerate(scripts, start=1):

        print(

            f'\n[{index}/{len(scripts)}] '
            f'Running {script.name}',

            flush=True

        )

        account_key = SCRIPT_ACCOUNTS[script.name]

        if account_key is not None:

            account = TEST_ACCOUNTS[account_key]

            print(

                f"Account: {account['username']} | "
                f"Role: {account['role']}",

                flush=True

            )

        else:

            print(

                'Authentication: Mock session',

                flush=True

            )

        environment = build_test_environment(

            script.name,

            passwords

        )

        result = subprocess.run(

            [

                sys.executable,

                str(script)

            ],

            cwd=ROOT,

            env=environment,

            check=False

        )

        results.append(

            (script.name, result.returncode)

        )

    failures = display_summary(results)

    if failures:

        sys.exit(1)


if __name__ == '__main__':

    main()
