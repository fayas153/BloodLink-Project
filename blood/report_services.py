from django.db import transaction

from django.utils import timezone

from rest_framework.exceptions import (
    ValidationError,
    NotFound,
    PermissionDenied
)

from authentication.models import (
    Profile,
    RoleChoices,
    AuditActionChoices
)

from authentication.audit import (
    create_admin_audit
)

from .models import (
    Report,
    BloodRequest,
    DonorResponse,
    ReportStatusChoices,
    NotificationTypeChoices
)

from .services import create_notification


# ==================================================
# REQUEST PARTICIPANTS HELPER
# ==================================================

def get_request_participants(blood_request):

    participants = {
        blood_request.requested_by_id
    }

    if blood_request.hospital_id:

        participants.add(
            blood_request.hospital.user_id
        )

    donor_user_ids = DonorResponse.objects.filter(
        blood_request=blood_request,
        active_status=True
    ).values_list(
        'donor__user_id',
        flat=True
    )

    participants.update(donor_user_ids)

    return participants


# ==================================================
# SUBMIT USER REPORT
# ==================================================

@transaction.atomic
def submit_report(user, data):

    blood_request = None

    reported_user = None

    request_uuid = data.get(
        'blood_request_uuid'
    )

    reported_user_id = data.get(
        'reported_user_id'
    )

    participants = set()

    if request_uuid:

        blood_request = BloodRequest.objects.filter(
            uuid=request_uuid
        ).select_related(
            'hospital'
        ).first()

        if blood_request is None:

            raise NotFound(
                'Blood request not found.'
            )

        participants = get_request_participants(
            blood_request
        )

        if user.pk not in participants:

            raise NotFound(
                'Blood request not found.'
            )

    if reported_user_id:

        if reported_user_id == user.pk:

            raise ValidationError(
                'You cannot report your own account.'
            )

        if not blood_request:

            raise ValidationError(
                'A related blood request is required '
                'when reporting another account.'
            )

        if reported_user_id not in participants:

            raise NotFound(
                'Reported account not found.'
            )

        reported_user = Profile.objects.filter(
            pk=reported_user_id,
            is_staff=False,
            is_superuser=False
        ).exclude(
            role=RoleChoices.ADMIN
        ).first()

        if reported_user is None:

            raise NotFound(
                'Reported account not found.'
            )

    report = Report.objects.create(
        reported_by=user,
        reported_user=reported_user,
        blood_request=blood_request,
        title=data['title'],
        description=data['description'],
        status=ReportStatusChoices.PENDING
    )

    return report


# ==================================================
# REPORT STATUS TRANSITIONS
# ==================================================

ALLOWED_REPORT_TRANSITIONS = {

    ReportStatusChoices.PENDING: [
        ReportStatusChoices.UNDER_REVIEW
    ],

    ReportStatusChoices.UNDER_REVIEW: [
        ReportStatusChoices.RESOLVED,
        ReportStatusChoices.REJECTED
    ],

    ReportStatusChoices.RESOLVED: [],

    ReportStatusChoices.REJECTED: []

}


# ==================================================
# ADMINISTRATIVE REPORT REVIEW
# ==================================================

@transaction.atomic
def review_report(admin_user, report_uuid, data):

    if not (
        admin_user.is_active
        and admin_user.is_staff
        and admin_user.role == RoleChoices.ADMIN
    ):

        raise PermissionDenied(
            'Administrator access required.'
        )

    report = Report.objects.select_for_update().filter(
        uuid=report_uuid,
        active_status=True
    ).first()

    if report is None:

        raise NotFound(
            'Report not found.'
        )

    previous_status = report.status

    new_status = data['status']

    allowed = ALLOWED_REPORT_TRANSITIONS.get(
        previous_status,
        []
    )

    if new_status not in allowed:

        raise ValidationError({
            'status': (
                f'Cannot change report from '
                f'{previous_status} to {new_status}.'
            )
        })

    report.status = new_status

    report.admin_remarks = data['admin_remarks']

    report.reviewed_by = admin_user

    report.reviewed_at = timezone.now()

    report.save(
        update_fields=[
            'status',
            'admin_remarks',
            'reviewed_by',
            'reviewed_at',
            'updated_at'
        ]
    )

    # Record report review in the admin audit log

    create_admin_audit(
        actor=admin_user,
        action=AuditActionChoices.REPORT_REVIEW,
        target_type='Report',
        target_identifier=report.uuid,
        previous_value={
            'status': previous_status
        },
        new_value={
            'status': new_status
        }
    )

    # Notify the user who submitted the report

    create_notification(
        user=report.reported_by,
        title='Report status updated',
        message=(
            f'Your submitted report is now '
            f'{new_status}.'
        ),
        notification_type=NotificationTypeChoices.GENERAL,
        event_key=(
            f'report:{report.uuid}:{new_status}'
        )
    )

    return report
