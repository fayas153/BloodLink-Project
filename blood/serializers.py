from copy import copy

from django.core.exceptions import (
    ValidationError,
    ValidationError as DjangoValidationError,
)
from django.utils import timezone
from django.db.models import Q

from rest_framework import serializers

from authentication.models import Profile, RoleChoices

from . import models





# Common Read Only Fields

BASE_READ_ONLY_FIELDS = (
    'id',
    'uuid',
    'active_status',
    'created_at',
    'updated_at',
)


# Base Model Serializer

class BaseModelSerializer(serializers.ModelSerializer):

    def validate(self, attrs):

        attrs = super().validate(attrs)

        if self.instance is not None:

            instance = copy(self.instance)

        else:

            instance = self.Meta.model()

        for field, value in attrs.items():

            setattr(instance, field, value)

        try:

            instance.clean()

        except ValidationError as error:

            if hasattr(error, 'message_dict'):

                raise serializers.ValidationError(
                    error.message_dict
                )

            raise serializers.ValidationError(
                error.messages
            )

        return attrs


# Serializer with Authenticated User Ownership

class OwnedModelSerializer(BaseModelSerializer):

    owner_field = 'user'

    allowed_roles = ()

    require_verified = False

    def validate(self, attrs):

        request = self.context.get('request')

        if (
            request is None
            or not request.user.is_authenticated
            or not request.user.is_active
        ):

            raise serializers.ValidationError(
                'Authentication is required'
            )

        user = request.user

        if user.role not in self.allowed_roles:

            raise serializers.ValidationError(
                'Invalid account role'
            )

        if self.require_verified and not user.is_verified:

            raise serializers.ValidationError(
                'Account verification is required'
            )

        if self.instance is None:

            attrs[self.owner_field] = user

        else:

            owner = getattr(
                self.instance,
                self.owner_field
            )

            if owner.pk != user.pk:

                raise serializers.ValidationError(
                    'You do not own this record'
                )

        return super().validate(attrs)


# Nested User Serializer

class UserSummarySerializer(serializers.ModelSerializer):

    class Meta:

        model = Profile

        fields = [
            'id',
            'username',
            'first_name',
            'last_name',
            'role',
            'city',
            'district',
            'is_verified',
        ]

        read_only_fields = fields


# Nested Institution User Serializer

class InstitutionUserSerializer(serializers.ModelSerializer):

    class Meta:

        model = Profile

        fields = [
            'city',
            'district',
            'state',
            'is_verified',
        ]

        read_only_fields = fields

# Donor Profile Serializer

class DonorProfileSerializer(OwnedModelSerializer):

    user = UserSummarySerializer(
        read_only=True
    )

    age = serializers.IntegerField(
        read_only=True
    )

    allowed_roles = (
        RoleChoices.DONOR,
    )

    class Meta:

        model = models.DonorProfile

        fields = [
            'id',
            'uuid',
            'user',
            'blood_group',
            'date_of_birth',
            'age',
            'weight',
            'last_donation_date',
            'is_available',
            'latitude',
            'longitude',
            'active_status',
            'created_at',
            'updated_at',
            'receive_emergency_emails',
        ]

        read_only_fields = BASE_READ_ONLY_FIELDS + (
            'last_donation_date',
        )
        
        

    def validate_date_of_birth(self, value):

        if value > timezone.localdate():

            raise serializers.ValidationError(
                'Date of birth cannot be in the future'
            )

        return value

    def validate(self, attrs):

        request = self.context.get('request')

        if (
            self.instance is None
            and request is not None
            and request.user.is_authenticated
        ):

            if models.DonorProfile.objects.filter(
                user=request.user
            ).exists():

                raise serializers.ValidationError(
                    'Donor profile already exists'
                )

        return super().validate(attrs)


# Limited Donor Search Serializer

class DonorSummarySerializer(serializers.ModelSerializer):

    city = serializers.CharField(
        source='user.city',
        read_only=True
    )

    district = serializers.CharField(
        source='user.district',
        read_only=True
    )

    is_verified = serializers.BooleanField(
        source='user.is_verified',
        read_only=True
    )

    class Meta:

        model = models.DonorProfile

        fields = [
            'uuid',
            'blood_group',
            'city',
            'district',
            'is_available',
            'is_verified',
        ]

        read_only_fields = fields


# Hospital Serializer

class HospitalSerializer(OwnedModelSerializer):

    user = InstitutionUserSerializer(
        read_only=True
    )

    allowed_roles = (
        RoleChoices.HOSPITAL,
    )

    class Meta:

        model = models.Hospital

        fields = [
            'id',
            'uuid',
            'user',
            'name',
            'registration_number',
            'contact_person',
            'emergency_contact',
            'website',
            'latitude',
            'longitude',
            'active_status',
            'created_at',
            'updated_at',
        ]

        read_only_fields = BASE_READ_ONLY_FIELDS

    def validate(self, attrs):

        request = self.context.get('request')

        if (
            self.instance is None
            and request is not None
            and request.user.is_authenticated
        ):

            if models.Hospital.objects.filter(
                user=request.user
            ).exists():

                raise serializers.ValidationError(
                    'Hospital profile already exists'
                )

        if self.instance is not None:

            protected_fields = [
                'name',
                'registration_number',
            ]

            for field in protected_fields:

                if (
                    field in attrs
                    and attrs[field] != getattr(
                        self.instance,
                        field
                    )
                ):

                    raise serializers.ValidationError({
                        field: (
                            'Contact the administrator '
                            'to change this field'
                        )
                    })

        return super().validate(attrs)


# Hospital Summary Serializer

class HospitalSummarySerializer(serializers.ModelSerializer):

    user = InstitutionUserSerializer(
        read_only=True
    )

    class Meta:

        model = models.Hospital

        fields = [
            'uuid',
            'name',
            'user',
            'emergency_contact',
        ]

        read_only_fields = fields


# Blood Bank Serializer

