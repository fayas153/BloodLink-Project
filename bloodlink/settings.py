
"""
Django settings for bloodlink project.
"""

from pathlib import Path
from datetime import timedelta
from decouple import Config, RepositoryEnv


# ==================================================
# BASE DIRECTORY
# ==================================================

BASE_DIR = Path(__file__).resolve().parent.parent


# ==================================================
# ENVIRONMENT CONFIGURATION
# ==================================================

config = Config(
    RepositoryEnv(str(BASE_DIR.parent / '.env'))
)


# ==================================================
# SECURITY SETTINGS
# ==================================================

SECRET_KEY = config('SECRET_KEY')

DEBUG = config(
    'DEBUG',
    default=False,
    cast=bool
)

ALLOWED_HOSTS = [
    'localhost',
    '127.0.0.1',
]

# Prevent JavaScript from directly reading
# the CSRF cookie.

CSRF_COOKIE_HTTPONLY = True

CSRF_COOKIE_SAMESITE = 'Strict'

# Local HTTP development only.

CSRF_COOKIE_SECURE = False

SESSION_COOKIE_HTTPONLY = True

SESSION_COOKIE_SAMESITE = 'Lax'

SESSION_COOKIE_SECURE = False

# Prevent clickjacking.

X_FRAME_OPTIONS = 'DENY'

# Prevent MIME type sniffing.

SECURE_CONTENT_TYPE_NOSNIFF = True


# ==================================================
# APPLICATION DEFINITION
# ==================================================

INSTALLED_APPS = [

    # Django applications

    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    # Third-party applications

    'rest_framework',
    'rest_framework_simplejwt',
    'rest_framework_simplejwt.token_blacklist',
    'corsheaders',
    'django_filters',

    # Custom applications

    'authentication',
    'blood',
    'frontend',

]


# ==================================================
# MIDDLEWARE
# ==================================================

MIDDLEWARE = [

    'django.middleware.security.SecurityMiddleware',

    'corsheaders.middleware.CorsMiddleware',

    'django.contrib.sessions.middleware.SessionMiddleware',

    'django.middleware.common.CommonMiddleware',

    'django.middleware.csrf.CsrfViewMiddleware',

    'django.contrib.auth.middleware.AuthenticationMiddleware',

    'django.contrib.messages.middleware.MessageMiddleware',

    'django.middleware.clickjacking.XFrameOptionsMiddleware',

]


# ==================================================
# URL CONFIGURATION
# ==================================================

ROOT_URLCONF = 'bloodlink.urls'


# ==================================================
# TEMPLATES CONFIGURATION
# ==================================================

TEMPLATES = [

    {

        'BACKEND':
            'django.template.backends.django.DjangoTemplates',

        'DIRS': [
            BASE_DIR / 'templates'
        ],

        'APP_DIRS': True,

        'OPTIONS': {

            'context_processors': [

                'django.template.context_processors.request',

                'django.contrib.auth.context_processors.auth',

                'django.contrib.messages.context_processors.messages',

            ],

        },

    },

]


# ==================================================
# WSGI CONFIGURATION
# ==================================================

WSGI_APPLICATION = 'bloodlink.wsgi.application'


# ==================================================
# MYSQL DATABASE CONFIGURATION
# ==================================================

DATABASES = {

    'default': {

        'ENGINE': 'django.db.backends.mysql',

        'NAME': config('DB_NAME'),

        'USER': config('DB_USER'),

        'PASSWORD': config('DB_PASSWORD'),

        'HOST': config(
            'DB_HOST',
            default='localhost'
        ),

        'PORT': config(
            'DB_PORT',
            default=3306,
            cast=int
        ),

        'OPTIONS': {

            'charset': 'utf8mb4',

            'init_command':
                "SET sql_mode='STRICT_TRANS_TABLES'",

        },

    },

}


# ==================================================
# PASSWORD VALIDATION
# ==================================================

