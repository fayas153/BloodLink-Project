from django.conf import settings

from rest_framework.exceptions import AuthenticationFailed

from rest_framework_simplejwt.authentication import (
    JWTAuthentication
)

from .models import AuthenticationSession


class SessionJWTAuthentication(JWTAuthentication):

    def get_user(self, validated_token):

        user = super().get_user(
            validated_token
        )

        session_id = validated_token.get('sid')

        if not session_id:

            if settings.AUTH_REQUIRE_SESSION:

                raise AuthenticationFailed(
                    'Authentication session required.'
                )

            return user

        try:

            session = AuthenticationSession.objects.get(

                uuid=session_id,

                user=user

            )

        except (
            AuthenticationSession.DoesNotExist,
            ValueError
        ):

            raise AuthenticationFailed(
                'Invalid authentication session.'
            )

        if not session.is_active:

            raise AuthenticationFailed(
                'Authentication session expired or revoked.'
            )

        return user