class BloodBankSerializer(OwnedModelSerializer):

    user = InstitutionUserSerializer(
        read_only=True
    )

    allowed_roles = (
        RoleChoices.BLOOD_BANK,
    )

    class Meta:

        model = models.BloodBank

        fields = [
            'id',
            'uuid',
            'user',
            'name',
            'license_number',
            'contact_person',
            'emergency_contact',
            'website',
            'latitude',
            'longitude',
            'active_status',
            'created_at',
            'updated_at',
        ]

        read_only_fields = BASE_READ_ONLY_FIELDS

    def validate(self, attrs):

        request = self.context.get('request')

        if (
            self.instance is None
            and request is not None
            and request.user.is_authenticated
        ):

            if models.BloodBank.objects.filter(
                user=request.user
            ).exists():

                raise serializers.ValidationError(
                    'Blood bank profile already exists'
                )

        if self.instance is not None:

            protected_fields = [
                'name',
                'license_number',
            ]

            for field in protected_fields:

                if (
                    field in attrs
                    and attrs[field] != getattr(
                        self.instance,
                        field
                    )
                ):

                    raise serializers.ValidationError({
                        field: (
                            'Contact the administrator '
                            'to change this field'
                        )
                    })

        return super().validate(attrs)


# Blood Bank Summary Serializer

class BloodBankSummarySerializer(serializers.ModelSerializer):

    user = InstitutionUserSerializer(
        read_only=True
    )

    class Meta:

        model = models.BloodBank

        fields = [
            'uuid',
            'name',
            'user',
            'emergency_contact',
        ]

        read_only_fields = fields


# Blood Request Serializer

class BloodRequestSerializer(OwnedModelSerializer):

    requested_by = UserSummarySerializer(
        read_only=True
    )

    hospital = HospitalSummarySerializer(
        read_only=True
    )

    hospital_uuid = serializers.SlugRelatedField(
        source='hospital',
        slug_field='uuid',
        queryset=models.Hospital.objects.filter(
            active_status=True,
            user__is_active=True,
            user__is_verified=True
        ),
        write_only=True
    )

    owner_field = 'requested_by'

    allowed_roles = (
        RoleChoices.REQUESTER,
        RoleChoices.HOSPITAL,
        RoleChoices.BLOOD_BANK,
    )

    class Meta:

        model = models.BloodRequest

        fields = [
            'id',
            'uuid',
            'requested_by',
            'hospital',
            'hospital_uuid',
            'patient_name',
            'blood_group',
            'blood_component',
            'units_required',
            'urgency',
            'required_date',
            'contact_number',
            'description',
            'status',
            'active_status',
            'created_at',
            'updated_at',
        ]

        read_only_fields = BASE_READ_ONLY_FIELDS + (
            'status',
        )

    def validate_units_required(self, value):

        if value <= 0:

            raise serializers.ValidationError(
                'Required units must be greater than zero'
            )

        return value

    def validate_required_date(self, value):

        if value <= timezone.now():

            raise serializers.ValidationError(
                'Required date must be in the future'
            )

        return value

    def validate(self, attrs):

        request = self.context.get('request')

        if (
            request is not None
            and request.user.is_authenticated
        ):

            user = request.user

            if user.role in [
                RoleChoices.HOSPITAL,
                RoleChoices.BLOOD_BANK,
            ]:

                if not user.is_verified:

                    raise serializers.ValidationError(
                        'Institution verification is required'
                    )

        if self.instance is not None:

            if self.instance.status != (
                models.RequestStatusChoices.PENDING
            ):

                raise serializers.ValidationError(
                    'Only pending requests can be edited'
                )

            if (
                'hospital' in attrs
                and attrs['hospital'].pk
                != self.instance.hospital_id
            ):

                raise serializers.ValidationError(
                    'Request hospital cannot be changed'
                )

        return super().validate(attrs)


# Limited Blood Request Serializer

class BloodRequestSummarySerializer(
    serializers.ModelSerializer
):

    hospital = HospitalSummarySerializer(
        read_only=True
    )

    class Meta:

        model = models.BloodRequest

        fields = [
            'uuid',
            'hospital',
            'blood_group',
            'blood_component',
            'units_required',
            'urgency',
            'required_date',
            'status',
        ]

        read_only_fields = fields


# Donor Response Serializer

class DonorResponseSerializer(BaseModelSerializer):

    donor = DonorSummarySerializer(
        read_only=True
    )

    blood_request = BloodRequestSummarySerializer(
        read_only=True
    )

    blood_request_uuid = serializers.SlugRelatedField(
        source='blood_request',
        slug_field='uuid',
        queryset=models.BloodRequest.objects.filter(
            active_status=True
        ),
        write_only=True
    )

    class Meta:

        model = models.DonorResponse

        fields = [
            'id',
            'uuid',
            'donor',
            'blood_request',
            'blood_request_uuid',
            'status',
            'message',
            'responded_at',
            'active_status',
            'created_at',
            'updated_at',
        ]

        read_only_fields = BASE_READ_ONLY_FIELDS + (
            'responded_at',
        )

    def validate_status(self, value):

        allowed_statuses = [
            models.ResponseStatusChoices.ACCEPTED,
            models.ResponseStatusChoices.REJECTED,
        ]

        if value not in allowed_statuses:

            raise serializers.ValidationError(
                'Select Accepted or Rejected'
            )

        return value

    def validate(self, attrs):

        request = self.context.get('request')

        if (
            request is None
            or not request.user.is_authenticated
            or not request.user.is_active
            or request.user.role != RoleChoices.DONOR
        ):

            raise serializers.ValidationError(
                'Donor access is required'
            )

        donor = models.DonorProfile.objects.filter(
            user=request.user,
            active_status=True
        ).first()

        if donor is None:

            raise serializers.ValidationError(
                'Create your donor profile first'
            )

        if self.instance is None:

            attrs['donor'] = donor

            blood_request = attrs.get(
                'blood_request'
            )

        else:

            if self.instance.donor_id != donor.pk:

                raise serializers.ValidationError(
                    'You do not own this response'
                )

            blood_request = self.instance.blood_request

            if (
                'blood_request' in attrs
                and attrs['blood_request'].pk
                != blood_request.pk
            ):

                raise serializers.ValidationError(
                    'Blood request cannot be changed'
                )

        if (
            not blood_request.active_status
            or blood_request.required_date <= timezone.now()
            or blood_request.status not in [
                models.RequestStatusChoices.PENDING,
                models.RequestStatusChoices.ACCEPTED,
                models.RequestStatusChoices.IN_PROGRESS,
            ]
        ):

            raise serializers.ValidationError(
                'This blood request is no longer open'
            )

        if self.instance is None:

            if models.DonorResponse.objects.filter(
                donor=donor,
                blood_request=blood_request
            ).exists():

                raise serializers.ValidationError(
                    'You have already responded to this request'
                )

            if 'status' not in attrs:

                raise serializers.ValidationError({
                    'status': 'This field is required'
                })

        if 'status' in attrs:

            attrs['responded_at'] = timezone.now()

        return super().validate(attrs)


