
from django.contrib import admin, messages

from django.contrib.auth.admin import UserAdmin

from django.db import transaction

from . import models

from .models import (
    AdminAuditLog,
    RoleChoices,
    AuditActionChoices,
)

from .audit import create_admin_audit


# ==================================================
# PROFILE ADMINISTRATION
# ==================================================

@admin.register(models.Profile)
class ProfileAdmin(UserAdmin):

    list_display = (
        'id',
        'username',
        'email',
        'role',
        'phone',
        'city',
        'is_verified',
        'is_active',
    )

    list_filter = (
        'role',
        'is_verified',
        'is_active',
        'is_staff',
        'city',
    )

    search_fields = (
        'username',
        'first_name',
        'last_name',
        'email',
        'phone',
        'city',
    )

    ordering = ('-id',)

    readonly_fields = (
        'created_at',
        'updated_at',
    )

    fieldsets = UserAdmin.fieldsets + (
        (
            'BloodLink Profile Details',
            {
                'fields': (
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
                )
            }
        ),
    )

    add_fieldsets = UserAdmin.add_fieldsets + (
        (
            'BloodLink Account Details',
            {
                'fields': (
                    'email',
                    'role',
                    'phone',
                )
            }
        ),
    )


    # ==============================================
    # ADMIN ACCOUNT VERIFICATION ACTIONS
    # ==============================================

    actions = (
        'verify_selected_accounts',
        'revoke_selected_verification',
    )


    # ==============================================
    # PROTECT SENSITIVE ACCOUNT FIELDS
    # ==============================================

    def get_readonly_fields(self, request, obj=None):

        fields = list(
            super().get_readonly_fields(
                request,
                obj
            )
        )

        if obj is not None:

            fields.extend([
                'role',
                'is_verified',
                'is_active',
                'is_staff',
                'is_superuser',
                'groups',
                'user_permissions',
            ])

        return tuple(dict.fromkeys(fields))


    # ==============================================
    # PREVENT DIRECT ACCOUNT CREATION
    # ==============================================

    def has_add_permission(self, request):

        return False


    # ==============================================
    # PREVENT DIRECT ACCOUNT DELETION
    # ==============================================

    def has_delete_permission(self, request, obj=None):

        return False


    # ==============================================
    # VERIFICATION PERMISSION
    # ==============================================

    def has_verification_permission(self, request):

        return bool(

            request.user.is_authenticated

            and request.user.is_active

            and request.user.is_staff

            and request.user.role == RoleChoices.ADMIN

            and self.has_change_permission(request)

        )


    # ==============================================
    # CONTROL ACTION VISIBILITY
    # ==============================================

    def get_actions(self, request):

        actions = super().get_actions(request)

        if not self.has_verification_permission(request):

            actions.pop(
                'verify_selected_accounts',
                None
            )

            actions.pop(
                'revoke_selected_verification',
                None
            )

        return actions


    # ==============================================
    # UPDATE ACCOUNT VERIFICATION
    # ==============================================

    def update_account_verification(
        self,
        request,
        queryset,
        verified
    ):

        from blood.models import Hospital, BloodBank

        if not self.has_verification_permission(request):

            self.message_user(
                request,
                'You are not authorized to change account verification.',
                level=messages.ERROR
            )

            return

        updated_count = 0

        unchanged_count = 0

        skipped_count = 0

        failed_count = 0

        profile_ids = list(
            queryset.values_list('pk', flat=True)
        )

        for profile_id in profile_ids:

            try:

                with transaction.atomic():

                    profile = (
                        models.Profile.objects
                        .select_for_update()
                        .get(pk=profile_id)
                    )


                    # Protect administrative accounts

                    if (

                        profile.pk == request.user.pk

                        or profile.role == RoleChoices.ADMIN

                        or profile.is_staff

                        or profile.is_superuser

                    ):

                        skipped_count += 1

                        self.message_user(

                            request,

                            f'{profile.username}: '
                            'Administrative accounts cannot be modified.',

                            level=messages.WARNING

                        )

                        continue


                    # Check object-level admin permissions

                    if not self.has_change_permission(
                        request,
                        profile
                    ):

                        skipped_count += 1

                        self.message_user(

                            request,

                            f'{profile.username}: '
                            'Permission denied.',

                            level=messages.WARNING

                        )

                        continue


                    # Validate institution profiles

                    if verified:

                        if profile.role == RoleChoices.HOSPITAL:

                            if not Hospital.objects.filter(

                                user=profile,

                                active_status=True

                            ).exists():

                                skipped_count += 1

                                self.message_user(

                                    request,

                                    f'{profile.username}: '
                                    'An active hospital profile is required.',

                                    level=messages.WARNING

                                )

                                continue


                        elif profile.role == RoleChoices.BLOOD_BANK:

                            if not BloodBank.objects.filter(

                                user=profile,

                                active_status=True

                            ).exists():

                                skipped_count += 1

                                self.message_user(

                                    request,

                                    f'{profile.username}: '
                                    'An active blood bank profile is required.',

                                    level=messages.WARNING

                                )

                                continue


                    # Capture previous verification status

                    previous_verified = profile.is_verified


                    # Avoid duplicate updates and audit records

                    if previous_verified == verified:

                        unchanged_count += 1

                        continue


                    # Update verification status

                    profile.is_verified = verified

                    profile.save(

                        update_fields=[

                            'is_verified',

                            'updated_at',

                        ]

                    )


                    # Create administrative audit record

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

                updated_count += 1

            except models.Profile.DoesNotExist:

                skipped_count += 1

                self.message_user(

                    request,

                    f'Account ID {profile_id} no longer exists.',

                    level=messages.WARNING

                )

            except Exception:

                failed_count += 1

                self.message_user(

                    request,

                    f'Account ID {profile_id}: '
                    'Verification update failed and was rolled back.',

                    level=messages.ERROR

                )


        # Display operation summary

        action_label = (

            'verified'

            if verified

            else 'verification revoked for'

        )

        if updated_count:

            self.message_user(

                request,

                f'Successfully {action_label} '
                f'{updated_count} account(s).',

                level=messages.SUCCESS

            )

        if unchanged_count:

            self.message_user(

                request,

                f'{unchanged_count} account(s) already '
                'had the requested verification status.',

                level=messages.INFO

            )

        if skipped_count:

            self.message_user(

                request,

                f'{skipped_count} account(s) were skipped.',

                level=messages.WARNING

            )

        if failed_count:

            self.message_user(

                request,

                f'{failed_count} account(s) could not be updated.',

                level=messages.ERROR

            )


    # ==============================================
    # VERIFY SELECTED ACCOUNTS
    # ==============================================

    @admin.action(
        description='Verify selected accounts',
        permissions=['verification']
    )
    def verify_selected_accounts(self, request, queryset):

        self.update_account_verification(

            request=request,

            queryset=queryset,

            verified=True

        )


    # ==============================================
    # REVOKE SELECTED ACCOUNT VERIFICATION
    # ==============================================

    @admin.action(
        description='Revoke selected account verification',
        permissions=['verification']
    )
    def revoke_selected_verification(self, request, queryset):

        self.update_account_verification(

            request=request,

            queryset=queryset,

            verified=False

        )



# ==================================================
# ADMIN AUDIT LOG ADMINISTRATION
# ==================================================

@admin.register(AdminAuditLog)
class AdminAuditLogAdmin(admin.ModelAdmin):

    list_display = (

        'uuid',

        'actor',

        'action',

        'target_type',

        'target_identifier',

        'created_at'

    )

    list_filter = (

        'action',

        'target_type',

        'created_at'

    )

    search_fields = (

        'target_identifier',

        'actor__username'

    )

    readonly_fields = (

        'uuid',

        'actor',

        'action',

        'target_type',

        'target_identifier',

        'previous_value',

        'new_value',

        'created_at'

    )


    # ==============================================
    # AUDIT LOG VIEW PERMISSION
    # ==============================================

    def has_view_permission(self, request, obj=None):

        return bool(

            request.user.is_active

            and request.user.is_staff

            and request.user.role == 'ADMIN'

        )


    # ==============================================
    # PROTECT AUDIT LOG RECORDS
    # ==============================================

    def has_add_permission(self, request):

        return False


    def has_change_permission(self, request, obj=None):

        return False


    def has_delete_permission(self, request, obj=None):

        return False
