
import uuid

from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import (
    MinValueValidator,
    MaxValueValidator,
)
from django.utils import timezone

from authentication.models import RoleChoices


# ==========================================
# BASE CLASS
# ==========================================

class BaseClass(models.Model):

    uuid = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False
    )

    active_status = models.BooleanField(
        default=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    class Meta:

        abstract = True


# ==========================================
# MODEL CHOICES
# ==========================================

class BloodGroupChoices(models.TextChoices):

    A_POSITIVE = 'A+', 'A Positive'
    A_NEGATIVE = 'A-', 'A Negative'

    B_POSITIVE = 'B+', 'B Positive'
    B_NEGATIVE = 'B-', 'B Negative'

    AB_POSITIVE = 'AB+', 'AB Positive'
    AB_NEGATIVE = 'AB-', 'AB Negative'

    O_POSITIVE = 'O+', 'O Positive'
    O_NEGATIVE = 'O-', 'O Negative'


class BloodComponentChoices(models.TextChoices):

    WHOLE_BLOOD = 'Whole Blood', 'Whole Blood'

    RED_CELLS = 'Red Cells', 'Red Cells'

    PLASMA = 'Plasma', 'Plasma'

    PLATELETS = 'Platelets', 'Platelets'


class UrgencyChoices(models.TextChoices):

    NORMAL = 'Normal', 'Normal'

    URGENT = 'Urgent', 'Urgent'

    EMERGENCY = 'Emergency', 'Emergency'


class RequestStatusChoices(models.TextChoices):

    PENDING = 'Pending', 'Pending'

    ACCEPTED = 'Accepted', 'Accepted'

    IN_PROGRESS = 'In Progress', 'In Progress'

    COMPLETED = 'Completed', 'Completed'

    CANCELLED = 'Cancelled', 'Cancelled'

    EXPIRED = 'Expired', 'Expired'


class ResponseStatusChoices(models.TextChoices):

    PENDING = 'Pending', 'Pending'

    ACCEPTED = 'Accepted', 'Accepted'

    REJECTED = 'Rejected', 'Rejected'


class DonationStatusChoices(models.TextChoices):

    SCHEDULED = 'Scheduled', 'Scheduled'

    COMPLETED = 'Completed', 'Completed'

    CANCELLED = 'Cancelled', 'Cancelled'


class NotificationTypeChoices(models.TextChoices):

    BLOOD_REQUEST = 'Blood Request', 'Blood Request'

    DONOR_RESPONSE = 'Donor Response', 'Donor Response'

    STATUS_UPDATE = 'Status Update', 'Status Update'

    VERIFICATION = 'Verification', 'Verification'

    GENERAL = 'General', 'General'


class ReportStatusChoices(models.TextChoices):

    PENDING = 'Pending', 'Pending'

    UNDER_REVIEW = 'Under Review', 'Under Review'

    RESOLVED = 'Resolved', 'Resolved'

    REJECTED = 'Rejected', 'Rejected'


# ==========================================
# DONOR PROFILE MODEL
# ==========================================

class DonorProfile(BaseClass):

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='donor_profile'
    )

    blood_group = models.CharField(
        max_length=3,
        choices=BloodGroupChoices.choices,
        db_index=True
    )

    date_of_birth = models.DateField()

    weight = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(1)]
    )

    last_donation_date = models.DateField(
        null=True,
        blank=True
    )

    is_available = models.BooleanField(
        default=False,
        db_index=True
    )

    latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
        validators=[
            MinValueValidator(-90),
            MaxValueValidator(90)
        ]
    )

    longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
        validators=[
            MinValueValidator(-180),
            MaxValueValidator(180)
        ]
    )
    
    receive_emergency_emails = models.BooleanField(
    default=False
    )

    class Meta:

        ordering = ['-created_at']

        indexes = [
            models.Index(
                fields=[
                    'blood_group',
                    'is_available',
                    'active_status'
                ],
                name='donor_search_idx'
            )
        ]

        constraints = [
            models.CheckConstraint(
                condition=models.Q(weight__gt=0),
                name='donor_positive_weight'
            )
        ]

    @property
    def age(self):

        today = timezone.localdate()

        return (
            today.year - self.date_of_birth.year
            - (
                (today.month, today.day)
                <
                (
                    self.date_of_birth.month,
                    self.date_of_birth.day
                )
            )
        )

    def clean(self):

        super().clean()

        errors = {}

        if self.user_id:

            if self.user.role != RoleChoices.DONOR:

                errors['user'] = (
                    'User must have the Donor role'
                )

        today = timezone.localdate()

        if self.date_of_birth:

            if self.date_of_birth > today:

                errors['date_of_birth'] = (
                    'Date of birth cannot be in the future'
                )

        if self.last_donation_date:

            if self.last_donation_date > today:

                errors['last_donation_date'] = (
                    'Donation date cannot be in the future'
                )

        if (
            (self.latitude is None)
            !=
            (self.longitude is None)
        ):

            errors['latitude'] = (
                'Provide both latitude and longitude'
            )

        if errors:

            raise ValidationError(errors)

    def __str__(self):

        return (
            f'{self.user.username} - '
            f'{self.blood_group}'
        )


