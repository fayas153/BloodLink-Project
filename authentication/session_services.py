from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from rest_framework.exceptions import AuthenticationFailed

from rest_framework_simplejwt.settings import api_settings

from rest_framework_simplejwt.tokens import (
    RefreshToken,
    UntypedToken
)

from rest_framework_simplejwt.exceptions import TokenError

from .models import AuthenticationSession


User = get_user_model()


def issue_session_tokens(user):

    with transaction.atomic():

        user = User.objects.select_for_update().get(
            pk=user.pk
        )

        if not user.is_active:

            raise AuthenticationFailed(
                'Authentication failed.'
            )

        refresh = RefreshToken.for_user(user)

        session = AuthenticationSession.objects.create(

            user=user,

            current_refresh_jti=str(
                refresh[api_settings.JTI_CLAIM]
            ),

            expires_at=(
                timezone.now()
                + timedelta(
                    hours=settings.AUTH_SESSION_HOURS
                )
            )

        )

        refresh['sid'] = str(session.uuid)

        return {

            'access_token': str(
                refresh.access_token
            ),

            'refresh_token': str(refresh)

        }


def decode_refresh_token(raw_token):

    try:

        token = UntypedToken(raw_token)

    except TokenError:

        raise AuthenticationFailed(
            'Invalid or expired refresh token.'
        )

    if token.get(
        api_settings.TOKEN_TYPE_CLAIM
    ) != 'refresh':

        raise AuthenticationFailed(
            'Invalid refresh token.'
        )

    return token


def rotate_session_tokens(raw_token):

    token = decode_refresh_token(raw_token)

    session_id = token.get('sid')

    token_jti = str(
        token.get(api_settings.JTI_CLAIM, '')
    )

    token_user_id = token.get(
        api_settings.USER_ID_CLAIM
    )

    if not session_id or not token_jti:

        raise AuthenticationFailed(
            'Invalid authentication session.'
        )

    error = None

    result = None

    with transaction.atomic():

        try:

            user = User.objects.select_for_update().get(
                **{
                    api_settings.USER_ID_FIELD:
                        token_user_id
                }
            )

            session = (

                AuthenticationSession.objects

                .select_for_update()

                .get(
                    uuid=session_id,
                    user=user
                )

            )

        except (
            User.DoesNotExist,
            AuthenticationSession.DoesNotExist,
            ValueError
        ):

            raise AuthenticationFailed(
                'Invalid authentication session.'
            )

        now = timezone.now()

        if not session.is_active or not user.is_active:

            error = 'Authentication session expired or revoked.'

        elif session.current_refresh_jti != token_jti:

            session.revoked_at = now

            session.revocation_reason = 'refresh_replay'

            session.save(

                update_fields=[
                    'revoked_at',
                    'revocation_reason'
                ]

            )

            error = 'Authentication session revoked.'

        else:

            try:

                previous = RefreshToken(raw_token)

                previous.blacklist()

            except TokenError:

                session.revoked_at = now

                session.revocation_reason = (
                    'invalid_refresh_token'
                )

                session.save(

                    update_fields=[
                        'revoked_at',
                        'revocation_reason'
                    ]

                )

                error = 'Invalid refresh token.'

            if error is None:

                replacement = RefreshToken.for_user(
                    user
                )

                replacement['sid'] = str(
                    session.uuid
                )

                session.current_refresh_jti = str(

                    replacement[
                        api_settings.JTI_CLAIM
                    ]

                )

                session.last_used_at = now

                session.save(

                    update_fields=[
                        'current_refresh_jti',
                        'last_used_at'
                    ]

                )

                result = {

                    'access': str(
                        replacement.access_token
                    ),

                    'refresh': str(replacement)

                }

    if error is not None:

        raise AuthenticationFailed(error)

    return result


def revoke_session(session_id, user, reason='logout'):

    return AuthenticationSession.objects.filter(

        uuid=session_id,

        user=user,

        revoked_at__isnull=True

    ).update(

        revoked_at=timezone.now(),

        revocation_reason=reason

    )


def revoke_all_user_sessions(user, reason='account_disabled'):

    return AuthenticationSession.objects.filter(

        user=user,

        revoked_at__isnull=True

    ).update(

        revoked_at=timezone.now(),

        revocation_reason=reason

    )