
from copy import deepcopy

from datetime import timedelta

from decouple import Csv

from .settings import *


# ==================================================
# CORE SECURITY
# ==================================================

DEBUG = False

SECRET_KEY = config('SECRET_KEY')

ALLOWED_HOSTS = config(

    'ALLOWED_HOSTS',

    cast=Csv()

)

CSRF_TRUSTED_ORIGINS = config(

    'CSRF_TRUSTED_ORIGINS',

    default='',

    cast=Csv()

)

SECURE_SSL_REDIRECT = True

SECURE_PROXY_SSL_HEADER = (

    'HTTP_X_FORWARDED_PROTO',

    'https'

)

SESSION_COOKIE_SECURE = True

SESSION_COOKIE_HTTPONLY = True

SESSION_COOKIE_SAMESITE = 'Lax'

CSRF_COOKIE_SECURE = True

CSRF_COOKIE_SAMESITE = 'Lax'

SECURE_CONTENT_TYPE_NOSNIFF = True

SECURE_REFERRER_POLICY = 'same-origin'

X_FRAME_OPTIONS = 'DENY'

SECURE_HSTS_SECONDS = 300

SECURE_HSTS_INCLUDE_SUBDOMAINS = False

SECURE_HSTS_PRELOAD = False


# ==================================================
# CORS
# ==================================================

CORS_ALLOW_ALL_ORIGINS = False

CORS_ALLOWED_ORIGINS = []

CORS_ALLOW_CREDENTIALS = False


# ==================================================
# DATABASE
# ==================================================

DATABASES = deepcopy(DATABASES)

DATABASES['default'].update({

    'NAME': config('DB_NAME'),

    'USER': config('DB_USER'),

    'PASSWORD': config('DB_PASSWORD'),

    'HOST': config(
        'DB_HOST',
        default='127.0.0.1'
    ),

    'PORT': config(
        'DB_PORT',
        default='3306'
    ),

    'CONN_MAX_AGE': 60,

    'CONN_HEALTH_CHECKS': True

})


# ==================================================
# REDIS CACHE
# ==================================================

# Production authentication protection requires
# a shared Redis cache across application workers.
#
# Do not fall back to a local-memory cache when
# the production Redis service is unavailable.

CACHES = {

    'default': {

        'BACKEND': (
            'django.core.cache.backends.redis.RedisCache'
        ),

        'LOCATION': config('REDIS_URL'),

        'TIMEOUT': 300,

        'KEY_PREFIX': 'bloodlink-production'

    }

}


# ==================================================
# REST FRAMEWORK
# ==================================================

REST_FRAMEWORK = deepcopy(REST_FRAMEWORK)


# Session-aware JWT authentication

REST_FRAMEWORK['DEFAULT_AUTHENTICATION_CLASSES'] = [

    'authentication.jwt_authentication.SessionJWTAuthentication'

]


# Global API throttling

REST_FRAMEWORK['DEFAULT_THROTTLE_CLASSES'] = [

    'rest_framework.throttling.AnonRateThrottle',

    'rest_framework.throttling.UserRateThrottle'

]


# Production API rate limits

REST_FRAMEWORK['DEFAULT_THROTTLE_RATES'] = {

    'anon': '30/minute',

    'user': '120/minute',

    'login': '10/minute',

    'registration': '3/minute',

    'token_refresh': '30/minute',

    'ai_coordination': '5/minute',

    'report_submission': '10/hour'

}


# Disable browsable API in production

REST_FRAMEWORK['DEFAULT_RENDERER_CLASSES'] = [

    'rest_framework.renderers.JSONRenderer'

]


# Trusted reverse proxy configuration

REST_FRAMEWORK['NUM_PROXIES'] = 1


# ==================================================
# JWT CONFIGURATION
# ==================================================

SIMPLE_JWT = deepcopy(SIMPLE_JWT)

SIMPLE_JWT.update({

    'ACCESS_TOKEN_LIFETIME': timedelta(
        minutes=10
    ),

    'REFRESH_TOKEN_LIFETIME': timedelta(
        days=1
    ),

    'ROTATE_REFRESH_TOKENS': True,

    'BLACKLIST_AFTER_ROTATION': True,

    'UPDATE_LAST_LOGIN': False,

    'SIGNING_KEY': config(
        'JWT_SIGNING_KEY'
    )

})


# ==================================================
# PHASE 17 - AUTHENTICATION SESSION SECURITY
# ==================================================

# Reject legacy JWT tokens in production.

AUTH_REQUIRE_SESSION = True


# Maximum authentication session lifetime.