# ==========================================
# HOSPITAL MODEL
# ==========================================

class Hospital(BaseClass):

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='hospital_profile'
    )

    name = models.CharField(
        max_length=200
    )

    registration_number = models.CharField(
        max_length=100,
        unique=True
    )

    contact_person = models.CharField(
        max_length=150
    )

    emergency_contact = models.CharField(
        max_length=15
    )

    website = models.URLField(
        blank=True
    )

    latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
        validators=[
            MinValueValidator(-90),
            MaxValueValidator(90)
        ]
    )

    longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
        validators=[
            MinValueValidator(-180),
            MaxValueValidator(180)
        ]
    )

    class Meta:

        ordering = ['name']

    def clean(self):

        super().clean()

        if self.user_id:

            if self.user.role != RoleChoices.HOSPITAL:

                raise ValidationError({
                    'user': 'User must have the Hospital role'
                })

        if (
            (self.latitude is None)
            !=
            (self.longitude is None)
        ):

            raise ValidationError({
                'latitude': 'Provide both coordinates'
            })

    def __str__(self):

        return self.name


# ==========================================
# BLOOD BANK MODEL
# ==========================================

class BloodBank(BaseClass):

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='blood_bank_profile'
    )

    name = models.CharField(
        max_length=200
    )

    license_number = models.CharField(
        max_length=100,
        unique=True
    )

    contact_person = models.CharField(
        max_length=150
    )

    emergency_contact = models.CharField(
        max_length=15
    )

    website = models.URLField(
        blank=True
    )

    latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
        validators=[
            MinValueValidator(-90),
            MaxValueValidator(90)
        ]
    )

    longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
        validators=[
            MinValueValidator(-180),
            MaxValueValidator(180)
        ]
    )

    class Meta:

        ordering = ['name']

    def clean(self):

        super().clean()

        if self.user_id:

            if self.user.role != RoleChoices.BLOOD_BANK:

                raise ValidationError({
                    'user': 'User must have the Blood Bank role'
                })

        if (
            (self.latitude is None)
            !=
            (self.longitude is None)
        ):

            raise ValidationError({
                'latitude': 'Provide both coordinates'
            })

    def __str__(self):

        return self.name


# ==========================================
# BLOOD REQUEST MODEL
# ==========================================