# Donation Serializer

class DonationSerializer(BaseModelSerializer):

    donor = DonorSummarySerializer(
        read_only=True
    )

    blood_request = BloodRequestSummarySerializer(
        read_only=True
    )

    hospital = HospitalSummarySerializer(
        read_only=True
    )

    blood_bank = BloodBankSummarySerializer(
        read_only=True
    )

    verified_by = UserSummarySerializer(
        read_only=True
    )

    class Meta:

        model = models.Donation

        fields = [
            'id',
            'uuid',
            'donor',
            'blood_request',
            'hospital',
            'blood_bank',
            'blood_group',
            'blood_component',
            'units_donated',
            'donation_date',
            'status',
            'verified_by',
            'verified_at',
            'remarks',
            'active_status',
            'created_at',
            'updated_at',
        ]

        read_only_fields = fields


# Donation Scheduling Serializer

class DonationCreateSerializer(BaseModelSerializer):

    donor_uuid = serializers.SlugRelatedField(
        source='donor',
        slug_field='uuid',
        queryset=models.DonorProfile.objects.filter(
            active_status=True,
            user__is_active=True
        )
    )

    blood_request_uuid = serializers.SlugRelatedField(
        source='blood_request',
        slug_field='uuid',
        queryset=models.BloodRequest.objects.filter(
            active_status=True
        ),
        required=False,
        allow_null=True
    )

    class Meta:

        model = models.Donation

        fields = [
            'uuid',
            'donor_uuid',
            'blood_request_uuid',
            'blood_component',
            'units_donated',
            'donation_date',
            'remarks',
            'status',
        ]

        read_only_fields = (
            'uuid',
            'status',
        )

    def validate_donation_date(self, value):

        if value < timezone.localdate():

            raise serializers.ValidationError(
                'Scheduled date cannot be in the past'
            )

        return value

    def validate(self, attrs):

        if self.instance is not None:

            raise serializers.ValidationError(
                'Use the donation management operation'
            )

        request = self.context.get('request')

        if (
            request is None
            or not request.user.is_authenticated
            or not request.user.is_active
            or not request.user.is_verified
        ):

            raise serializers.ValidationError(
                'Verified institution access is required'
            )

        user = request.user

        if user.role == RoleChoices.HOSPITAL:

            hospital = models.Hospital.objects.filter(
                user=user,
                active_status=True
            ).first()

            if hospital is None:

                raise serializers.ValidationError(
                    'Hospital profile is required'
                )

            attrs['hospital'] = hospital

        elif user.role == RoleChoices.BLOOD_BANK:

            blood_bank = models.BloodBank.objects.filter(
                user=user,
                active_status=True
            ).first()

            if blood_bank is None:

                raise serializers.ValidationError(
                    'Blood bank profile is required'
                )

            attrs['blood_bank'] = blood_bank

        else:

            raise serializers.ValidationError(
                'Invalid institution role'
            )

        donor = attrs['donor']

        blood_request = attrs.get('blood_request')

        if blood_request is not None:

            if (
                blood_request.required_date <= timezone.now()
                or blood_request.status in [
                    models.RequestStatusChoices.COMPLETED,
                    models.RequestStatusChoices.CANCELLED,
                    models.RequestStatusChoices.EXPIRED,
                ]
            ):

                raise serializers.ValidationError(
                    'Blood request is no longer open'
                )

            if (
                user.role == RoleChoices.HOSPITAL
                and blood_request.hospital_id
                != attrs['hospital'].pk
            ):

                raise serializers.ValidationError(
                    'Request belongs to another hospital'
                )

            if not models.DonorResponse.objects.filter(
                blood_request=blood_request,
                donor=donor,
                status=models.ResponseStatusChoices.ACCEPTED,
                active_status=True
            ).exists():

                raise serializers.ValidationError(
                    'An accepted donor response is required'
                )

        attrs['blood_group'] = donor.blood_group

        attrs['status'] = (
            models.DonationStatusChoices.SCHEDULED
        )

        return super().validate(attrs)


# Blood Inventory Serializer

class BloodInventorySerializer(BaseModelSerializer):

    hospital = HospitalSummarySerializer(
        read_only=True
    )

    blood_bank = BloodBankSummarySerializer(
        read_only=True
    )

    is_expired = serializers.BooleanField(
        read_only=True
    )

    class Meta:

        model = models.BloodInventory

        fields = [
            'id',
            'uuid',
            'hospital',
            'blood_bank',
            'blood_group',
            'blood_component',
            'units_available',
            'expiry_date',
            'batch_number',
            'is_expired',
            'active_status',
            'created_at',
            'updated_at',
        ]

        read_only_fields = BASE_READ_ONLY_FIELDS

    def validate_units_available(self, value):

        if value < 0:

            raise serializers.ValidationError(
                'Available units cannot be negative'
            )

        return value

    def validate(self, attrs):

        request = self.context.get('request')

        if (
            request is None
            or not request.user.is_authenticated
            or not request.user.is_active
            or not request.user.is_verified
        ):

            raise serializers.ValidationError(
                'Verified institution access is required'
            )

        user = request.user

        if user.role == RoleChoices.HOSPITAL:

            institution = models.Hospital.objects.filter(
                user=user,
                active_status=True
            ).first()

            field = 'hospital'

        elif user.role == RoleChoices.BLOOD_BANK:

            institution = models.BloodBank.objects.filter(
                user=user,
                active_status=True
            ).first()

            field = 'blood_bank'

        else:

            raise serializers.ValidationError(
                'Invalid institution role'
            )

        if institution is None:

            raise serializers.ValidationError(
                'Institution profile is required'
            )

        if self.instance is None:

            attrs[field] = institution

        else:

            owner_id = getattr(
                self.instance,
                f'{field}_id'
            )

            if owner_id != institution.pk:

                raise serializers.ValidationError(
                    'You do not own this inventory'
                )

            for name in [
                'batch_number',
                'blood_group',
                'blood_component',
            ]:

                if (
                    name in attrs
                    and attrs[name] != getattr(
                        self.instance,
                        name
                    )
                ):

                    raise serializers.ValidationError({
                        name: 'This field cannot be changed'
                    })

        batch_number = attrs.get(
            'batch_number',
            getattr(
                self.instance,
                'batch_number',
                None
            )
        )

        queryset = models.BloodInventory.objects.filter(
            **{
                field: institution,
                'batch_number': batch_number
            }
        )

        if self.instance is not None:

            queryset = queryset.exclude(
                pk=self.instance.pk
            )

        if queryset.exists():

            raise serializers.ValidationError({
                'batch_number': 'Batch already exists'
            })

        return super().validate(attrs)


