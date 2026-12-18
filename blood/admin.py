from django.utils import timezone

from django.contrib import admin

from . import models

from .models import BloodRequestFulfillment


# Common Admin Configuration

class BaseAdmin(admin.ModelAdmin):

    readonly_fields = (
        'uuid',
        'created_at',
        'updated_at',
    )

    list_per_page = 20

    def has_delete_permission(self, request, obj=None):

        return False


# Donor Profile Admin

@admin.register(models.DonorProfile)
class DonorProfileAdmin(BaseAdmin):

    list_display = (
        'id',
        'user',
        'blood_group',
        'age',
        'weight',
        'is_available',
        'last_donation_date',
        'active_status',
    )

    list_filter = (
        'blood_group',
        'is_available',
        'active_status',
    )

    search_fields = (
        'user__username',
        'user__first_name',
        'user__last_name',
        'user__phone',
        'user__city',
    )

    autocomplete_fields = ('user',)


# Hospital Admin

@admin.register(models.Hospital)
class HospitalAdmin(BaseAdmin):

    list_display = (
        'id',
        'name',
        'registration_number',
        'contact_person',
        'emergency_contact',
        'account_verified',
        'active_status',
    )

    list_filter = (
        'user__is_verified',
        'active_status',
    )

    search_fields = (
        'name',
        'registration_number',
        'contact_person',
        'user__city',
    )

    autocomplete_fields = ('user',)

    @admin.display(
        boolean=True,
        description='Verified'
    )
    def account_verified(self, obj):

        return obj.user.is_verified


# Blood Bank Admin

@admin.register(models.BloodBank)
class BloodBankAdmin(BaseAdmin):

    list_display = (
        'id',
        'name',
        'license_number',
        'contact_person',
        'emergency_contact',
        'account_verified',
        'active_status',
    )

    list_filter = (
        'user__is_verified',
        'active_status',
    )

    search_fields = (
        'name',
        'license_number',
        'user__city',
    )

    autocomplete_fields = ('user',)

    @admin.display(
        boolean=True,
        description='Verified'
    )
    def account_verified(self, obj):

        return obj.user.is_verified


# Blood Request Admin

@admin.register(models.BloodRequest)
class BloodRequestAdmin(BaseAdmin):

    list_display = (
        'id',
        'requested_by',
        'hospital',
        'blood_group',
        'blood_component',
        'units_required',
        'urgency',
        'status',
        'required_date',
        'active_status',
    )

    list_filter = (
        'blood_group',
        'blood_component',
        'urgency',
        'status',
        'active_status',
    )

    search_fields = (
        'requested_by__username',
        'hospital__name',
        'patient_name',
    )

    autocomplete_fields = (
        'requested_by',
        'hospital',
    )

    date_hierarchy = 'created_at'


# Donor Response Admin

@admin.register(models.DonorResponse)
class DonorResponseAdmin(BaseAdmin):

    list_display = (
        'id',
        'donor',
        'blood_request',
        'status',
        'responded_at',
        'active_status',
    )

    list_filter = (
        'status',
        'active_status',
    )

    search_fields = (
        'donor__user__username',
        'blood_request__patient_name',
    )

    autocomplete_fields = (
        'donor',
        'blood_request',
    )


# Donation Admin

@admin.register(models.Donation)
class DonationAdmin(BaseAdmin):

    list_display = (
        'id',
        'donor',
        'blood_group',
        'blood_component',
        'units_donated',
        'donation_date',
        'status',
        'verified_by',
    )

    list_filter = (
        'blood_group',
        'blood_component',
        'status',
        'active_status',
    )

    search_fields = (
        'donor__user__username',
        'hospital__name',
        'blood_bank__name',
    )

    autocomplete_fields = (
        'donor',
        'blood_request',
        'hospital',
        'blood_bank',
        'verified_by',
    )

    date_hierarchy = 'donation_date'
    
    def has_add_permission(self, request):

        return False


    def has_change_permission(self, request, obj=None):

        return False


    def has_delete_permission(self, request, obj=None):

        return False