class BloodRequest(BaseClass):

    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='blood_requests'
    )

    hospital = models.ForeignKey(
        Hospital,
        on_delete=models.PROTECT,
        related_name='blood_requests'
    )

    patient_name = models.CharField(
        max_length=150
    )

    blood_group = models.CharField(
        max_length=3,
        choices=BloodGroupChoices.choices
    )

    blood_component = models.CharField(
        max_length=20,
        choices=BloodComponentChoices.choices,
        default=BloodComponentChoices.RED_CELLS
    )

    units_required = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )

    urgency = models.CharField(
        max_length=20,
        choices=UrgencyChoices.choices,
        default=UrgencyChoices.NORMAL
    )

    required_date = models.DateTimeField()

    contact_number = models.CharField(
        max_length=15
    )

    description = models.TextField(
        blank=True
    )

    status = models.CharField(
        max_length=20,
        choices=RequestStatusChoices.choices,
        default=RequestStatusChoices.PENDING
    )

    class Meta:

        ordering = ['-created_at']

        indexes = [
            models.Index(
                fields=[
                    'blood_group',
                    'status',
                    'urgency'
                ],
                name='blood_request_search_idx'
            )
        ]

        constraints = [
            models.CheckConstraint(
                condition=models.Q(units_required__gt=0),
                name='request_positive_units'
            )
        ]

    def clean(self):

        super().clean()

        if self.requested_by_id:

            allowed_roles = [
                RoleChoices.REQUESTER,
                RoleChoices.HOSPITAL,
                RoleChoices.BLOOD_BANK,
            ]

            if self.requested_by.role not in allowed_roles:

                raise ValidationError({
                    'requested_by': 'Invalid requester role'
                })

            if self.requested_by.role in [
                RoleChoices.HOSPITAL,
                RoleChoices.BLOOD_BANK,
            ]:

                if not self.requested_by.is_verified:

                    raise ValidationError({
                        'requested_by': (
                            'Institution verification required'
                        )
                    })

        if self._state.adding and self.required_date:

            if self.required_date <= timezone.now():

                raise ValidationError({
                    'required_date': (
                        'Required date must be in the future'
                    )
                })

    def __str__(self):

        return (
            f'{self.blood_group} - '
            f'{self.units_required} units - '
            f'{self.status}'
        )


# ==========================================
# DONOR RESPONSE MODEL
# ==========================================

class DonorResponse(BaseClass):

    blood_request = models.ForeignKey(
        BloodRequest,
        on_delete=models.PROTECT,
        related_name='donor_responses'
    )

    donor = models.ForeignKey(
        DonorProfile,
        on_delete=models.PROTECT,
        related_name='responses'
    )

    status = models.CharField(
        max_length=20,
        choices=ResponseStatusChoices.choices,
        default=ResponseStatusChoices.PENDING
    )

    message = models.TextField(
        blank=True
    )

    responded_at = models.DateTimeField(
        null=True,
        blank=True
    )

    class Meta:

        ordering = ['-created_at']

        constraints = [
            models.UniqueConstraint(
                fields=['blood_request', 'donor'],
                name='unique_donor_request_response'
            )
        ]

    def __str__(self):

        return (
            f'{self.donor.user.username} - '
            f'{self.status}'
        )


# ==========================================
# DONATION MODEL
# ==========================================