# Notification Serializer

class NotificationSerializer(serializers.ModelSerializer):

    blood_request = BloodRequestSummarySerializer(
        read_only=True
    )

    class Meta:

        model = models.Notification

        fields = [
            'id',
            'uuid',
            'blood_request',
            'title',
            'message',
            'notification_type',
            'is_read',
            'email_sent',
            'read_at',
            'active_status',
            'created_at',
            'updated_at',
        ]

        read_only_fields = fields


# Notification Read Status Serializer

class NotificationReadSerializer(
    serializers.ModelSerializer
):

    class Meta:

        model = models.Notification

        fields = [
            'uuid',
            'is_read',
            'read_at',
        ]

        read_only_fields = (
            'uuid',
            'read_at',
        )

    def validate(self, attrs):

        request = self.context.get('request')

        if (
            request is None
            or not request.user.is_authenticated
            or not request.user.is_active
            or self.instance is None
            or self.instance.user_id != request.user.pk
        ):

            raise serializers.ValidationError(
                'You do not own this notification'
            )

        return attrs

    def update(self, instance, validated_data):

        is_read = validated_data.get(
            'is_read',
            instance.is_read
        )

        if is_read and not instance.is_read:

            instance.read_at = timezone.now()

        elif not is_read:

            instance.read_at = None

        instance.is_read = is_read

        instance.save(
            update_fields=[
                'is_read',
                'read_at',
                'updated_at',
            ]
        )

        return instance


# Request Tracking Serializer

class RequestTrackingSerializer(
    serializers.ModelSerializer
):

    updated_by = UserSummarySerializer(
        read_only=True
    )

    blood_request_uuid = serializers.UUIDField(
        source='blood_request.uuid',
        read_only=True
    )

    class Meta:

        model = models.RequestTracking

        fields = [
            'id',
            'uuid',
            'blood_request_uuid',
            'updated_by',
            'previous_status',
            'new_status',
            'remarks',
            'created_at',
        ]

        read_only_fields = fields


# Report Serializer

class ReportSerializer(OwnedModelSerializer):

    reported_by = UserSummarySerializer(
        read_only=True
    )

    reported_user = UserSummarySerializer(
        read_only=True
    )

    reported_user_id = serializers.PrimaryKeyRelatedField(
        source='reported_user',
        queryset=Profile.objects.filter(
            is_active=True,
            is_staff=False
        ).exclude(
            role=RoleChoices.ADMIN
        ),
        write_only=True,
        required=False,
        allow_null=True
    )

    blood_request = BloodRequestSummarySerializer(
        read_only=True
    )

    blood_request_uuid = serializers.SlugRelatedField(
        source='blood_request',
        slug_field='uuid',
        queryset=models.BloodRequest.objects.filter(
            active_status=True
        ),
        write_only=True,
        required=False,
        allow_null=True
    )

    reviewed_by = UserSummarySerializer(
        read_only=True
    )

    owner_field = 'reported_by'

    allowed_roles = (
        RoleChoices.DONOR,
        RoleChoices.REQUESTER,
        RoleChoices.HOSPITAL,
        RoleChoices.BLOOD_BANK,
    )

    class Meta:

        model = models.Report

        fields = [
            'id',
            'uuid',
            'reported_by',
            'reported_user',
            'reported_user_id',
            'blood_request',
            'blood_request_uuid',
            'title',
            'description',
            'status',
            'reviewed_by',
            'reviewed_at',
            'active_status',
            'created_at',
            'updated_at',
        ]

        read_only_fields = BASE_READ_ONLY_FIELDS + (
            'status',
            'reviewed_at',
        )

    def validate(self, attrs):

        if self.instance is not None:

            raise serializers.ValidationError(
                'Submitted reports cannot be edited'
            )

        request = self.context.get('request')

        reported_user = attrs.get('reported_user')

        if (
            request is not None
            and request.user.is_authenticated
            and reported_user is not None
            and reported_user.pk == request.user.pk
        ):

            raise serializers.ValidationError(
                'You cannot report your own account'
            )

        return super().validate(attrs)


# Administrator Report Serializer

class AdminReportSerializer(
    serializers.ModelSerializer
):

    reported_by = UserSummarySerializer(
        read_only=True
    )

    reported_user = UserSummarySerializer(
        read_only=True
    )

    reviewed_by = UserSummarySerializer(
        read_only=True
    )

    blood_request = BloodRequestSummarySerializer(
        read_only=True
    )

    class Meta:

        model = models.Report

        fields = [
            'id',
            'uuid',
            'reported_by',
            'reported_user',
            'blood_request',
            'title',
            'description',
            'status',
            'reviewed_by',
            'reviewed_at',
            'admin_remarks',
            'active_status',
            'created_at',
            'updated_at',
        ]

        read_only_fields = fields


# Donor Availability Serializer

