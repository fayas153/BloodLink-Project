import logging

from django.conf import settings

from django.db import transaction

from django.utils import timezone

from authentication.models import RoleChoices

from bloodlink.utils import (
    send_html_email,
    find_matching_donors
)

from .models import (
    Notification,
    NotificationTypeChoices,
    DonorProfile,
    DonorResponse,
    BloodRequest,
    RequestStatusChoices
)


logger = logging.getLogger(__name__)

# ==================================================
# NOTIFICATION EMAIL DELIVERY
# ==================================================

def deliver_notification_email(
    notification_id,
    template,
    context
):

    try:

        notification = (

            Notification.objects

            .select_related('user', 'blood_request')

            .filter(
                pk=notification_id,
                active_status=True,
                user__is_active=True
            )

            .first()

        )

        if notification is None:
            return False

        if not notification.user.email:
            return False

        if notification.notification_type == (
            NotificationTypeChoices.BLOOD_REQUEST
        ):

            request = notification.blood_request

            if request is None:
                return False

            if not request.active_status:
                return False

            if request.required_date <= timezone.now():
                return False

            if request.status not in [
                RequestStatusChoices.PENDING,
                RequestStatusChoices.ACCEPTED
            ]:
                return False

            if not (
                request.hospital.active_status
                and request.hospital.user.is_active
                and request.hospital.user.is_verified
            ):
                return False

            donor_exists = DonorProfile.objects.filter(

                user=notification.user,

                user__role=RoleChoices.DONOR,

                user__is_verified=True,

                active_status=True,

                is_available=True,

                receive_emergency_emails=True,

                blood_group=request.blood_group

            ).exists()

            if not donor_exists:
                return False

        claimed = Notification.objects.filter(

            pk=notification_id,

            active_status=True,

            email_sent=False,

            email_attempted_at__isnull=True

        ).update(

            email_attempted_at=timezone.now(),

            updated_at=timezone.now()

        )

        if claimed == 0:
            return False

        sent = send_html_email(

            recipient=notification.user.email,

            subject=notification.title,

            context=context,

            template=template

        )

        if sent:

            Notification.objects.filter(

                pk=notification_id

            ).update(

                email_sent=True,

                updated_at=timezone.now()

            )

        return sent

    except Exception as exc:

        logger.warning(

            'Notification email processing failed: %s',

            type(exc).__name__

        )

        return False
    
    # ==================================================
# CREATE NOTIFICATION
# ==================================================

def create_notification(

    user,

    title,

    message,

    notification_type,

    event_key,

    blood_request=None,

    email_template=None,

    email_context=None

):

    if not user.is_active:
        return None, False

    if not event_key:
        raise ValueError(
            'A notification event key is required.'
        )

    notification, created = (

        Notification.objects.get_or_create(

            event_key=event_key,

            defaults={

                'user': user,

                'blood_request': blood_request,

                'title': title,

                'message': message,

                'notification_type': notification_type

            }

        )

    )

    if (

        created

        and email_template

        and user.email

    ):

        context = dict(
            email_context or {}
        )

        context['frontend_url'] = (
            settings.BLOODLINK_FRONTEND_URL
        )

        transaction.on_commit(

            lambda: deliver_notification_email(

                notification.pk,

                email_template,

                context

            ),

            robust=True

        )

    return notification, created

# ==================================================
# EMERGENCY DONOR ALERTS
# ==================================================