class Donation(BaseClass):

    donor = models.ForeignKey(
        DonorProfile,
        on_delete=models.PROTECT,
        related_name='donations'
    )

    blood_request = models.ForeignKey(
        BloodRequest,
        on_delete=models.PROTECT,
        related_name='donations',
        null=True,
        blank=True
    )

    hospital = models.ForeignKey(
        Hospital,
        on_delete=models.PROTECT,
        related_name='donations',
        null=True,
        blank=True
    )

    blood_bank = models.ForeignKey(
        BloodBank,
        on_delete=models.PROTECT,
        related_name='donations',
        null=True,
        blank=True
    )

    blood_group = models.CharField(
        max_length=3,
        choices=BloodGroupChoices.choices
    )

    blood_component = models.CharField(
        max_length=20,
        choices=BloodComponentChoices.choices,
        default=BloodComponentChoices.WHOLE_BLOOD
    )

    units_donated = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)]
    )

    donation_date = models.DateField()

    status = models.CharField(
        max_length=20,
        choices=DonationStatusChoices.choices,
        default=DonationStatusChoices.SCHEDULED
    )

    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='verified_donations',
        null=True,
        blank=True
    )

    verified_at = models.DateTimeField(
        null=True,
        blank=True
    )

    remarks = models.TextField(
        blank=True
    )

    class Meta:

        ordering = ['-donation_date']

        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(
                        hospital__isnull=False,
                        blood_bank__isnull=True
                    )
                    |
                    models.Q(
                        hospital__isnull=True,
                        blood_bank__isnull=False
                    )
                ),
                name='donation_one_institution'
            ),

            models.CheckConstraint(
                condition=models.Q(units_donated__gt=0),
                name='donation_positive_units'
            ),

            models.CheckConstraint(
                condition=(
                    ~models.Q(status='Completed')
                    |
                    models.Q(
                        verified_by__isnull=False,
                        verified_at__isnull=False
                    )
                ),
                name='completed_donation_verified'
            )
        ]

    def clean(self):

        super().clean()

        if bool(self.hospital_id) == bool(self.blood_bank_id):

            raise ValidationError(
                'Select exactly one hospital or blood bank'
            )

        if self.status == DonationStatusChoices.COMPLETED:

            if self.donation_date:

                if self.donation_date > timezone.localdate():

                    raise ValidationError({
                        'donation_date': (
                            'Completed donation cannot have a future date'
                        )
                    })

            if not self.verified_by_id or not self.verified_at:

                raise ValidationError(
                    'Completed donation requires verification'
                )

            institution = self.hospital or self.blood_bank

            if institution and self.verified_by_id:

                if (
                    self.verified_by_id != institution.user_id
                    or not self.verified_by.is_verified
                    or not self.verified_by.is_active
                ):

                    raise ValidationError({
                        'verified_by': (
                            'Verification must come from the active, '
                            'verified institution recording the donation'
                        )
                    })

    def __str__(self):

        return (
            f'{self.donor.user.username} - '
            f'{self.donation_date}'
        )


# ==========================================
# BLOOD INVENTORY MODEL
# ==========================================

class BloodInventory(BaseClass):

    hospital = models.ForeignKey(
        Hospital,
        on_delete=models.PROTECT,
        related_name='inventory',
        null=True,
        blank=True
    )

    blood_bank = models.ForeignKey(
        BloodBank,
        on_delete=models.PROTECT,
        related_name='inventory',
        null=True,
        blank=True
    )

    blood_group = models.CharField(
        max_length=3,
        choices=BloodGroupChoices.choices
    )

    blood_component = models.CharField(
        max_length=20,
        choices=BloodComponentChoices.choices
    )

    units_available = models.PositiveIntegerField(
        default=0
    )

    expiry_date = models.DateField()

    batch_number = models.CharField(
        max_length=100
    )

    class Meta:

        verbose_name_plural = 'Blood inventories'

        ordering = ['expiry_date']

        indexes = [
            models.Index(
                fields=[
                    'blood_group',
                    'blood_component',
                    'expiry_date'
                ],
                name='inventory_search_idx'
            )
        ]

        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(
                        hospital__isnull=False,
                        blood_bank__isnull=True
                    )
                    |
                    models.Q(
                        hospital__isnull=True,
                        blood_bank__isnull=False
                    )
                ),
                name='inventory_one_institution'
            ),

            models.UniqueConstraint(
                fields=['hospital', 'batch_number'],
                name='unique_hospital_batch'
            ),

            models.UniqueConstraint(
                fields=['blood_bank', 'batch_number'],
                name='unique_blood_bank_batch'
            )
        ]

    @property
    def is_expired(self):

        return self.expiry_date < timezone.localdate()

    def clean(self):

        super().clean()

        if bool(self.hospital_id) == bool(self.blood_bank_id):

            raise ValidationError(
                'Select exactly one hospital or blood bank'
            )

    def __str__(self):

        return (
            f'{self.blood_group} - '
            f'{self.blood_component} - '
            f'{self.units_available} units'
        )


# ==========================================
# NOTIFICATION MODEL
# ==========================================