class DonorAvailabilitySerializer(
    DonorProfileSerializer
):

    is_available = serializers.BooleanField(
        required=True
    )

    class Meta:

        model = models.DonorProfile

        fields = [
            'uuid',
            'is_available',
            'updated_at',
        ]

        read_only_fields = (
            'uuid',
            'updated_at',
        )

    def validate(self, attrs):

        if self.instance is None:

            raise serializers.ValidationError(
                'Donor profile is required'
            )

        if 'is_available' not in attrs:

            raise serializers.ValidationError({
                'is_available': 'This field is required'
            })

        if not self.instance.active_status:

            raise serializers.ValidationError(
                'Donor profile is inactive'
            )

        return super().validate(attrs)


# Blood Request Management Serializer

class BloodRequestManagementSerializer(
    serializers.ModelSerializer
):

    hospital = serializers.SlugRelatedField(
        slug_field='uuid',
        queryset=models.Hospital.objects.filter(
            active_status=True,
            user__is_verified=True,
            user__is_active=True
        )
    )

    hospital_name = serializers.CharField(
        source='hospital.name',
        read_only=True
    )

    requested_by = serializers.CharField(
        source='requested_by.username',
        read_only=True
    )

    class Meta:

        model = models.BloodRequest

        fields = [
            'uuid',
            'requested_by',
            'hospital',
            'hospital_name',
            'patient_name',
            'blood_group',
            'blood_component',
            'units_required',
            'urgency',
            'required_date',
            'contact_number',
            'description',
            'status',
            'active_status',
            'created_at',
            'updated_at',
        ]

        read_only_fields = [
            'uuid',
            'requested_by',
            'status',
            'active_status',
            'created_at',
            'updated_at',
        ]
   
    def validate(self, attrs):

        request = self.context.get('request')

        if request is None:

            raise serializers.ValidationError(
                'Request context is required'
            )

        if self.instance:

            if (
                self.instance.status
                != models.RequestStatusChoices.PENDING
            ):

                raise serializers.ValidationError(
                    'Only pending requests can be edited'
                )

        hospital = attrs.get(
            'hospital',
            getattr(self.instance, 'hospital', None)
        )

        required_date = attrs.get(
            'required_date',
            getattr(
                self.instance,
                'required_date',
                None
            )
        )

        if required_date and required_date <= timezone.now():

            raise serializers.ValidationError({
                'required_date': (
                    'Required date must be in the future'
                )
            })

        if hospital:

            if not (
                hospital.active_status
                and hospital.user.is_verified
                and hospital.user.is_active
            ):

                raise serializers.ValidationError({
                    'hospital': (
                        'An active verified hospital is required'
                    )
                })

            if (
                request.user.role == 'Hospital'
                and hospital.user_id != request.user.pk
            ):

                raise serializers.ValidationError({
                    'hospital': (
                        'Hospitals can create requests '
                        'only for their own institution'
                    )
                })

        # Additional request update protection

        if self.instance is not None:

            has_donations = models.Donation.objects.filter(
                blood_request=self.instance,
                active_status=True
            ).exists()

            if has_donations:

                protected_fields = [
                    'hospital',
                    'blood_group',
                    'blood_component',
                    'units_required'
                ]

                for field in protected_fields:

                    if (
                        field in attrs
                        and attrs[field] != getattr(
                            self.instance,
                            field
                        )
                    ):

                        raise serializers.ValidationError({
                            field: (
                                'Cannot change this field after '
                                'donation records exist.'
                            )
                        })

        return attrs


    def create(self, validated_data):

        instance = models.BloodRequest(
            **validated_data
        )

        try:

            instance.full_clean()

        except DjangoValidationError as error:

            raise serializers.ValidationError(
                error.message_dict
            )

        instance.save()

        return instance

    def update(self, instance, validated_data):

        for field, value in validated_data.items():

            setattr(instance, field, value)

        try:

            instance.full_clean()

        except DjangoValidationError as error:

            raise serializers.ValidationError(
                error.message_dict
            )

        instance.save()

        return instance


# Restricted Blood Request Serializer

class BloodRequestPublicSerializer(
    serializers.ModelSerializer
):

    hospital_name = serializers.CharField(
        source='hospital.name',
        read_only=True
    )

    city = serializers.CharField(
        source='hospital.user.city',
        read_only=True
    )

    district = serializers.CharField(
        source='hospital.user.district',
        read_only=True
    )

    class Meta:

        model = models.BloodRequest

        fields = [
            'uuid',
            'hospital_name',
            'city',
            'district',
            'blood_group',
            'blood_component',
            'units_required',
            'urgency',
            'required_date',
            'status',
            'created_at',
        ]

        read_only_fields = fields


# Blood Request Status Serializer

class BloodRequestStatusSerializer(
    serializers.Serializer
):

    status = serializers.ChoiceField(
        choices=models.RequestStatusChoices.choices
    )

    remarks = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=500
    )


# Donor Response Input Serializer

class DonorResponseInputSerializer(
    serializers.Serializer
):

    status = serializers.ChoiceField(
        choices=[
            models.ResponseStatusChoices.ACCEPTED,
            models.ResponseStatusChoices.REJECTED,
        ]
    )

    message = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=500
    )


# Donor Response Output Serializer

class DonorResponseOutputSerializer(
    serializers.ModelSerializer
):

    donor_uuid = serializers.UUIDField(
        source='donor.uuid',
        read_only=True
    )

    blood_group = serializers.CharField(
        source='donor.blood_group',
        read_only=True
    )

    city = serializers.CharField(
        source='donor.user.city',
        read_only=True
    )

    request_uuid = serializers.UUIDField(
        source='blood_request.uuid',
        read_only=True
    )

    class Meta:

        model = models.DonorResponse

        fields = [
            'uuid',
            'request_uuid',
            'donor_uuid',
            'blood_group',
            'city',
            'status',
            'message',
            'responded_at',
            'created_at',
        ]

        read_only_fields = fields


# Request Tracking Output Serializer

class RequestTrackingOutputSerializer(
    serializers.ModelSerializer
):

    updated_by_role = serializers.CharField(
        source='updated_by.role',
        read_only=True
    )

    request_uuid = serializers.UUIDField(
        source='blood_request.uuid',
        read_only=True
    )

    class Meta:

        model = models.RequestTracking

        fields = [
            'uuid',
            'request_uuid',
            'updated_by_role',
            'previous_status',
            'new_status',
            'remarks',
            'created_at',
        ]

        read_only_fields = fields


