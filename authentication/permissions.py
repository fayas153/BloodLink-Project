from rest_framework.permissions import BasePermission

from .models import RoleChoices


# Admin Permission

class IsAdmin(BasePermission):

    message = 'Administrator access is required'

    def has_permission(self, request, view):

        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_active
            and request.user.role == RoleChoices.ADMIN
            and request.user.is_staff
        )


# Donor Permission

class IsDonor(BasePermission):

    message = 'Only donors can perform this operation'

    def has_permission(self, request, view):

        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_active
            and request.user.role == RoleChoices.DONOR
        )


# Requester Permission

class IsRequester(BasePermission):

    message = 'Only requesters can perform this operation'

    def has_permission(self, request, view):

        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_active
            and request.user.role == RoleChoices.REQUESTER
        )


# Hospital Permission

class IsHospital(BasePermission):

    message = 'Only hospitals can perform this operation'

    def has_permission(self, request, view):

        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_active
            and request.user.role == RoleChoices.HOSPITAL
        )


# Blood Bank Permission

class IsBloodBank(BasePermission):

    message = 'Only blood banks can perform this operation'

    def has_permission(self, request, view):

        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_active
            and request.user.role == RoleChoices.BLOOD_BANK
        )


# Verified Donor Permission

class IsVerifiedDonor(IsDonor):

    message = 'Donor account verification is required'

    def has_permission(self, request, view):

        return bool(
            super().has_permission(request, view)
            and request.user.is_verified
        )


# Verified Hospital Permission

class IsVerifiedHospital(IsHospital):

    message = 'Hospital account verification is required'

    def has_permission(self, request, view):

        return bool(
            super().has_permission(request, view)
            and request.user.is_verified
        )


# Verified Blood Bank Permission

class IsVerifiedBloodBank(IsBloodBank):

    message = 'Blood bank account verification is required'

    def has_permission(self, request, view):

        return bool(
            super().has_permission(request, view)
            and request.user.is_verified
        )


# Blood Request Creation Permission

class CanCreateBloodRequest(BasePermission):

    message = 'You are not permitted to create blood requests'

    def has_permission(self, request, view):

        return bool(
            IsRequester().has_permission(request, view)
            or IsVerifiedHospital().has_permission(request, view)
            or IsVerifiedBloodBank().has_permission(request, view)
        )


# Blood Inventory Management Permission

class CanManageInventory(BasePermission):

    message = 'Verified hospital or blood bank access is required'

    def has_permission(self, request, view):

        return bool(
            IsVerifiedHospital().has_permission(request, view)
            or IsVerifiedBloodBank().has_permission(request, view)
        )


# Object Ownership Permission

class IsOwnerOrAdmin(BasePermission):

    message = 'You do not have permission to access this record'

    def has_permission(self, request, view):

        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_active
        )

    def has_object_permission(self, request, view, obj):

        if IsAdmin().has_permission(request, view):

            return True

        return getattr(obj, 'user_id', None) == request.user.pk
