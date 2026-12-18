from django.db import transaction

from django.db.models import Sum

from django.utils import timezone

from django.core.exceptions import (
    ValidationError as DjangoValidationError
)

from rest_framework.exceptions import (
    ValidationError,
    PermissionDenied,
    NotFound
)

from authentication.models import RoleChoices

from .models import (

    Hospital,
    BloodBank,
    DonorProfile,
    DonorResponse,
    BloodRequest,
    Donation,
    RequestTracking,
    BloodRequestFulfillment,
    DonationStatusChoices,
    RequestStatusChoices,
    ResponseStatusChoices

)

from .services import notify_request_status

# ==================================================
# GET VERIFIED INSTITUTION
# ==================================================

def get_verified_institution(user):

    if not (
        user.is_active
        and user.is_verified
    ):

        raise PermissionDenied(
            'A verified institution is required.'
        )

    hospital = None

    blood_bank = None

    if user.role == RoleChoices.HOSPITAL:

        hospital = Hospital.objects.filter(

            user=user,

            active_status=True

        ).first()

        if hospital is None:

            raise ValidationError(
                'An active hospital profile is required.'
            )

    elif user.role == RoleChoices.BLOOD_BANK:

        blood_bank = BloodBank.objects.filter(

            user=user,

            active_status=True

        ).first()

        if blood_bank is None:

            raise ValidationError(
                'An active blood bank profile is required.'
            )

    else:

        raise PermissionDenied(
            'Only institutions can manage donations.'
        )

    return hospital, blood_bank

# ==================================================
# VALIDATE AND SAVE MODEL
# ==================================================

def validate_and_save(instance):

    try:

        instance.full_clean()

    except DjangoValidationError as exc:

        if hasattr(exc, 'message_dict'):

            raise ValidationError(exc.message_dict)

        raise ValidationError(exc.messages)

    instance.save()

    return instance

# ==================================================
# SCHEDULE DONATION
# ==================================================

@transaction.atomic
def schedule_donation(user, data):

    hospital, blood_bank = get_verified_institution(
        user
    )

    blood_request = None

    request_uuid = data.get(
        'blood_request_uuid'
    )

    if request_uuid:

        blood_request = BloodRequest.objects.select_for_update().filter(

            uuid=request_uuid,

            active_status=True

        ).first()

        if blood_request is None:

            raise NotFound(
                'Blood request not found.'
            )

        if hospital:

            authorized = (
                blood_request.hospital_id == hospital.pk
            )

        else:

            authorized = (
                blood_request.requested_by_id == user.pk
            )

        if not authorized:

            raise NotFound(
                'Blood request not found.'
            )

        if blood_request.status not in [

            RequestStatusChoices.ACCEPTED,

            RequestStatusChoices.IN_PROGRESS

        ]:

            raise ValidationError(
                'Request must be accepted or in progress.'
            )

        if blood_request.required_date <= timezone.now():

            raise ValidationError(
                'The blood request deadline has passed.'
            )

        if not (

            blood_request.hospital.active_status

            and blood_request.hospital.user.is_active

            and blood_request.hospital.user.is_verified

        ):

            raise ValidationError(
                'The receiving hospital is unavailable.'
            )

    donor = DonorProfile.objects.select_for_update().filter(

        uuid=data['donor_uuid'],

        active_status=True,

        user__is_active=True,

        user__is_verified=True,

        user__role=RoleChoices.DONOR

    ).first()

    if donor is None:

        raise NotFound(
            'Donor not found.'
        )

    if not donor.is_available:

        raise ValidationError(
            'Donor is not currently available.'
        )

    if blood_request:

        if donor.blood_group != blood_request.blood_group:

            raise ValidationError(
                'Donor blood group does not match the request.'
            )

        if data['blood_component'] != blood_request.blood_component:

            raise ValidationError(
                'Blood component does not match the request.'
            )

        accepted = DonorResponse.objects.filter(

            donor=donor,

            blood_request=blood_request,

            status=ResponseStatusChoices.ACCEPTED,

            active_status=True

        ).exists()

        if not accepted:

            raise ValidationError(
                'An accepted donor response is required.'
            )

        if data['donation_date'] > timezone.localtime(
            blood_request.required_date
        ).date():

            raise ValidationError(
                'Donation date exceeds the request deadline.'
            )

    existing = Donation.objects.filter(

        donor=donor,

        active_status=True,

        status=DonationStatusChoices.SCHEDULED

    ).exists()

    if existing:

        raise ValidationError(
            'Donor already has an active scheduled donation.'
        )

    donation = Donation(

        donor=donor,

        blood_request=blood_request,

        hospital=hospital,

        blood_bank=blood_bank,

        blood_group=donor.blood_group,

        blood_component=data['blood_component'],

        units_donated=data['units_donated'],

        donation_date=data['donation_date'],

        status=DonationStatusChoices.SCHEDULED,

        remarks=data.get('remarks', '')

    )

    return validate_and_save(donation)

# ==================================================
# LOCK AND VALIDATE DONATION OWNERSHIP
# ==================================================

