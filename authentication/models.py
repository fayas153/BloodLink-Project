import uuid

from django.conf import settings

from django.db import models

from django.contrib.auth.models import AbstractUser

from django.utils import timezone


# Create your models here.


class RoleChoices(models.TextChoices):

    DONOR = 'Donor', 'Donor'

    REQUESTER = 'Requester', 'Requester'

    HOSPITAL = 'Hospital', 'Hospital'

    BLOOD_BANK = 'Blood Bank', 'Blood Bank'

    ADMIN = 'ADMIN', 'ADMIN'


class Profile(AbstractUser):

    role = models.CharField(
        max_length=20,
        choices=RoleChoices.choices,
        default=RoleChoices.REQUESTER
    )

    phone = models.CharField(
        max_length=15,
        null=True,
        blank=True
    )

    address = models.TextField(
        null=True,
        blank=True
    )

    city = models.CharField(
        max_length=100,
        null=True,
        blank=True
    )

    district = models.CharField(
        max_length=100,
        null=True,
        blank=True
    )

    state = models.CharField(
        max_length=100,
        null=True,
        blank=True
    )

    pincode = models.CharField(
        max_length=10,
        null=True,
        blank=True
    )

    profile_picture = models.ImageField(
        upload_to='profile_pictures/',
        null=True,
        blank=True
    )

    is_verified = models.BooleanField(
        default=False
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    class Meta:

        verbose_name = 'Profile'

        verbose_name_plural = 'Profiles'

    def __str__(self):

        return f'{self.username}-{self.role}'
    
    # ==================================================
# ADMINISTRATIVE AUDIT ACTIONS
# ==================================================

class AuditActionChoices(models.TextChoices):

    ACCOUNT_VERIFICATION = (
        'Account Verification',
        'Account Verification'
    )

    ACCOUNT_STATUS = (
        'Account Status',
        'Account Status'
    )

    REPORT_REVIEW = (
        'Report Review',
        'Report Review'
    )


# ==================================================
# ADMINISTRATIVE AUDIT LOG
# ==================================================

class AdminAuditLog(models.Model):

    uuid = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False
    )

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='administrative_actions'
    )

    action = models.CharField(
        max_length=40,
        choices=AuditActionChoices.choices
    )

    target_type = models.CharField(
        max_length=50
    )

    target_identifier = models.CharField(
        max_length=100
    )

    previous_value = models.JSONField(
        default=dict
    )

    new_value = models.JSONField(
        default=dict
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:

        ordering = ['-created_at']

        indexes = [

            models.Index(
                fields=['action', 'created_at'],
                name='admin_audit_action_idx'
            ),

            models.Index(
                fields=[
                    'target_type',
                    'target_identifier'
                ],
                name='admin_audit_target_idx'
            )

        ]

    def __str__(self):

        return (
            f'{self.actor_id} - '
            f'{self.action}'
        )

class AuthenticationSession(models.Model):

    uuid = models.UUIDField(

        default=uuid.uuid4,

        unique=True,

        editable=False

    )

    user = models.ForeignKey(

        settings.AUTH_USER_MODEL,

        on_delete=models.CASCADE,

        related_name='authentication_sessions'

    )

    current_refresh_jti = models.CharField(

        max_length=255,

        unique=True

    )

    created_at = models.DateTimeField(

        auto_now_add=True

    )

    last_used_at = models.DateTimeField(

        default=timezone.now

    )

    expires_at = models.DateTimeField()

    revoked_at = models.DateTimeField(

        null=True,

        blank=True

    )

    revocation_reason = models.CharField(

        max_length=100,

        blank=True

    )


    class Meta:

        ordering = ['-created_at']

        indexes = [

            models.Index(

                fields=[
                    'user',
                    'revoked_at'
                ],

                name='auth_session_user_idx'

            ),

            models.Index(

                fields=['expires_at'],

                name='auth_session_expiry_idx'

            )

        ]


    @property
    def is_active(self):

        return (

            self.revoked_at is None

            and self.expires_at > timezone.now()

        )


    def __str__(self):

        return str(self.uuid)