class Notification(BaseClass):

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='notifications'
    )

    blood_request = models.ForeignKey(
        BloodRequest,
        on_delete=models.PROTECT,
        related_name='notifications',
        null=True,
        blank=True
    )

    title = models.CharField(max_length=200)

    message = models.TextField()

    notification_type = models.CharField(
        max_length=30,
        choices=NotificationTypeChoices.choices,
        default=NotificationTypeChoices.GENERAL
    )

    is_read = models.BooleanField(default=False)

    email_sent = models.BooleanField(default=False)

    read_at = models.DateTimeField(
        null=True,
        blank=True
    )

    # Phase 12: New fields

    event_key = models.CharField(
        max_length=200,
        unique=True,
        null=True,
        blank=True,
        editable=False
    )

    email_attempted_at = models.DateTimeField(
        null=True,
        blank=True
    )

    class Meta:

        ordering = ['-created_at']

        indexes = [
            models.Index(
                fields=['user', 'is_read'],
                name='notification_unread_idx'
            )
        ]

    def __str__(self):
        return self.title

    class Meta:

        ordering = ['-created_at']

        indexes = [
            models.Index(
                fields=['user', 'is_read'],
                name='notification_unread_idx'
            )
        ]

    def __str__(self):

        return self.title


# ==========================================
# REQUEST TRACKING MODEL
# ==========================================

class RequestTracking(BaseClass):

    blood_request = models.ForeignKey(
        BloodRequest,
        on_delete=models.PROTECT,
        related_name='tracking_history'
    )

    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='request_updates'
    )

    previous_status = models.CharField(
        max_length=20,
        choices=RequestStatusChoices.choices,
        blank=True
    )

    new_status = models.CharField(
        max_length=20,
        choices=RequestStatusChoices.choices
    )

    remarks = models.TextField(
        blank=True
    )

    class Meta:

        ordering = ['created_at']

    def __str__(self):

        return (
            f'{self.previous_status} to '
            f'{self.new_status}'
        )


# ==========================================
# REPORT MODEL
# ==========================================

class Report(BaseClass):

    reported_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='submitted_reports'
    )

    reported_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='received_reports',
        null=True,
        blank=True
    )

    blood_request = models.ForeignKey(
        BloodRequest,
        on_delete=models.PROTECT,
        related_name='reports',
        null=True,
        blank=True
    )

    title = models.CharField(
        max_length=200
    )

    description = models.TextField()

    status = models.CharField(
        max_length=20,
        choices=ReportStatusChoices.choices,
        default=ReportStatusChoices.PENDING
    )

    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='reviewed_reports',
        null=True,
        blank=True
    )

    reviewed_at = models.DateTimeField(
        null=True,
        blank=True
    )

    admin_remarks = models.TextField(
        blank=True
    )

    class Meta:

        ordering = ['-created_at']

    def __str__(self):

        return self.title

# ==================================================
# BLOOD REQUEST FULFILLMENT
# ==================================================

class BloodRequestFulfillment(BaseClass):

    blood_request = models.ForeignKey(
        BloodRequest,
        on_delete=models.PROTECT,
        related_name='fulfillments'
    )

    donation = models.ForeignKey(
        Donation,
        on_delete=models.PROTECT,
        related_name='fulfillments'
    )

    units_fulfilled = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )

    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='verified_fulfillments'
    )

    verified_at = models.DateTimeField(
        default=timezone.now
    )

    remarks = models.TextField(
        blank=True
    )

    class Meta:

        ordering = ['-created_at']

        constraints = [

            models.UniqueConstraint(
                fields=['blood_request', 'donation'],
                name='unique_request_donation_fulfillment'
            ),

            models.CheckConstraint(
                condition=models.Q(
                    units_fulfilled__gt=0
                ),
                name='fulfillment_positive_units'
            )

        ]

    def __str__(self):

        return (
            f'{self.blood_request.uuid} - '
            f'{self.units_fulfilled} units'
        )