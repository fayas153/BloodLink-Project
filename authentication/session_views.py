from django.conf import settings

from django.http import JsonResponse

from django.middleware.csrf import get_token

from django.utils.decorators import method_decorator

from django.views.decorators.csrf import csrf_protect

from django.views.decorators.http import require_GET

from rest_framework.views import APIView

from rest_framework.response import Response

from rest_framework.permissions import AllowAny

from rest_framework.exceptions import (
    AuthenticationFailed,
    ValidationError
)

from .serializers import (
    LoginSerializer,
    ProfileSerializer
)

from .security import (
    check_login_allowed,
    record_login_failure,
    clear_login_failures
)

from .session_services import (
    issue_session_tokens,
    rotate_session_tokens,
    decode_refresh_token,
    revoke_session
)

from .throttles import (
    LoginRateThrottle,
    TokenRefreshRateThrottle
)

from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.settings import api_settings

from django.db import transaction


@require_GET
def browser_csrf(request):

    response = JsonResponse({

        'csrf_token': get_token(request)

    })

    response['Cache-Control'] = 'no-store'

    return response


def set_refresh_cookie(response, refresh_token):

    response.set_cookie(

        key=settings.AUTH_REFRESH_COOKIE_NAME,

        value=refresh_token,

        max_age=min(

            int(
                api_settings.REFRESH_TOKEN_LIFETIME
                .total_seconds()
            ),

            settings.AUTH_SESSION_HOURS * 3600

        ),

        httponly=True,

        secure=settings.AUTH_REFRESH_COOKIE_SECURE,

        samesite=settings.AUTH_REFRESH_COOKIE_SAMESITE,

        path=settings.AUTH_REFRESH_COOKIE_PATH

    )

    response['Cache-Control'] = 'no-store'

    return response


@method_decorator(csrf_protect, name='dispatch')
class BrowserLoginView(APIView):

    permission_classes = [AllowAny]

    authentication_classes = []

    throttle_classes = [
        LoginRateThrottle
    ]


    def post(self, request):

        username = request.data.get(
            'username',
            ''
        )

        check_login_allowed(username)

        serializer = LoginSerializer(

            data=request.data,

            context={'request': request}

        )

        try:

            serializer.is_valid(
                raise_exception=True
            )

        except ValidationError:

            record_login_failure(username)

            raise

        user = serializer.validated_data['user']

        tokens = issue_session_tokens(user)

        clear_login_failures(username)

        response = Response({

            'message': 'Login successful',

            'access_token': tokens['access_token'],

            'user': ProfileSerializer(

                user,

                context={'request': request}

            ).data

        })

        return set_refresh_cookie(

            response,

            tokens['refresh_token']

        )


@method_decorator(csrf_protect, name='dispatch')
class BrowserRefreshView(APIView):

    permission_classes = [AllowAny]

    authentication_classes = []

    throttle_classes = [
        TokenRefreshRateThrottle
    ]


    def post(self, request):

        raw_token = request.COOKIES.get(
            settings.AUTH_REFRESH_COOKIE_NAME
        )

        if not raw_token:

            return Response(

                {'detail': 'Refresh token required.'},

                status=401

            )

        try:

            tokens = rotate_session_tokens(
                raw_token
            )

        except AuthenticationFailed:

            response = Response(

                {'detail': 'Authentication session expired.'},

                status=401

            )

            response.delete_cookie(

                settings.AUTH_REFRESH_COOKIE_NAME,

                path=settings.AUTH_REFRESH_COOKIE_PATH,

                samesite=settings.AUTH_REFRESH_COOKIE_SAMESITE

            )

            response['Cache-Control'] = 'no-store'

            return response

        response = Response({

            'access': tokens['access']

        })

        return set_refresh_cookie(

            response,

            tokens['refresh']

        )


@method_decorator(csrf_protect, name='dispatch')
class BrowserLogoutView(APIView):

    permission_classes = [AllowAny]

    authentication_classes = []


    def post(self, request):

        raw_token = request.COOKIES.get(
            settings.AUTH_REFRESH_COOKIE_NAME
        )

        if raw_token:

            try:

                token = decode_refresh_token(
                    raw_token
                )

                from django.contrib.auth import (
                    get_user_model
                )

                user = get_user_model().objects.filter(

                    **{

                        api_settings.USER_ID_FIELD:
                            token.get(
                                api_settings.USER_ID_CLAIM
                            )

                    }

                ).first()

                if user and token.get('sid'):

                    with transaction.atomic():

                        revoke_session(

                            token['sid'],

                            user,

                            reason='logout'

                        )

                        try:

                            RefreshToken(
                                raw_token
                            ).blacklist()

                        except TokenError:

                            pass

            except AuthenticationFailed:

                pass

        response = Response({

            'message': 'Logged out successfully'

        })

        response.delete_cookie(

            settings.AUTH_REFRESH_COOKIE_NAME,

            path=settings.AUTH_REFRESH_COOKIE_PATH,

            samesite=settings.AUTH_REFRESH_COOKIE_SAMESITE

        )

        response['Cache-Control'] = 'no-store'

        return response