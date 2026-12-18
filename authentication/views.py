from django.conf import settings
from django.shortcuts import get_object_or_404
from django.db import transaction

from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response

from rest_framework.generics import (
    ListAPIView,
    RetrieveAPIView
)

from rest_framework.permissions import (
    AllowAny,
    IsAuthenticated
)

from rest_framework.parsers import (
    JSONParser,
    MultiPartParser,
    FormParser
)

from rest_framework.exceptions import (
    ValidationError,
    AuthenticationFailed
)

from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.views import TokenRefreshView

from rest_framework_simplejwt.token_blacklist.models import (
    OutstandingToken,
    BlacklistedToken
)

from .models import (
    Profile,
    RoleChoices,
    AdminAuditLog,
    AuditActionChoices
)

from .permissions import IsAdmin

from .serializers import (
    ProfileSerializer,
    RegisterSerializer,
    LoginSerializer,
    LogoutSerializer,
    AdminProfileSerializer,
    AccountVerificationSerializer,
    AccountStatusSerializer,
    AdminAuditLogSerializer
)

from .security import (
    check_login_allowed,
    record_login_failure,
    clear_login_failures
)

from .throttles import (
    LoginRateThrottle,
    RegistrationRateThrottle,
    TokenRefreshRateThrottle
)

from .audit import create_admin_audit

from .session_services import (
    issue_session_tokens,
    decode_refresh_token,
    rotate_session_tokens,
    revoke_session,
    revoke_all_user_sessions
)


# ==================================================
# USER REGISTRATION API
# ==================================================

class UserRegisterView(APIView):

    permission_classes = [AllowAny]

    authentication_classes = []

    serializer_class = RegisterSerializer

    throttle_classes = [
        RegistrationRateThrottle
    ]

    def post(self, request, *args, **kwargs):

        serializer = self.serializer_class(
            data=request.data
        )

        if serializer.is_valid():

            profile = serializer.save()

            data = {
                'msg': 'Account created successfully',
                'user': ProfileSerializer(
                    profile,
                    context={'request': request}
                ).data
            }

            return Response(
                data,
                status=status.HTTP_201_CREATED
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )


# ==================================================
# LOGIN API
# ==================================================