def notify_emergency_donors(blood_request):

    if blood_request.urgency != 'Emergency':
        return 0

    if not blood_request.active_status:
        return 0

    if blood_request.required_date <= timezone.now():
        return 0

    if blood_request.status not in [

        RequestStatusChoices.PENDING,

        RequestStatusChoices.ACCEPTED

    ]:

        return 0

    hospital = blood_request.hospital

    if not (

        hospital.active_status

        and hospital.user.is_active

        and hospital.user.is_verified

    ):

        return 0

    if (

        hospital.latitude is None

        or hospital.longitude is None

    ):

        return 0

    matches = find_matching_donors(

        blood_group=blood_request.blood_group,

        latitude=hospital.latitude,

        longitude=hospital.longitude,

        radius=min(
            max(settings.DONOR_ALERT_RADIUS_KM, 1),
            50
        ),

        limit=min(
            max(settings.DONOR_ALERT_LIMIT, 1),
            50
        )

    )

    donor_uuids = [

        item['uuid']

        for item in matches

    ]

    donors = (

        DonorProfile.objects

        .filter(

            uuid__in=donor_uuids,

            active_status=True,

            is_available=True,

            blood_group=blood_request.blood_group,

            user__is_active=True,

            user__is_verified=True,

            user__role=RoleChoices.DONOR

        )

        .select_related('user')

    )

    count = 0

    for donor in donors:

        title = 'Emergency Blood Donation Alert'

        message = (

            f'An emergency {blood_request.blood_group} '

            f'blood request is available at '

            f'{hospital.name}. '

            'Review the request if you are willing to help.'

        )

        event_key = (

            f'emergency:{blood_request.uuid}:'

            f'{donor.user_id}'

        )

        _, created = create_notification(

            user=donor.user,

            title=title,

            message=message,

            notification_type=(
                NotificationTypeChoices.BLOOD_REQUEST
            ),

            event_key=event_key,

            blood_request=blood_request,

            email_template=(

                'emails/emergency_alert.html'

                if donor.receive_emergency_emails

                else None

            ),

            email_context={

                'blood_group': blood_request.blood_group,

                'blood_component': (
                    blood_request.blood_component
                ),

                'hospital_name': hospital.name,

                'required_date': (
                    blood_request.required_date
                ),

                'urgency': blood_request.urgency

            }

        )

        if created:
            count += 1

    return count

# ==================================================
# DONOR RESPONSE NOTIFICATIONS
# ==================================================

def notify_donor_response(donor_response):

    blood_request = donor_response.blood_request

    if not donor_response.active_status:
        return 0

    if not blood_request.active_status:
        return 0

    recipients = {

        blood_request.requested_by_id:
            blood_request.requested_by,

        blood_request.hospital.user_id:
            blood_request.hospital.user

    }

    count = 0

    for user in recipients.values():

        if user.role == RoleChoices.HOSPITAL:

            if not (
                user.is_verified
                and blood_request.hospital.active_status
            ):
                continue

        event_key = (

            f'response:{donor_response.uuid}:'

            f'{donor_response.status}:'

            f'{donor_response.responded_at.isoformat()}:'

            f'{user.pk}'

        )

        _, created = create_notification(

            user=user,

            title='Blood Request Response',

            message=(

                'A donor has updated their response '

                f'to your {blood_request.blood_group} '

                'blood request.'

            ),

            notification_type=(
                NotificationTypeChoices.DONOR_RESPONSE
            ),

            event_key=event_key,

            blood_request=blood_request,

            email_template='emails/donor_response.html',

            email_context={

                'blood_group': blood_request.blood_group,

                'hospital_name': (
                    blood_request.hospital.name
                ),

                'response_status': donor_response.status

            }

        )

        if created:
            count += 1

    return count

# ==================================================
# REQUEST STATUS NOTIFICATIONS
# ==================================================

def notify_request_status(tracking):

    blood_request = tracking.blood_request

    recipients = {

        blood_request.requested_by_id:
            blood_request.requested_by,

        blood_request.hospital.user_id:
            blood_request.hospital.user

    }

    responses = (

        DonorResponse.objects

        .filter(

            blood_request=blood_request,

            active_status=True,

            status='Accepted',

            donor__active_status=True,

            donor__user__is_active=True,

            donor__user__is_verified=True

        )

        .select_related('donor__user')

    )

    for response in responses:

        recipients[response.donor.user_id] = (
            response.donor.user
        )

    count = 0

    for user in recipients.values():

        if user.pk == tracking.updated_by_id:
            continue

        if user.role == RoleChoices.HOSPITAL:

            if not (
                user.is_verified
                and blood_request.hospital.active_status
            ):
                continue

        event_key = (

            f'status:{tracking.uuid}:{user.pk}'

        )

        _, created = create_notification(

            user=user,

            title='Blood Request Status Update',

            message=(

                'A blood request associated with your '

                'account has changed from '

                f'{tracking.previous_status} to '

                f'{tracking.new_status}.'

            ),

            notification_type=(
                NotificationTypeChoices.STATUS_UPDATE
            ),

            event_key=event_key,

            blood_request=blood_request,

            email_template='emails/request_status.html',

            email_context={

                'blood_group': blood_request.blood_group,

                'hospital_name': (
                    blood_request.hospital.name
                ),

                'previous_status': tracking.previous_status,

                'new_status': tracking.new_status

            }

        )

        if created:
            count += 1

    return count