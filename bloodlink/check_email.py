from django.conf import settings

from django.core.mail import send_mail

from django.core.validators import validate_email

from django.core.exceptions import ValidationError

from django.core.management.base import (
    BaseCommand,
    CommandError
)


class Command(BaseCommand):

    help = 'Send a fictional BloodLink email verification message.'

    def add_arguments(self, parser):

        parser.add_argument(
            '--to',
            required=True,
            help='Email address controlled by the developer.'
        )

    def handle(self, *args, **options):

        recipient = options['to']

        try:

            validate_email(recipient)

        except ValidationError:

            raise CommandError(
                'Invalid recipient email address.'
            )

        if settings.EMAIL_BACKEND != (
            'django.core.mail.backends.smtp.EmailBackend'
        ):

            raise CommandError(
                'SMTP backend is not enabled. '
                'Console email output does not verify SMTP.'
            )

        try:

            sent_count = send_mail(

                subject='BloodLink Email Verification',

                message=(
                    'BloodLink SMTP verification completed.\n\n'
                    'This is an academic application test. '
                    'No real patient or donor data is included.'
                ),

                from_email=settings.DEFAULT_FROM_EMAIL,

                recipient_list=[recipient],

                fail_silently=False

            )

        except Exception as error:

            raise CommandError(

                'SMTP verification failed. '
                f'Error type: {type(error).__name__}'

            ) from None

        if sent_count != 1:

            raise CommandError(
                'Email backend did not confirm sending.'
            )

        self.stdout.write(

            self.style.SUCCESS(
                'Test email accepted by the SMTP backend.'
            )

        )