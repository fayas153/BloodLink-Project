from .settings import *


# ==================================================
# BLOODLINK AUTOMATED TEST CONFIGURATION
# ==================================================

DEBUG = False


# ==================================================
# ISOLATED TEST CACHE
# ==================================================

CACHES = {

    'default': {

        'BACKEND':
            'django.core.cache.backends.locmem.LocMemCache',

        'LOCATION':
            'bloodlink-automated-test-cache',

    },

}


# ==================================================
# CUSTOM TEST RUNNER
# ==================================================

TEST_RUNNER = 'bloodlink.test_runner.BloodLinkTestRunner'


# ==================================================
# TEST EMAIL CONFIGURATION
# ==================================================

EMAIL_BACKEND = (
    'django.core.mail.backends.locmem.EmailBackend'
)


# ==================================================
# TEST MEDIA CONFIGURATION
# ==================================================

MEDIA_ROOT = BASE_DIR / 'test_media'


# ==================================================
# STRICT JWT SESSION AUTHENTICATION
# ==================================================

AUTH_REQUIRE_SESSION = True