# Blood Inventory Admin
@admin.register(models.BloodInventory)
class BloodInventoryAdmin(BaseAdmin):

    list_display = (
        'batch_number',
        'hospital',
        'blood_bank',
        'blood_group',
        'blood_component',
        'units_available',
        'expiry_date',
        'expiry_status',
        'active_status',
    )

    list_filter = (
        'blood_group',
        'blood_component',
        'active_status',
        'expiry_date',
    )

    search_fields = (
        'batch_number',
        'hospital__name',
        'blood_bank__name',
    )

    autocomplete_fields = (
        'hospital',
        'blood_bank',
    )

    ordering = ('expiry_date',)

    @admin.display(
        boolean=True,
        description='Expired'
    )
    def expiry_status(self, obj):

        return obj.expiry_date < timezone.localdate()

    def has_add_permission(self, request):

        return False

    def has_change_permission(self, request, obj=None):

        return False

    def has_delete_permission(self, request, obj=None):

        return False

# Notification Admin

@admin.register(models.Notification)
class NotificationAdmin(BaseAdmin):

    list_display = (
        'id',
        'user',
        'title',
        'notification_type',
        'is_read',
        'email_sent',
        'created_at',
    )

    list_filter = (
        'notification_type',
        'is_read',
        'email_sent',
        'active_status',
    )

    search_fields = (
        'user__username',
        'title',
    )

    autocomplete_fields = (
        'user',
        'blood_request',
    )
    
    list_display = (

    'title',

    'user',

    'notification_type',

    'is_read',

    'email_sent',

    'email_attempted_at',

    'active_status',

    'created_at'

    )

    list_filter = (

        'notification_type',

        'is_read',

        'email_sent',

        'active_status'

    )

    search_fields = (

        'title',

        'user__username',

        'message'

    )

    readonly_fields = (

        'uuid',

        'created_at',

        'updated_at',

        'event_key',

        'email_sent',

        'email_attempted_at'

    )
    
    def has_add_permission(self, request):

        return False


    def has_change_permission(
    self,
    request,
    obj=None
    ):

        return False


# Request Tracking Admin

@admin.register(models.RequestTracking)
class RequestTrackingAdmin(BaseAdmin):

    list_display = (
        'id',
        'blood_request',
        'updated_by',
        'previous_status',
        'new_status',
        'created_at',
    )

    list_filter = (
        'previous_status',
        'new_status',
    )

    search_fields = (
        'blood_request__patient_name',
        'updated_by__username',
    )

    readonly_fields = BaseAdmin.readonly_fields + (
        'blood_request',
        'updated_by',
        'previous_status',
        'new_status',
        'remarks',
        'active_status',
    )

    def has_add_permission(self, request):

        return False

    def has_change_permission(self, request, obj=None):

        return False


# Report Admin

@admin.register(models.Report)
class ReportAdmin(BaseAdmin):

    list_display = (
        'id',
        'title',
        'reported_by',
        'reported_user',
        'status',
        'reviewed_by',
        'created_at',
    )

    list_filter = (
        'status',
        'active_status',
    )

    search_fields = (
        'title',
        'reported_by__username',
        'reported_user__username',
    )

    autocomplete_fields = (
        'reported_by',
        'reported_user',
        'blood_request',
        'reviewed_by',
    )

@admin.register(BloodRequestFulfillment)
class BloodRequestFulfillmentAdmin(admin.ModelAdmin):

    list_display = (

        'uuid',

        'blood_request',

        'donation',

        'units_fulfilled',

        'verified_by',

        'verified_at'

    )

    list_filter = (

        'active_status',

        'verified_at'

    )

    search_fields = (

        'blood_request__uuid',

        'donation__uuid',

        'verified_by__username'

    )

    readonly_fields = (

        'uuid',

        'blood_request',

        'donation',

        'units_fulfilled',

        'verified_by',

        'verified_at',

        'remarks',

        'active_status',

        'created_at',

        'updated_at'

    )

    def has_add_permission(self, request):

        return False

    def has_change_permission(self, request, obj=None):

        return False

    def has_delete_permission(self, request, obj=None):

        return False