# General Smart Donor Search Input

class SmartDonorSearchSerializer(
    serializers.Serializer
):

    blood_group = serializers.ChoiceField(
        choices=models.BloodGroupChoices.choices
    )

    hospital_uuid = serializers.UUIDField(
        required=False
    )

    radius = serializers.IntegerField(
        min_value=1,
        max_value=50,
        default=10
    )

    city = serializers.CharField(
        required=False,
        max_length=100
    )

    district = serializers.CharField(
        required=False,
        max_length=100
    )

    limit = serializers.IntegerField(
        min_value=1,
        max_value=50,
        default=20
    )


# Request-specific Search Input

class BloodRequestDonorMatchSerializer(
    serializers.Serializer
):

    radius = serializers.IntegerField(
        min_value=1,
        max_value=50,
        default=10
    )

    limit = serializers.IntegerField(
        min_value=1,
        max_value=50,
        default=20
    )

# Smart Donor Search Result

class SmartDonorResultSerializer(
    serializers.Serializer
):

    rank = serializers.IntegerField()

    uuid = serializers.UUIDField()

    blood_group = serializers.CharField()

    city = serializers.CharField(
        allow_null=True,
        allow_blank=True
    )

    district = serializers.CharField(
        allow_null=True,
        allow_blank=True
    )

    distance_band_km = serializers.CharField()

    is_available = serializers.BooleanField()

    is_verified = serializers.BooleanField()


# AI Donor Priority Input

class AIDonorPriorityInputSerializer(
    serializers.Serializer
):

    radius = serializers.IntegerField(

        min_value=1,

        max_value=50,

        default=10

    )

    limit = serializers.IntegerField(

        min_value=1,

        max_value=20,

        default=10

    )

    use_ai = serializers.BooleanField(

        default=True

    )


# AI Donor Priority Result

class AIPrioritizedDonorSerializer(
    SmartDonorResultSerializer
):

    priority_rank = serializers.IntegerField()

    priority_reason = serializers.CharField()


# AI Coordination Plan Output

class AIDonorPriorityPlanSerializer(
    serializers.Serializer
):

    source = serializers.ChoiceField(

        choices=[
            'gemini',
            'fallback',
            'no_candidates'
        ]

    )

    ai_used = serializers.BooleanField()

    prioritized_donors = (
        AIPrioritizedDonorSerializer(
            many=True
        )
    )

    coordination_steps = serializers.ListField(

        child=serializers.CharField()

    )

# ==================================================
# NOTIFICATION API SERIALIZERS
# ==================================================

class NotificationAPISerializer(
    serializers.ModelSerializer
):

    request_uuid = serializers.UUIDField(

        source='blood_request.uuid',

        read_only=True,

        allow_null=True

    )

    class Meta:

        model = models.Notification

        fields = [

            'uuid',

            'request_uuid',

            'title',

            'message',

            'notification_type',

            'is_read',

            'read_at',

            'created_at'

        ]

        read_only_fields = fields


class NotificationReadStatusSerializer(
    serializers.Serializer
):

    is_read = serializers.BooleanField(
        required=True
    )
    
# ==================================================
# PUBLIC HOSPITAL SERIALIZER
# ==================================================

class HospitalDirectorySerializer(
    serializers.ModelSerializer
):

    city = serializers.CharField(
        source='user.city',
        read_only=True
    )

    district = serializers.CharField(
        source='user.district',
        read_only=True
    )

    state = serializers.CharField(
        source='user.state',
        read_only=True
    )

    is_verified = serializers.BooleanField(
        source='user.is_verified',
        read_only=True
    )

    class Meta:

        model = models.Hospital

        fields = [

            'uuid',
            'name',
            'city',
            'district',
            'state',
            'emergency_contact',
            'website',
            'is_verified'

        ]

        read_only_fields = fields
        
# ==================================================
# PUBLIC BLOOD BANK SERIALIZER
# ==================================================

class BloodBankDirectorySerializer(
    serializers.ModelSerializer
):

    city = serializers.CharField(
        source='user.city',
        read_only=True
    )

    district = serializers.CharField(
        source='user.district',
        read_only=True
    )

    state = serializers.CharField(
        source='user.state',
        read_only=True
    )

    is_verified = serializers.BooleanField(
        source='user.is_verified',
        read_only=True
    )

    class Meta:

        model = models.BloodBank

        fields = [
            'uuid',
            'name',
            'city',
            'district',
            'state',
            'emergency_contact',
            'website',
            'is_verified',
        ]

        read_only_fields = fields
        
# ==================================================
# BLOOD INVENTORY MANAGEMENT SERIALIZER
# ==================================================

