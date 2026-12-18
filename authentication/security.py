import hashlib
import hmac
import unicodedata

from django.conf import settings
from django.core.cache import cache

from rest_framework.exceptions import Throttled


def normalize_username(username):

    return unicodedata.normalize(
        'NFKC',
        str(username or '')
    ).strip().casefold()


def login_failure_key(username):

    normalized = normalize_username(username)

    digest = hmac.new(

        settings.SECRET_KEY.encode('utf-8'),

        normalized.encode('utf-8'),

        hashlib.sha256

    ).hexdigest()

    return f'bloodlink:login:failures:{digest}'


def get_login_failures(username):

    return int(

        cache.get(
            login_failure_key(username),
            0
        )

    )


def check_login_allowed(username):

    if not normalize_username(username):

        return

    failures = get_login_failures(username)

    if failures >= settings.AUTH_MAX_LOGIN_FAILURES:

        raise Throttled(

            detail=(
                'Too many login attempts. '
                'Please try again later.'
            )

        )


def record_login_failure(username):

    if not normalize_username(username):

        return

    key = login_failure_key(username)

    timeout = settings.AUTH_LOGIN_LOCK_SECONDS

    if cache.add(key, 1, timeout=timeout):

        return

    try:

        cache.incr(key)

    except ValueError:

        cache.add(
            key,
            1,
            timeout=timeout
        )


def clear_login_failures(username):

    cache.delete(
        login_failure_key(username)
    )