from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from blood.models import (
    BloodRequest,
    RequestTracking,
    RequestStatusChoices
)


class Command(BaseCommand):

    help = (
        'Expire overdue pending blood requests safely.'
    )

    def add_arguments(self, parser):

        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Preview overdue requests without updating them.'
        )

    def handle(self, *args, **options):

        current_time = timezone.now()

        overdue_requests = BloodRequest.objects.filter(

            active_status=True,

            status=RequestStatusChoices.PENDING,

            required_date__lte=current_time

        )

        if options['dry_run']:

            count = overdue_requests.count()

            self.stdout.write(

                self.style.WARNING(
                    f'{count} pending request(s) would expire.'
                )

            )

            return

        expired_count = 0

        with transaction.atomic():

            requests = overdue_requests.select_for_update().order_by(
                'pk'
            )

            for blood_request in requests:

                previous_status = blood_request.status

                blood_request.status = (
                    RequestStatusChoices.EXPIRED
                )

                blood_request.save(
                    update_fields=[
                        'status',
                        'updated_at'
                    ]
                )

                RequestTracking.objects.create(

                    blood_request=blood_request,

                    updated_by=blood_request.requested_by,

                    previous_status=previous_status,

                    new_status=RequestStatusChoices.EXPIRED,

                    remarks=(
                        'Automatically expired by the system '
                        'because the required date has passed. '
                        'The requester is recorded as the associated '
                        'account, not the initiating actor.'
                    )

                )

                expired_count += 1

        self.stdout.write(

            self.style.SUCCESS(
                f'{expired_count} blood request(s) expired.'
            )

        )