class LoginView(APIView):

    permission_classes = [AllowAny]

    authentication_classes = []

    serializer_class = LoginSerializer

    throttle_classes = [
        LoginRateThrottle
    ]

    def post(self, request, *args, **kwargs):

        username = request.data.get(
            'username',
            ''
        )

        check_login_allowed(username)

        serializer = self.serializer_class(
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

        data = {
            'msg': 'Login successful',

            'refresh_token':
                tokens['refresh_token'],

            'access_token':
                tokens['access_token'],

            'user': ProfileSerializer(
                user,
                context={'request': request}
            ).data
        }

        response = Response(
            data,
            status=status.HTTP_200_OK
        )

        response['Cache-Control'] = 'no-store'

        return response


# ==================================================
# SECURE TOKEN REFRESH API
# ==================================================

class SecureTokenRefreshView(TokenRefreshView):

    throttle_classes = [
        TokenRefreshRateThrottle
    ]

    def post(self, request, *args, **kwargs):

        raw_token = request.data.get('refresh')

        if (
            not isinstance(raw_token, str)
            or not raw_token.strip()
        ):

            raise AuthenticationFailed(
                'Refresh token required.'
            )

        token = decode_refresh_token(raw_token)

        # Session-aware token rotation.

        if 'sid' in token:

            tokens = rotate_session_tokens(
                raw_token
            )

            response = Response(
                tokens,
                status=status.HTTP_200_OK
            )

            response['Cache-Control'] = 'no-store'

            return response

        # Reject legacy tokens in strict mode.

        if settings.AUTH_REQUIRE_SESSION:

            raise AuthenticationFailed(
                'Authentication session required.'
            )

        # Temporary development compatibility.

        response = super().post(
            request,
            *args,
            **kwargs
        )

        response['Cache-Control'] = 'no-store'

        return response


# ==================================================
# LOGOUT API
# ==================================================

class LogoutView(APIView):

    permission_classes = [IsAuthenticated]

    serializer_class = LogoutSerializer

    @transaction.atomic
    def post(self, request, *args, **kwargs):

        serializer = self.serializer_class(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        refresh_token = serializer.validated_data[
            'refresh_token'
        ]

        try:

            token = RefreshToken(refresh_token)

            token_user_id = token.get(
                api_settings.USER_ID_CLAIM
            )

            current_user_id = getattr(
                request.user,
                api_settings.USER_ID_FIELD
            )

            # Prevent cross-account logout.

            if str(token_user_id) != str(current_user_id):

                return Response(
                    {
                        'msg':
                            'Token does not belong to this user'
                    },
                    status=status.HTTP_403_FORBIDDEN
                )

            # Prevent cross-session logout.

            access_session_id = (
                request.auth.get('sid')
                if request.auth is not None
                else None
            )

            refresh_session_id = token.get('sid')

            if access_session_id != refresh_session_id:

                return Response(
                    {
                        'msg':
                            'Token does not belong to the current session'
                    },
                    status=status.HTTP_403_FORBIDDEN
                )

            # Lock the user before changing sessions.

            user = Profile.objects.select_for_update().get(
                pk=request.user.pk
            )

            # Validate again after acquiring the lock.

            token = RefreshToken(refresh_token)

            # Revoke the corresponding session.

            if refresh_session_id:

                revoke_session(
                    session_id=refresh_session_id,
                    user=user,
                    reason='logout'
                )

            # Blacklist the refresh token.

            token.blacklist()

            response = Response(
                {
                    'msg': 'Logout successful'
                },
                status=status.HTTP_200_OK
            )

            response['Cache-Control'] = 'no-store'

            return response

        except TokenError:

            return Response(
                {
                    'msg':
                        'Invalid or expired refresh token'
                },
                status=status.HTTP_400_BAD_REQUEST
            )


# ==================================================
# PROFILE RETRIEVAL AND UPDATE API
# ==================================================

class ProfileView(APIView):

    permission_classes = [IsAuthenticated]

    serializer_class = ProfileSerializer

    parser_classes = [
        JSONParser,
        MultiPartParser,
        FormParser,
    ]

    def get(self, request, *args, **kwargs):

        serializer = self.serializer_class(
            request.user,
            context={'request': request}
        )

        response = Response(
            serializer.data,
            status=status.HTTP_200_OK
        )

        response['Cache-Control'] = 'no-store'

        return response

    def patch(self, request, *args, **kwargs):

        serializer = self.serializer_class(
            request.user,
            data=request.data,
            partial=True,
            context={'request': request}
        )

        if serializer.is_valid():

            serializer.save()

            data = {
                'msg': 'Profile updated successfully',
                'user': serializer.data
            }

            response = Response(
                data,
                status=status.HTTP_200_OK
            )

            response['Cache-Control'] = 'no-store'

            return response

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )


# ==================================================
# ADMIN USER LIST API
# ==================================================

class AdminUserListView(ListAPIView):

    permission_classes = [IsAdmin]

    serializer_class = AdminProfileSerializer

    queryset = Profile.objects.all().order_by('-id')

    filterset_fields = [
        'role',
        'is_verified',
        'is_active',
        'city',
        'district',
    ]

    search_fields = [
        'username',
        'first_name',
        'last_name',
        'email',
        'phone',
        'city',
    ]

    ordering_fields = [
        'id',
        'username',
        'created_at',
    ]


# ==================================================
# ADMIN USER DETAIL API
# ==================================================

class AdminUserDetailView(APIView):

    permission_classes = [IsAdmin]

    serializer_class = AdminProfileSerializer

    def get(self, request, pk, *args, **kwargs):

        profile = get_object_or_404(
            Profile,
            pk=pk
        )

        serializer = self.serializer_class(
            profile,
            context={'request': request}
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )


# ==================================================
# ACCOUNT VERIFICATION API
# ==================================================

class AccountVerificationView(APIView):

    permission_classes = [IsAdmin]

    serializer_class = AccountVerificationSerializer

    @transaction.atomic
    def patch(self, request, pk, *args, **kwargs):

        profile = get_object_or_404(
            Profile.objects.select_for_update(),
            pk=pk
        )

        # Protect administrative accounts.

        if (
            profile.role == RoleChoices.ADMIN
            or profile.is_superuser
            or profile.is_staff
        ):

            return Response(
                {
                    'msg':
                        'Administrative accounts cannot be modified using this API'
                },
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = self.serializer_class(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        # Institution profile validation.

        if serializer.validated_data['is_verified']:

            from blood.models import Hospital, BloodBank

            if profile.role == RoleChoices.HOSPITAL:

                if not Hospital.objects.filter(
                    user=profile,
                    active_status=True
                ).exists():

                    raise ValidationError({
                        'detail':
                            'Hospital profile must be registered before verification.'
                    })

            elif profile.role == RoleChoices.BLOOD_BANK:

                if not BloodBank.objects.filter(
                    user=profile,
                    active_status=True
                ).exists():

                    raise ValidationError({
                        'detail':
                            'Blood bank profile must be registered before verification.'
                    })

        previous_verified = profile.is_verified

        profile.is_verified = serializer.validated_data[
            'is_verified'
        ]

        profile.save(
            update_fields=[
                'is_verified',
                'updated_at',
            ]
        )

        # Record administrative audit log.

        if previous_verified != profile.is_verified:

            create_admin_audit(
                actor=request.user,
                action=AuditActionChoices.ACCOUNT_VERIFICATION,
                target_type='Profile',
                target_identifier=profile.pk,
                previous_value={
                    'is_verified': previous_verified
                },
                new_value={
                    'is_verified': profile.is_verified
                }
            )

        if profile.is_verified:

            message = 'Account verified successfully'

        else:

            message = (
                'Account verification removed successfully'
            )

        return Response(
            {
                'msg': message,
                'user': AdminProfileSerializer(
                    profile,
                    context={'request': request}
                ).data
            },
            status=status.HTTP_200_OK
        )


# ==================================================
# ACCOUNT ACTIVATION AND DEACTIVATION API
# ==================================================

class AccountStatusView(APIView):

    permission_classes = [IsAdmin]

    serializer_class = AccountStatusSerializer

    @transaction.atomic
    def patch(self, request, pk, *args, **kwargs):

        profile = get_object_or_404(
            Profile.objects.select_for_update(),
            pk=pk
        )

        # Protect administrative accounts.

        if (
            profile.pk == request.user.pk
            or profile.role == RoleChoices.ADMIN
            or profile.is_superuser
            or profile.is_staff
        ):

            return Response(
                {
                    'msg':
                        'Administrative accounts cannot be modified using this API'
                },
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = self.serializer_class(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        previous_active = profile.is_active

        profile.is_active = serializer.validated_data[
            'is_active'
        ]

        profile.save(
            update_fields=[
                'is_active',
                'updated_at',
            ]
        )

        if not profile.is_active:

            # Revoke all authentication sessions.

            revoke_all_user_sessions(
                user=profile,
                reason='account_disabled'
            )

            # Blacklist outstanding refresh tokens.

            tokens = OutstandingToken.objects.filter(
                user=profile
            )

            for token in tokens:

                BlacklistedToken.objects.get_or_create(
                    token=token
                )

            message = 'Account deactivated successfully'

        else:

            message = 'Account activated successfully'

        # Preserve administrative audit logging.

        if previous_active != profile.is_active:

            create_admin_audit(
                actor=request.user,
                action=AuditActionChoices.ACCOUNT_STATUS,
                target_type='Profile',
                target_identifier=profile.pk,
                previous_value={
                    'is_active': previous_active
                },
                new_value={
                    'is_active': profile.is_active
                }
            )

        return Response(
            {
                'msg': message,
                'user': AdminProfileSerializer(
                    profile,
                    context={'request': request}
                ).data
            },
            status=status.HTTP_200_OK
        )


# ==================================================
# ADMIN AUDIT LIST
# ==================================================

class AdminAuditLogListView(ListAPIView):

    permission_classes = [IsAdmin]

    serializer_class = AdminAuditLogSerializer

    queryset = AdminAuditLog.objects.all().select_related(
        'actor'
    )

    filterset_fields = [
        'action',
        'target_type',
        'target_identifier',
        'actor'
    ]

    search_fields = [
        'action',
        'target_type',
        'target_identifier'
    ]

    ordering_fields = [
        'created_at',
        'action'
    ]

    ordering = ['-created_at']


# ==================================================
# ADMIN AUDIT DETAIL
# ==================================================

class AdminAuditLogDetailView(RetrieveAPIView):

    permission_classes = [IsAdmin]

    serializer_class = AdminAuditLogSerializer

    queryset = AdminAuditLog.objects.all()

    lookup_field = 'uuid'

    filter_backends = []