import os

from datetime import date
from decimal import Decimal

from django.conf import settings
from django.core.management.base import (
    BaseCommand,
    CommandError
)
from django.db import connection, transaction

from authentication.models import Profile, RoleChoices

from blood.models import (
    DonorProfile,
    Hospital,
    BloodBank
)


class Command(BaseCommand):

    help = 'Create fictional BloodLink E2E accounts.'


    @transaction.atomic
    def handle(self, *args, **options):

        if not getattr(
            settings,
            'BLOODLINK_E2E',
            False
        ):

            raise CommandError(
                'E2E settings are required.'
            )

        if (
            connection.settings_dict['NAME']
            != 'bloodlink_e2e_db'
        ):

            raise CommandError(
                'Unsafe database selection.'
            )

        password = os.getenv(
            'BLOODLINK_TEST_PASSWORD'
        )

        if not password:

            raise CommandError(

                'Set BLOODLINK_TEST_PASSWORD first.'

            )

        definitions = [

            ('e2e_admin', RoleChoices.ADMIN),

            ('e2e_donor', RoleChoices.DONOR),

            ('e2e_requester', RoleChoices.REQUESTER),

            ('e2e_hospital', RoleChoices.HOSPITAL),

            ('e2e_bank', RoleChoices.BLOOD_BANK),

            ('e2e_unverified', RoleChoices.DONOR)

        ]

        users = {}

        for username, role in definitions:

            user, created = Profile.objects.get_or_create(

                username=username,

                defaults={

                    'email': (
                        f'{username}@example.test'
                    )

                }

            )

            user.role = role

            user.first_name = 'E2E'

            user.last_name = username

            user.city = 'Test City'

            user.district = 'Test District'

            user.state = 'Kerala'

            user.is_active = True

            user.is_verified = (
                username != 'e2e_unverified'
            )

            user.is_staff = (
                role == RoleChoices.ADMIN
            )

            user.is_superuser = (
                role == RoleChoices.ADMIN
            )

            user.set_password(password)

            user.save()

            users[username] = user


        donor, _ = DonorProfile.objects.update_or_create(

            user=users['e2e_donor'],

            defaults={

                'blood_group': 'A+',

                'date_of_birth': date(2000, 5, 15),

                'weight': Decimal('65.00'),

                'is_available': True,

                'latitude': Decimal('8.524100'),

                'longitude': Decimal('76.936600'),

                'active_status': True

            }

        )

        hospital, _ = Hospital.objects.update_or_create(

            user=users['e2e_hospital'],

            defaults={

                'name': 'E2E Fictional Hospital',

                'registration_number': 'E2E-HOSP-001',

                'contact_person': 'E2E Contact',

                'emergency_contact': '9000000001',

                'latitude': Decimal('8.525000'),

                'longitude': Decimal('76.937000'),

                'active_status': True

            }

        )

        bank, _ = BloodBank.objects.update_or_create(

            user=users['e2e_bank'],

            defaults={

                'name': 'E2E Fictional Blood Bank',

                'license_number': 'E2E-BANK-001',

                'contact_person': 'E2E Contact',

                'emergency_contact': '9000000002',

                'latitude': Decimal('8.526000'),

                'longitude': Decimal('76.938000'),

                'active_status': True

            }

        )

        self.stdout.write(

            self.style.SUCCESS(

                'E2E accounts created successfully.'

            )

        )

        self.stdout.write(

            f'Donor UUID: {donor.uuid}'

        )

        self.stdout.write(

            f'Hospital UUID: {hospital.uuid}'

        )

        self.stdout.write(

            f'Blood bank UUID: {bank.uuid}'

        )