class BloodInventoryManagementSerializer(
    serializers.ModelSerializer
):

    institution_name = serializers.SerializerMethodField()

    institution_type = serializers.SerializerMethodField()

    institution_uuid = serializers.SerializerMethodField()

    is_expired = serializers.SerializerMethodField()

    days_until_expiry = serializers.SerializerMethodField()

    units_available = serializers.IntegerField(
        min_value=0
    )

    batch_number = serializers.CharField(
        max_length=100,
        trim_whitespace=True
    )

    class Meta:

        model = models.BloodInventory

        fields = [

            'uuid',
            'institution_uuid',
            'institution_name',
            'institution_type',
            'blood_group',
            'blood_component',
            'units_available',
            'expiry_date',
            'batch_number',
            'is_expired',
            'days_until_expiry',
            'active_status',
            'created_at',
            'updated_at'

        ]

        read_only_fields = [

            'uuid',
            'institution_uuid',
            'institution_name',
            'institution_type',
            'is_expired',
            'days_until_expiry',
            'active_status',
            'created_at',
            'updated_at'

        ]

    def get_institution_name(self, obj):

        institution = obj.hospital or obj.blood_bank

        return institution.name if institution else None

    def get_institution_type(self, obj):

        if obj.hospital_id:
            return 'Hospital'

        return 'Blood Bank'

    def get_institution_uuid(self, obj):

        institution = obj.hospital or obj.blood_bank

        return str(institution.uuid) if institution else None

    def get_is_expired(self, obj):

        return obj.expiry_date < timezone.localdate()

    def get_days_until_expiry(self, obj):

        return (

            obj.expiry_date - timezone.localdate()

        ).days

    def validate_batch_number(self, value):

        return value.strip().upper()

    def validate(self, attrs):

        request = self.context.get('request')

        if request is None:

            raise serializers.ValidationError(
                'Request context is required.'
            )

        user = request.user

        if not (

            user.is_authenticated

            and user.is_active

            and user.is_verified

        ):

            raise serializers.ValidationError(
                'A verified institution is required.'
            )

        hospital = None

        blood_bank = None

        if user.role == RoleChoices.HOSPITAL:

            hospital = models.Hospital.objects.filter(

                user=user,

                active_status=True

            ).first()

            if hospital is None:

                raise serializers.ValidationError(
                    'An active hospital profile is required.'
                )

        elif user.role == RoleChoices.BLOOD_BANK:

            blood_bank = models.BloodBank.objects.filter(

                user=user,

                active_status=True

            ).first()

            if blood_bank is None:

                raise serializers.ValidationError(
                    'An active blood bank profile is required.'
                )

        else:

            raise serializers.ValidationError(
                'Only hospitals and blood banks can manage inventory.'
            )

        today = timezone.localdate()

        if self.instance is None:

            if attrs['expiry_date'] < today:

                raise serializers.ValidationError({

                    'expiry_date':
                        'Cannot register an expired blood batch.'

                })

            duplicate = models.BloodInventory.objects.filter(

                hospital=hospital,

                blood_bank=blood_bank,

                batch_number__iexact=attrs['batch_number']

            ).exists()

            if duplicate:

                raise serializers.ValidationError({

                    'batch_number':
                        'This batch number already exists.'

                })

            attrs['hospital'] = hospital

            attrs['blood_bank'] = blood_bank

        else:

            if (

                self.instance.hospital_id

                != (hospital.pk if hospital else None)

                or self.instance.blood_bank_id

                != (blood_bank.pk if blood_bank else None)

            ):

                raise serializers.ValidationError(
                    'You do not own this inventory record.'
                )

            immutable_fields = [

                'batch_number',

                'blood_group',

                'blood_component',

                'expiry_date'

            ]

            for field in immutable_fields:

                if (

                    field in attrs

                    and attrs[field] != getattr(
                        self.instance,
                        field
                    )

                ):

                    raise serializers.ValidationError({

                        field:
                            'This field cannot be changed.'

                    })

            if (

                self.instance.expiry_date < today

                and attrs.get(

                    'units_available',

                    self.instance.units_available

                ) > self.instance.units_available

            ):

                raise serializers.ValidationError({

                    'units_available':
                        'Expired stock cannot be increased.'

                })

        return attrs
    
# ==================================================
# BLOOD STOCK SEARCH INPUT
# ==================================================

class BloodStockSearchInputSerializer(
    serializers.Serializer
):

    blood_group = serializers.ChoiceField(

        choices=models.BloodGroupChoices.choices

    )

    blood_component = serializers.ChoiceField(

        choices=models.BloodComponentChoices.choices,

        required=False

    )

    institution_type = serializers.ChoiceField(

        choices=['Hospital', 'Blood Bank'],

        required=False

    )

    city = serializers.CharField(

        max_length=100,

        required=False

    )

    district = serializers.CharField(

        max_length=100,

        required=False

    )

    min_units = serializers.IntegerField(

        min_value=1,

        default=1

    )
    
    # ==================================================
# PUBLIC BLOOD STOCK RESULT
# ==================================================

class BloodStockResultSerializer(
    serializers.Serializer
):

    institution_uuid = serializers.UUIDField()

    institution_name = serializers.CharField()

    institution_type = serializers.CharField()

    city = serializers.CharField(
        allow_null=True,
        allow_blank=True
    )

    district = serializers.CharField(
        allow_null=True,
        allow_blank=True
    )

    emergency_contact = serializers.CharField()

    blood_group = serializers.CharField()

    blood_component = serializers.CharField()

    units_available = serializers.IntegerField()

    medical_verification_required = serializers.BooleanField()
    
    # ==================================================
# DONATION SCHEDULING INPUT
# ==================================================

class DonationScheduleSerializer(serializers.Serializer):

    donor_uuid = serializers.UUIDField()

    blood_request_uuid = serializers.UUIDField(
        required=False,
        allow_null=True
    )

    blood_component = serializers.ChoiceField(
        choices=models.BloodComponentChoices.choices
    )

    units_donated = serializers.IntegerField(
        min_value=1,
        default=1
    )

    donation_date = serializers.DateField()

    remarks = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=500
    )

    def validate_donation_date(self, value):

        if value < timezone.localdate():

            raise serializers.ValidationError(
                'Donation date cannot be in the past.'
            )

        return value
    
    # ==================================================
# DONATION COMPLETION INPUT
# ==================================================

class DonationCompleteSerializer(serializers.Serializer):

    donation_date = serializers.DateField()

    units_donated = serializers.IntegerField(
        min_value=1
    )

    medical_screening_confirmed = serializers.BooleanField()

    remarks = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=500
    )

    def validate_donation_date(self, value):

        if value > timezone.localdate():

            raise serializers.ValidationError(
                'Completed donation date cannot be in the future.'
            )

        return value

    def validate_medical_screening_confirmed(self, value):

        if not value:

            raise serializers.ValidationError(
                'Professional medical screening must be confirmed.'
            )

        return value
    
    # ==================================================
# DONATION CANCELLATION INPUT
# ==================================================

class DonationCancelSerializer(serializers.Serializer):

    remarks = serializers.CharField(
        max_length=500,
        allow_blank=False,
        trim_whitespace=True
    )
    
    # ==================================================
# DONATION API OUTPUT
# ==================================================