AUTH_PASSWORD_VALIDATORS = [

    {
        'NAME':
            'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },

    {
        'NAME':
            'django.contrib.auth.password_validation.MinimumLengthValidator',
    },

    {
        'NAME':
            'django.contrib.auth.password_validation.CommonPasswordValidator',
    },

    {
        'NAME':
            'django.contrib.auth.password_validation.NumericPasswordValidator',
    },

]


# ==================================================
# INTERNATIONALIZATION
# ==================================================

LANGUAGE_CODE = 'en-us'

TIME_ZONE = 'Asia/Kolkata'

USE_I18N = True

USE_TZ = True


# ==================================================
# STATIC FILES
# ==================================================

STATIC_URL = '/static/'

STATICFILES_DIRS = [

    BASE_DIR / 'static',

]

STATIC_ROOT = BASE_DIR / 'staticfiles'


# ==================================================
# MEDIA FILES
# ==================================================

MEDIA_URL = '/media/'

MEDIA_ROOT = BASE_DIR / 'media'


# ==================================================
# DEFAULT PRIMARY KEY
# ==================================================

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


# ==================================================
# CUSTOM USER MODEL
# ==================================================

AUTH_USER_MODEL = 'authentication.Profile'


# ==================================================
# DJANGO REST FRAMEWORK CONFIGURATION
# ==================================================

REST_FRAMEWORK = {

    # Session-based JWT authentication

    'DEFAULT_AUTHENTICATION_CLASSES': [

        'authentication.jwt_authentication.SessionJWTAuthentication',

    ],

    # Default permissions

    'DEFAULT_PERMISSION_CLASSES': [

        'rest_framework.permissions.IsAuthenticated',

    ],

    # Filtering, searching and ordering

    'DEFAULT_FILTER_BACKENDS': [

        'django_filters.rest_framework.DjangoFilterBackend',

        'rest_framework.filters.SearchFilter',

        'rest_framework.filters.OrderingFilter',

    ],

    # Pagination

    'DEFAULT_PAGINATION_CLASS':
        'rest_framework.pagination.PageNumberPagination',

    'PAGE_SIZE': 10,

}


# ==================================================
# PHASE 17 - DEVELOPMENT THROTTLE RATES
# ==================================================

# These permissive limits are intended for local
# development and automated regression testing.
#
# Production settings must override these limits
# with stricter security-focused configurations.

REST_FRAMEWORK['DEFAULT_THROTTLE_RATES'] = {

    # General API rate limits

    'anon': '1000/hour',

    'user': '10000/hour',

    # Authentication rate limits

    'login': '1000/hour',

    'registration': '1000/hour',

    'token_refresh': '1000/hour',

    # AI coordination rate limit

    'ai_coordination': '1000/hour',

    # Report submission rate limit

    'report_submission': '1000/hour',

}


# ==================================================
# JWT CONFIGURATION
# ==================================================

SIMPLE_JWT = {

    'ACCESS_TOKEN_LIFETIME':
        timedelta(minutes=30),

    'REFRESH_TOKEN_LIFETIME':
        timedelta(days=7),

    'ROTATE_REFRESH_TOKENS': True,

    'BLACKLIST_AFTER_ROTATION': True,

    'AUTH_HEADER_TYPES': ('Bearer',),

}


# ==================================================
# CORS CONFIGURATION
# ==================================================

# BloodLink frontend is served directly through Django.
# Cross-origin frontend access is not required.

CORS_ALLOW_ALL_ORIGINS = False

CORS_ALLOWED_ORIGINS = []

CORS_ALLOW_CREDENTIALS = False


# ==================================================
# GEMINI AI CONFIGURATION
# ==================================================

GEMINI_API_KEY = config(

    'GEMINI_API_KEY',

    default=''

)

GEMINI_MODEL = config(

    'GEMINI_MODEL',

    default='gemini-3.8-flash'

)

GEMINI_TIMEOUT_MS = config(

    'GEMINI_TIMEOUT_MS',

    default=15000,

    cast=int

)


# ==================================================
# EMAIL CONFIGURATION
# ==================================================

EMAIL_BACKEND = config(

    'EMAIL_BACKEND',

    default='django.core.mail.backends.console.EmailBackend'

)

EMAIL_HOST = config(

    'EMAIL_HOST',

    default='smtp.gmail.com'

)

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

EMAIL_HOST_USER = config(

    'EMAIL_HOST_USER',

    default=''

)

EMAIL_HOST_PASSWORD = config(

    'EMAIL_HOST_PASSWORD',

    default=''

)

DEFAULT_FROM_EMAIL = config(

    'DEFAULT_FROM_EMAIL',

    default=EMAIL_HOST_USER or 'bloodlink@example.com'

)

EMAIL_TIMEOUT = config(

    'EMAIL_TIMEOUT',

    default=10,

    cast=int

)


# ==================================================
# BLOODLINK NOTIFICATION CONFIGURATION
# ==================================================

BLOODLINK_FRONTEND_URL = config(

    'BLOODLINK_FRONTEND_URL',

    default='http://127.0.0.1:8000'

)

DONOR_ALERT_RADIUS_KM = config(

    'DONOR_ALERT_RADIUS_KM',

    default=10,

    cast=int

)

DONOR_ALERT_LIMIT = config(

    'DONOR_ALERT_LIMIT',

    default=20,

    cast=int

)


# ==================================================
# ACCOUNT LOGIN SECURITY
# ==================================================

AUTH_MAX_LOGIN_FAILURES = config(

    'AUTH_MAX_LOGIN_FAILURES',

    default=5,

    cast=int

)

AUTH_LOGIN_LOCK_SECONDS = config(

    'AUTH_LOGIN_LOCK_SECONDS',

    default=900,

    cast=int

)


# ==================================================
# AUTHENTICATION SESSION SECURITY
# ==================================================

AUTH_SESSION_HOURS = config(

    'AUTH_SESSION_HOURS',

    default=24,

    cast=int

)

# Keep legacy compatibility until all existing
# authentication and frontend tests are verified.
#
# Enable strict session authentication through .env
# after successful compatibility verification.

AUTH_REQUIRE_SESSION = config(

    'AUTH_REQUIRE_SESSION',

    default=False,

    cast=bool

)


# ==================================================
# BROWSER AUTHENTICATION COOKIE CONFIGURATION
# ==================================================

AUTH_REFRESH_COOKIE_NAME = 'bloodlink_refresh'

AUTH_REFRESH_COOKIE_PATH = '/api/auth/browser/'

AUTH_REFRESH_COOKIE_SAMESITE = 'Strict'

# False for local HTTP development only.
# Production settings must override this to True.

AUTH_REFRESH_COOKIE_SECURE = False