def get_locked_owned_donation(user, donation_uuid):

    hospital, blood_bank = get_verified_institution(
        user
    )

    donation = Donation.objects.select_for_update().filter(

        uuid=donation_uuid,

        active_status=True,

        hospital=hospital,

        blood_bank=blood_bank

    ).first()

    if donation is None:

        raise NotFound(
            'Donation not found.'
        )

    return donation

# ==================================================
# COMPLETE DONATION
# ==================================================

@transaction.atomic
def complete_donation(user, donation_uuid, data):

    donation = get_locked_owned_donation(
        user,
        donation_uuid
    )

    if donation.status != DonationStatusChoices.SCHEDULED:

        raise ValidationError(
            'Only scheduled donations can be completed.'
        )

    if not data['medical_screening_confirmed']:

        raise ValidationError(
            'Medical screening confirmation is required.'
        )

    if data['donation_date'] > timezone.localdate():

        raise ValidationError(
            'Donation date cannot be in the future.'
        )

    donor = DonorProfile.objects.select_for_update().get(
        pk=donation.donor_id
    )

    donation.status = DonationStatusChoices.COMPLETED

    donation.donation_date = data['donation_date']

    donation.units_donated = data['units_donated']

    donation.verified_by = user

    donation.verified_at = timezone.now()

    if data.get('remarks'):

        donation.remarks = data['remarks']

    validate_and_save(donation)

    if (

        donor.last_donation_date is None

        or donation.donation_date > donor.last_donation_date

    ):

        donor.last_donation_date = donation.donation_date

    donor.is_available = False

    donor.save(

        update_fields=[

            'last_donation_date',

            'is_available',

            'updated_at'

        ]

    )

    return donation

# ==================================================
# CANCEL DONATION
# ==================================================

@transaction.atomic
def cancel_donation(user, donation_uuid, data):

    donation = get_locked_owned_donation(

        user,

        donation_uuid

    )

    if donation.status != DonationStatusChoices.SCHEDULED:

        raise ValidationError(
            'Only scheduled donations can be cancelled.'
        )

    donation.status = DonationStatusChoices.CANCELLED

    donation.remarks = data['remarks']

    donation.save(

        update_fields=[

            'status',

            'remarks',

            'updated_at'

        ]

    )

    return donation

# ==================================================
# CALCULATE VERIFIED FULFILLMENT
# ==================================================

def get_fulfilled_units(blood_request):

    return BloodRequestFulfillment.objects.filter(

        blood_request=blood_request,

        active_status=True

    ).aggregate(

        total=Sum('units_fulfilled')

    )['total'] or 0
    
    # ==================================================
# VERIFY REQUEST FULFILLMENT
# ==================================================

@transaction.atomic
def record_request_fulfillment(
    user,
    request_uuid,
    data
):

    hospital, blood_bank = get_verified_institution(
        user
    )

    if hospital is None:

        raise PermissionDenied(
            'Only the receiving hospital can verify fulfillment.'
        )

    blood_request = BloodRequest.objects.select_for_update().filter(

        uuid=request_uuid,

        hospital=hospital,

        active_status=True

    ).first()

    if blood_request is None:

        raise NotFound(
            'Blood request not found.'
        )

    if blood_request.status != RequestStatusChoices.IN_PROGRESS:

        raise ValidationError(
            'Request must be in progress.'
        )

    donation = Donation.objects.select_for_update().filter(

        uuid=data['donation_uuid'],

        blood_request=blood_request,

        active_status=True,

        status=DonationStatusChoices.COMPLETED,

        verified_by__isnull=False,

        verified_at__isnull=False

    ).first()

    if donation is None:

        raise ValidationError(
            'A completed verified donation for this request is required.'
        )

    if (

        donation.blood_group != blood_request.blood_group

        or donation.blood_component != blood_request.blood_component

    ):

        raise ValidationError(
            'Donation does not match the request.'
        )

    if not data['blood_release_confirmed']:

        raise ValidationError(
            'Blood release confirmation is required.'
        )

    if BloodRequestFulfillment.objects.filter(

        blood_request=blood_request,

        donation=donation

    ).exists():

        raise ValidationError(
            'This donation already has a fulfillment record.'
        )

    units = data['units_fulfilled']

    if units > donation.units_donated:

        raise ValidationError(
            'Fulfilled units exceed donated units.'
        )

    fulfilled_units = get_fulfilled_units(
        blood_request
    )

    if fulfilled_units + units > blood_request.units_required:

        raise ValidationError(
            'Fulfilled units exceed remaining request units.'
        )

    fulfillment = BloodRequestFulfillment(

        blood_request=blood_request,

        donation=donation,

        units_fulfilled=units,

        verified_by=user,

        verified_at=timezone.now(),

        remarks=data.get('remarks', '')

    )

    validate_and_save(fulfillment)

    total = fulfilled_units + units

    if total == blood_request.units_required:

        previous_status = blood_request.status

        blood_request.status = RequestStatusChoices.COMPLETED

        blood_request.save(

            update_fields=[

                'status',

                'updated_at'

            ]

        )

        tracking = RequestTracking.objects.create(

            blood_request=blood_request,

            updated_by=user,

            previous_status=previous_status,

            new_status=RequestStatusChoices.COMPLETED,

            remarks='Required blood units verified as fulfilled.'

        )

        transaction.on_commit(

            lambda: notify_request_status(tracking),

            robust=True

        )

    return fulfillment

