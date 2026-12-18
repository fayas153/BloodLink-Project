from django.contrib.auth import authenticate

from django.contrib.auth.password_validation import (
    validate_password
)

from django.core.exceptions import ValidationError

from rest_framework import serializers

from .models import (
    Profile,
    RoleChoices,
    AdminAuditLog
)


# ==================================================
# PROFILE SERIALIZER
# ==================================================

class ProfileSerializer(serializers.ModelSerializer):

    class Meta:

        model = Profile

        fields = [
            'id',
            'username',
            'first_name',
            'last_name',
            'email',
            'role',
            'phone',
            'address',
            'city',
            'district',
            'state',
            'pincode',
            'profile_picture',
            'is_verified',
            'created_at',
            'updated_at',
        ]

        read_only_fields = [
            'id',
            'username',
            'email',
            'role',
            'is_verified',
            'created_at',
            'updated_at',
        ]


# ==================================================
# REGISTRATION SERIALIZER
# ==================================================

class RegisterSerializer(serializers.ModelSerializer):

    email = serializers.EmailField(
        required=True
    )

    password = serializers.CharField(
        write_only=True,
        trim_whitespace=False
    )

    confirm_password = serializers.CharField(
        write_only=True,
        trim_whitespace=False
    )

    role = serializers.ChoiceField(
        choices=[
            RoleChoices.DONOR,
            RoleChoices.REQUESTER,
            RoleChoices.HOSPITAL,
            RoleChoices.BLOOD_BANK,
        ]
    )

    class Meta:

        model = Profile

        fields = [
            'id',
            'username',
            'first_name',
            'last_name',
            'email',
            'password',
            'confirm_password',
            'role',
            'phone',
            'address',
            'city',
            'district',
            'state',
            'pincode',
        ]

        read_only_fields = ['id']

    def validate_email(self, value):

        value = value.strip().lower()

        if Profile.objects.filter(
            email__iexact=value
        ).exists():

            raise serializers.ValidationError(
                'Email already registered'
            )

        return value

    def validate(self, attrs):

        if attrs['password'] != attrs['confirm_password']:

            raise serializers.ValidationError({
                'confirm_password':
                    'Passwords do not match'
            })

        user = Profile(
            username=attrs.get('username'),
            email=attrs.get('email'),
            first_name=attrs.get('first_name', ''),
            last_name=attrs.get('last_name', ''),
        )

        try:

            validate_password(
                attrs['password'],
                user=user
            )

        except ValidationError as error:

            raise serializers.ValidationError({
                'password': list(error.messages)
            })

        return attrs

    def create(self, validated_data):

        validated_data.pop(
            'confirm_password'
        )

        password = validated_data.pop(
            'password'
        )

        profile = Profile.objects.create_user(
            password=password,
            **validated_data
        )

        return profile


# ==================================================
# LOGIN SERIALIZER
# ==================================================

class LoginSerializer(serializers.Serializer):

    username = serializers.CharField()

    password = serializers.CharField(
        write_only=True,
        trim_whitespace=False
    )

    def validate(self, attrs):

        username = attrs.get('username')

        password = attrs.get('password')

        user = authenticate(
            request=self.context.get('request'),
            username=username,
            password=password
        )

        if user is None or not user.is_active:

            raise serializers.ValidationError(
                'Invalid username or password'
            )

        attrs['user'] = user

        return attrs


# ==================================================
# LOGOUT SERIALIZER
# ==================================================

class LogoutSerializer(serializers.Serializer):

    refresh_token = serializers.CharField()


# ==================================================
# ADMIN USER SERIALIZER
# ==================================================

class AdminProfileSerializer(serializers.ModelSerializer):

    class Meta:

        model = Profile

        fields = [
            'id',
            'username',
            'first_name',
            'last_name',
            'email',
            'role',
            'phone',
            'address',
            'city',
            'district',
            'state',
            'pincode',
            'profile_picture',
            'is_verified',
            'is_active',
            'is_staff',
            'is_superuser',
            'created_at',
            'updated_at',
        ]

        read_only_fields = fields


# ==================================================
# ACCOUNT VERIFICATION SERIALIZER
# ==================================================

class AccountVerificationSerializer(serializers.Serializer):

    is_verified = serializers.BooleanField(
        required=True
    )


# ==================================================
# ACCOUNT STATUS SERIALIZER
# ==================================================

class AccountStatusSerializer(serializers.Serializer):

    is_active = serializers.BooleanField(
        required=True
    )


# ==================================================
# ADMINISTRATIVE AUDIT SERIALIZER
# ==================================================

class AdminAuditLogSerializer(serializers.ModelSerializer):

    actor_id = serializers.IntegerField(
        read_only=True
    )

    class Meta:

        model = AdminAuditLog

        fields = [
            'uuid',
            'actor_id',
            'action',
            'target_type',
            'target_identifier',
            'previous_value',
            'new_value',
            'created_at'
        ]

        read_only_fields = fields