class DonationAPISerializer(serializers.ModelSerializer):

    donor_uuid = serializers.UUIDField(
        source='donor.uuid',
        read_only=True
    )

    request_uuid = serializers.UUIDField(
        source='blood_request.uuid',
        read_only=True,
        allow_null=True
    )

    institution_name = serializers.SerializerMethodField()

    institution_type = serializers.SerializerMethodField()

    is_verified = serializers.SerializerMethodField()

    class Meta:

        model = models.Donation

        fields = [

            'uuid',
            'donor_uuid',
            'request_uuid',
            'institution_name',
            'institution_type',
            'blood_group',
            'blood_component',
            'units_donated',
            'donation_date',
            'status',
            'is_verified',
            'verified_at',
            'created_at',
            'updated_at'

        ]

        read_only_fields = fields

    def get_institution_name(self, obj):

        institution = obj.hospital or obj.blood_bank

        return institution.name if institution else None

    def get_institution_type(self, obj):

        return (
            'Hospital'
            if obj.hospital_id
            else 'Blood Bank'
        )

    def get_is_verified(self, obj):

        return bool(

            obj.status == models.DonationStatusChoices.COMPLETED

            and obj.verified_by_id

            and obj.verified_at

        )
        
        # ==================================================
# FULFILLMENT INPUT
# ==================================================

class FulfillmentCreateSerializer(serializers.Serializer):

    donation_uuid = serializers.UUIDField()

    units_fulfilled = serializers.IntegerField(
        min_value=1
    )

    blood_release_confirmed = serializers.BooleanField()

    remarks = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=500
    )

    def validate_blood_release_confirmed(self, value):

        if not value:

            raise serializers.ValidationError(
                'Hospital confirmation of blood release is required.'
            )

        return value
    
    # ==================================================
# FULFILLMENT OUTPUT
# ==================================================

class FulfillmentAPISerializer(serializers.ModelSerializer):

    request_uuid = serializers.UUIDField(
        source='blood_request.uuid',
        read_only=True
    )

    donation_uuid = serializers.UUIDField(
        source='donation.uuid',
        read_only=True
    )

    class Meta:

        model = models.BloodRequestFulfillment

        fields = [

            'uuid',
            'request_uuid',
            'donation_uuid',
            'units_fulfilled',
            'verified_at',
            'created_at'

        ]

        read_only_fields = fields
        
        # ==================================================
# ADMIN DASHBOARD FILTERS
# ==================================================

class AdminDashboardFilterSerializer(
    serializers.Serializer
):

    start_date = serializers.DateField(
        required=False
    )

    end_date = serializers.DateField(
        required=False
    )

    blood_group = serializers.ChoiceField(

        choices=models.BloodGroupChoices.choices,

        required=False

    )

    role = serializers.ChoiceField(

        choices=RoleChoices.choices,

        required=False

    )

    city = serializers.CharField(

        required=False,

        max_length=100

    )

    district = serializers.CharField(

        required=False,

        max_length=100

    )

    months = serializers.IntegerField(

        min_value=1,

        max_value=12,

        default=6

    )

    def validate(self, attrs):

        start = attrs.get('start_date')

        end = attrs.get('end_date')

        if start and end and start > end:

            raise serializers.ValidationError({

                'end_date': (
                    'End date cannot be earlier '
                    'than start date.'
                )

            })

        return attrs
    
    # ==================================================
# REPORT SUBMISSION INPUT
# ==================================================

class ReportSubmissionSerializer(
    serializers.Serializer
):

    title = serializers.CharField(

        min_length=5,

        max_length=200,

        trim_whitespace=True

    )

    description = serializers.CharField(

        min_length=10,

        max_length=2000,

        trim_whitespace=True

    )

    blood_request_uuid = serializers.UUIDField(

        required=False,

        allow_null=True

    )

    reported_user_id = serializers.IntegerField(

        required=False,

        allow_null=True,

        min_value=1

    )
    
    # ==================================================
# USER REPORT OUTPUT
# ==================================================

class UserReportAPISerializer(
    serializers.ModelSerializer
):

    request_uuid = serializers.UUIDField(

        source='blood_request.uuid',

        read_only=True,

        allow_null=True

    )

    class Meta:

        model = models.Report

        fields = [

            'uuid',

            'request_uuid',

            'title',

            'description',

            'status',

            'reviewed_at',

            'created_at',

            'updated_at'

        ]

        read_only_fields = fields
        
        
# ==================================================
# ADMIN REPORT API OUTPUT
# ==================================================

class AdminReportAPISerializer(serializers.ModelSerializer):

    reported_by_id = serializers.IntegerField(
        read_only=True
    )

    reported_user_id = serializers.IntegerField(
        read_only=True,
        allow_null=True
    )

    reviewed_by_id = serializers.IntegerField(
        read_only=True,
        allow_null=True
    )

    request_uuid = serializers.UUIDField(
        source='blood_request.uuid',
        read_only=True,
        allow_null=True
    )

    class Meta:

        model = models.Report

        fields = [
            'uuid',
            'reported_by_id',
            'reported_user_id',
            'request_uuid',
            'title',
            'description',
            'status',
            'reviewed_by_id',
            'reviewed_at',
            'admin_remarks',
            'created_at',
            'updated_at'
        ]

        read_only_fields = fields

        
# ==================================================
# ADMIN REPORT REVIEW INPUT
# ==================================================

class ReportReviewSerializer(
    serializers.Serializer
):

    status = serializers.ChoiceField(

        choices=[

            models.ReportStatusChoices.UNDER_REVIEW,

            models.ReportStatusChoices.RESOLVED,

            models.ReportStatusChoices.REJECTED

        ]

    )

    admin_remarks = serializers.CharField(

        min_length=5,

        max_length=1000,

        trim_whitespace=True

    )
    
    # ==================================================
# ADMIN REPORT OUTPUT
# ==================================================

class AdminReportAPISerializer(serializers.ModelSerializer):

    reported_by_id = serializers.IntegerField(
        read_only=True
    )

    reported_user_id = serializers.IntegerField(
        read_only=True,
        allow_null=True
    )

    reviewed_by_id = serializers.IntegerField(
        read_only=True,
        allow_null=True
    )

    request_uuid = serializers.UUIDField(
        source='blood_request.uuid',
        read_only=True,
        allow_null=True
    )

    class Meta:

        model = models.Report

        fields = [
            'uuid',
            'reported_by_id',
            'reported_user_id',
            'request_uuid',
            'title',
            'description',
            'status',
            'reviewed_by_id',
            'reviewed_at',
            'admin_remarks',
            'created_at',
            'updated_at'
        ]

        read_only_fields = fields