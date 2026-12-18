
from rest_framework.permissions import (
    BasePermission,
    SAFE_METHODS
)

from authentication.models import RoleChoices

from authentication.permissions import (
    IsAdmin,
    IsDonor,
    IsHospital,
    IsBloodBank,
    CanManageInventory,
    IsVerifiedHospital,
    IsVerifiedBloodBank
)

# Donor List and Create Permission

class DonorListCreatePermission(BasePermission):

    message = 'You are not permitted to perform this operation'

    def has_permission(self, request, view):

        user = request.user

        if not (
            user
            and user.is_authenticated
            and user.is_active
        ):

            return False

        if request.method in SAFE_METHODS:

            if IsAdmin().has_permission(request, view):

                return True

            if user.role == RoleChoices.REQUESTER:

                return True

            if user.role in [
                RoleChoices.HOSPITAL,
                RoleChoices.BLOOD_BANK
            ]:

                return user.is_verified

            return False

        if request.method == 'POST':

            return IsDonor().has_permission(
                request,
                view
            )

        return False


# Donor Owner or Administrator Permission

class DonorDetailPermission(BasePermission):

    message = 'You do not have permission to access this donor'

    def has_permission(self, request, view):

        if IsAdmin().has_permission(request, view):

            return request.method in SAFE_METHODS

        return IsDonor().has_permission(
            request,
            view
        )

    def has_object_permission(self, request, view, obj):

        if IsAdmin().has_permission(request, view):

            return request.method in SAFE_METHODS

        return obj.user_id == request.user.pk


from authentication.permissions import (
    CanCreateBloodRequest,
    IsVerifiedDonor,
    IsVerifiedHospital
)


# Blood Request Access Permission

class BloodRequestAccessPermission(BasePermission):

    message = 'Blood request access is not permitted'

    def has_permission(self, request, view):

        user = request.user

        if not (
            user
            and user.is_authenticated
            and user.is_active
        ):

            return False

        if request.method in SAFE_METHODS:

            if IsAdmin().has_permission(request, view):

                return True

            if user.role == RoleChoices.REQUESTER:

                return True

            if user.role in [
                RoleChoices.DONOR,
                RoleChoices.HOSPITAL,
                RoleChoices.BLOOD_BANK
            ]:

                return user.is_verified

        return CanCreateBloodRequest().has_permission(
            request,
            view
        )


# Blood Request Owner Permission

class BloodRequestOwnerPermission(BasePermission):

    message = 'Only the request owner can modify this request'

    def has_permission(self, request, view):

        return CanCreateBloodRequest().has_permission(
            request,
            view
        )

    def has_object_permission(self, request, view, obj):

        return obj.requested_by_id == request.user.pk


# Blood Request Management Permission

class BloodRequestManagementPermission(BasePermission):

    message = 'You cannot manage this blood request'

    def has_permission(self, request, view):

        return bool(
            IsAdmin().has_permission(request, view)
            or CanCreateBloodRequest().has_permission(
                request,
                view
            )
        )

    def has_object_permission(self, request, view, obj):

        if IsAdmin().has_permission(request, view):

            return True

        if obj.requested_by_id == request.user.pk:

            return True

        return bool(
            IsVerifiedHospital().has_permission(
                request,
                view
            )
            and obj.hospital.user_id == request.user.pk
        )


from authentication.permissions import (
    IsVerifiedBloodBank
)


# General Smart Donor Search Permission

class SmartDonorSearchPermission(BasePermission):

    message = (
        'Only verified institutions and administrators '
        'can perform general donor searches'
    )

    def has_permission(self, request, view):

        if request.method not in SAFE_METHODS:

            return False

        return bool(

            IsAdmin().has_permission(
                request,
                view
            )

            or IsVerifiedHospital().has_permission(
                request,
                view
            )

            or IsVerifiedBloodBank().has_permission(
                request,
                view
            )

        )


# Request-specific Donor Matching Permission

class BloodRequestDonorMatchPermission(
    BloodRequestManagementPermission
):

    message = (
        'You cannot search donors for this request'
    )

    def has_permission(self, request, view):

        if request.method not in SAFE_METHODS:

            return False

        return super().has_permission(
            request,
            view
        )


# AI Donor Priority Permission

class AIDonorPriorityPermission(
    BloodRequestManagementPermission
):

    message = (
        'You are not permitted to generate '
        'AI donor coordination plans'
    )

    def has_permission(self, request, view):

        if request.method != 'POST':

            return False

        return super().has_permission(
            request,
            view
        )

# ==================================================
# NOTIFICATION PERMISSIONS
# ==================================================