AUTH_SESSION_HOURS = 24


# Require HTTPS for refresh cookies.

AUTH_REFRESH_COOKIE_SECURE = True


# Maximum failed login attempts.

AUTH_MAX_LOGIN_FAILURES = 5


# Account login restriction duration.
# 900 seconds = 15 minutes.

AUTH_LOGIN_LOCK_SECONDS = 900


# ==================================================
# PHASE 17 - PRODUCTION PASSWORD VALIDATION
# ==================================================

AUTH_PASSWORD_VALIDATORS = [

    # Prevent passwords that are too similar
    # to the user's personal information.

    {

        'NAME': (
            'django.contrib.auth.password_validation.'
            'UserAttributeSimilarityValidator'
        )

    },

    # Require a minimum password length
    # of 12 characters in production.

    {

        'NAME': (
            'django.contrib.auth.password_validation.'
            'MinimumLengthValidator'
        ),

        'OPTIONS': {

            'min_length': 12

        }

    },

    # Reject commonly used passwords.

    {

        'NAME': (
            'django.contrib.auth.password_validation.'
            'CommonPasswordValidator'
        )

    },

    # Reject entirely numeric passwords.

    {

        'NAME': (
            'django.contrib.auth.password_validation.'
            'NumericPasswordValidator'
        )

    }

]


# ==================================================
# STATIC FILES
# ==================================================

STATIC_ROOT = BASE_DIR / 'staticfiles'

STORAGES = {

    'default': {

        'BACKEND': (
            'django.core.files.storage.FileSystemStorage'
        )

    },

    'staticfiles': {

        'BACKEND': (
            'django.contrib.staticfiles.storage.'
            'ManifestStaticFilesStorage'
        )

    }

}


# ==================================================
# MEDIA FILES
# ==================================================

MEDIA_ROOT = BASE_DIR / 'media'

DATA_UPLOAD_MAX_MEMORY_SIZE = 2 * 1024 * 1024

FILE_UPLOAD_MAX_MEMORY_SIZE = 2 * 1024 * 1024


# ==================================================
# EMAIL
# ==================================================

EMAIL_BACKEND = config(

    'EMAIL_BACKEND',

    default=(
        'django.core.mail.backends.smtp.EmailBackend'
    )

)

EMAIL_HOST = config('EMAIL_HOST')

EMAIL_PORT = config(

    'EMAIL_PORT',

    default=587,

    cast=int

)

EMAIL_USE_TLS = config(

    'EMAIL_USE_TLS',

    default=True,

    cast=bool

)

EMAIL_HOST_USER = config('EMAIL_HOST_USER')

EMAIL_HOST_PASSWORD = config(

    'EMAIL_HOST_PASSWORD'

)

DEFAULT_FROM_EMAIL = config(

    'DEFAULT_FROM_EMAIL'

)

EMAIL_TIMEOUT = config(

    'EMAIL_TIMEOUT',

    default=10,

    cast=int

)


# ==================================================
# GEMINI
# ==================================================

GEMINI_API_KEY = config(

    'GEMINI_API_KEY',

    default=''

)

GEMINI_MODEL = config(

    'GEMINI_MODEL',

    default=''

)

GEMINI_TIMEOUT_MS = config(

    'GEMINI_TIMEOUT_MS',

    default=15000,

    cast=int

)


# ==================================================
# BLOODLINK FRONTEND CONFIGURATION
# ==================================================

BLOODLINK_FRONTEND_URL = config(

    'BLOODLINK_FRONTEND_URL'

)


# ==================================================
# PRODUCTION LOGGING
# ==================================================

LOGGING = {

    'version': 1,

    'disable_existing_loggers': False,

    'formatters': {

        'standard': {

            'format': (
                '{asctime} {levelname} '
                '{name} {message}'
            ),

            'style': '{'

        }

    },

    'handlers': {

        'console': {

            'class': 'logging.StreamHandler',

            'formatter': 'standard'

        }

    },

    'root': {

        'handlers': ['console'],

        'level': config(

            'LOG_LEVEL',

            default='INFO'

        )

    },

    'loggers': {

        'django.request': {

            'handlers': ['console'],

            'level': 'WARNING',

            'propagate': False

        },

        'django.db.backends': {

            'handlers': ['console'],

            'level': 'WARNING',

            'propagate': False

        },

        'blood': {

            'handlers': ['console'],

            'level': 'INFO',

            'propagate': False

        },

        'authentication': {

            'handlers': ['console'],

            'level': 'INFO',

            'propagate': False

        }

    }

}
