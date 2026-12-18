from copy import deepcopy

from .settings import *


# ==================================================
# END-TO-END TESTING CONFIGURATION
# ==================================================

BLOODLINK_E2E = True

DEBUG = False

ALLOWED_HOSTS = [
    '127.0.0.1',
    'localhost'
]


# ==================================================
# ISOLATED E2E DATABASE
# ==================================================

DATABASES = deepcopy(DATABASES)

DATABASES['default']['NAME'] = 'bloodlink_e2e_db'


# ==================================================
# TEST EMAIL BACKEND
# ==================================================

EMAIL_BACKEND = (
    'django.core.mail.backends.locmem.EmailBackend'
)


# ==================================================
# DISABLE EXTERNAL GEMINI INTEGRATION
# ==================================================

GEMINI_API_KEY = ''

GEMINI_MODEL = 'disabled-for-e2e'


# ==================================================
# ISOLATED MEDIA STORAGE
# ==================================================

MEDIA_ROOT = BASE_DIR / 'e2e_media'