class NotificationOwnerPermission(BasePermission):

    def has_permission(self, request, view):

        return bool(

            request.user

            and request.user.is_authenticated

            and request.user.is_active

        )

    def has_object_permission(
        self,
        request,
        view,
        obj
    ):

        return (

            obj.user_id == request.user.pk

        )
        
# ==================================================
# HOSPITAL PROFILE PERMISSION
# ==================================================

class HospitalProfilePermission(BasePermission):

    def has_permission(self, request, view):

        if not (
            request.user
            and request.user.is_authenticated
            and request.user.is_active
        ):
            return False

        if request.method in SAFE_METHODS:
            return True

        return IsHospital().has_permission(
            request,
            view
        )
        
# ==================================================
# BLOOD BANK PROFILE PERMISSION
# ==================================================

class BloodBankProfilePermission(BasePermission):

    def has_permission(self, request, view):

        if not (
            request.user
            and request.user.is_authenticated
            and request.user.is_active
        ):
            return False

        if request.method in SAFE_METHODS:
            return True

        return IsBloodBank().has_permission(
            request,
            view
        )
        
# ==================================================
# BLOOD INVENTORY MANAGEMENT PERMISSION
# ==================================================

class InventoryManagementPermission(BasePermission):

    def has_permission(self, request, view):

        if IsAdmin().has_permission(request, view):

            return request.method in SAFE_METHODS

        return CanManageInventory().has_permission(
            request,
            view
        )

    def has_object_permission(
        self,
        request,
        view,
        obj
    ):

        if IsAdmin().has_permission(request, view):

            return request.method in SAFE_METHODS

        if request.user.role == RoleChoices.HOSPITAL:

            return bool(

                obj.hospital_id

                and obj.hospital.user_id == request.user.pk

                and obj.hospital.active_status

            )

        if request.user.role == RoleChoices.BLOOD_BANK:

            return bool(

                obj.blood_bank_id

                and obj.blood_bank.user_id == request.user.pk

                and obj.blood_bank.active_status

            )

        return False
    
# ==================================================
# BLOOD STOCK SEARCH PERMISSION
# ==================================================

class BloodStockSearchPermission(BasePermission):

    def has_permission(self, request, view):

        return bool(

            request.user

            and request.user.is_authenticated

            and request.user.is_active

            and request.method in SAFE_METHODS

        )
        
# ==================================================
# DONATION MANAGEMENT PERMISSION
# ==================================================

class DonationManagementPermission(BasePermission):

    def has_permission(self, request, view):

        user = request.user

        if not (
            user
            and user.is_authenticated
            and user.is_active
        ):

            return False

        if IsAdmin().has_permission(request, view):

            return request.method in SAFE_METHODS

        if request.method in SAFE_METHODS:

            if user.role == RoleChoices.DONOR:

                return True

        return (

            IsVerifiedHospital().has_permission(
                request,
                view
            )

            or

            IsVerifiedBloodBank().has_permission(
                request,
                view
            )

        )

    def has_object_permission(
        self,
        request,
        view,
        obj
    ):

        if IsAdmin().has_permission(request, view):

            return request.method in SAFE_METHODS

        if request.user.role == RoleChoices.DONOR:

            return (

                request.method in SAFE_METHODS

                and obj.donor.user_id == request.user.pk

            )

        if request.user.role == RoleChoices.HOSPITAL:

            return bool(

                obj.hospital_id

                and obj.hospital.user_id == request.user.pk

                and obj.hospital.active_status

            )

        if request.user.role == RoleChoices.BLOOD_BANK:

            return bool(

                obj.blood_bank_id

                and obj.blood_bank.user_id == request.user.pk

                and obj.blood_bank.active_status

            )

        return False
    
    # ==================================================
# FULFILLMENT VERIFICATION PERMISSION
# ==================================================

class FulfillmentVerificationPermission(BasePermission):

    def has_permission(self, request, view):

        return IsVerifiedHospital().has_permission(
            request,
            view
        )

    def has_object_permission(
        self,
        request,
        view,
        obj
    ):

        return (

            obj.hospital.user_id == request.user.pk

            and obj.hospital.active_status

        )
        
        # ==================================================
# REPORT OWNER PERMISSION
# ==================================================

class ReportOwnerPermission(BasePermission):

    def has_permission(self, request, view):

        user = request.user

        return bool(

            user

            and user.is_authenticated

            and user.is_active

            and user.role in [

                RoleChoices.DONOR,

                RoleChoices.REQUESTER,

                RoleChoices.HOSPITAL,

                RoleChoices.BLOOD_BANK

            ]

        )

    def has_object_permission(
        self,
        request,
        view,
        obj
    ):

        return (

            obj.reported_by_id == request.user.pk

        )
        
        