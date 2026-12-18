from datetime import date, timedelta

from unittest.mock import patch

from django.utils import timezone

from django.urls import reverse

from rest_framework.test import APITestCase

from rest_framework_simplejwt.tokens import RefreshToken

from authentication.models import (

    Profile,

    RoleChoices,

    AdminAuditLog,

    AuditActionChoices

)

from .models import (

    DonorProfile,

    Hospital,

    BloodBank,

    BloodRequest,

    BloodInventory,

    Donation,

    Report,

    Notification

)

from datetime import timedelta

from django.urls import reverse

from django.utils import timezone

from rest_framework.test import APITestCase

from rest_framework_simplejwt.tokens import RefreshToken

from authentication.models import Profile, RoleChoices

from datetime import date, timedelta

from django.utils import timezone

from django.urls import reverse

from rest_framework.test import APITestCase

from rest_framework_simplejwt.tokens import RefreshToken

from authentication.models import Profile, RoleChoices

from .models import (

    Hospital,
    BloodBank,
    DonorProfile,
    DonorResponse,
    BloodRequest,
    Donation,
    RequestTracking,
    BloodRequestFulfillment

)

from blood.models import (

    Hospital,

    BloodBank,

    BloodInventory

)
import json

from decimal import Decimal
from datetime import date, timedelta
from types import SimpleNamespace
from unittest.mock import patch, MagicMock


# Django imports
from django.utils import timezone
from django.urls import reverse
from django.core import mail
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import (
    TestCase,
    SimpleTestCase,
    override_settings,
)


# Django REST Framework imports
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken


# Authentication imports
from authentication.models import Profile, RoleChoices


# Utility imports
from bloodlink.utils import (
    calculate_distance,
    find_matching_donors,
    PrioritizedDonor,
    DonorPriorityPlan,
    prepare_ai_candidates,
    generate_fallback_plan,
    generate_donor_priority,
    send_html_email,
)


# Model imports
from .models import (
    DonorProfile,
    Hospital,
    BloodBank,
    BloodRequest,
    DonorResponse,
    Donation,
    BloodInventory,
    Notification,
    RequestTracking,
    Report,
    BloodGroupChoices,
    BloodComponentChoices,
    DonationStatusChoices,
    RequestStatusChoices,
)


# Serializer imports
from .serializers import (
    DonorProfileSerializer,
    DonorSummarySerializer,
    HospitalSerializer,
    BloodBankSerializer,
    BloodRequestSerializer,
    BloodRequestSummarySerializer,
    DonorResponseSerializer,
    DonationSerializer,
    DonationCreateSerializer,
    BloodInventorySerializer,
    NotificationSerializer,
    NotificationReadSerializer,
    RequestTrackingSerializer,
    ReportSerializer,
    AdminReportSerializer,
)


# Service imports
from .services import (
    create_notification,
    deliver_notification_email,
    notify_emergency_donors,
    notify_donor_response,
    notify_request_status,
)

from authentication.session_services import issue_session_tokens


class BloodModelTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.donor_user = Profile.objects.create_user(
            username='modeldonor',
            role=RoleChoices.DONOR
        )

        cls.requester_user = Profile.objects.create_user(
            username='modelrequester',
            role=RoleChoices.REQUESTER
        )

        cls.hospital_user = Profile.objects.create_user(
            username='modelhospital',
            role=RoleChoices.HOSPITAL,
            is_verified=True
        )

        cls.bloodbank_user = Profile.objects.create_user(
            username='modelbloodbank',
            role=RoleChoices.BLOOD_BANK
        )

        cls.donor = DonorProfile.objects.create(
            user=cls.donor_user,
            blood_group=BloodGroupChoices.O_POSITIVE,
            date_of_birth=date(2000, 5, 15),
            weight=65,
            is_available=True
        )

        cls.hospital = Hospital.objects.create(
            user=cls.hospital_user,
            name='Test Hospital',
            registration_number='TEST-HOSP-001',
            contact_person='Test Coordinator',
            emergency_contact='9000000001'
        )

        cls.bloodbank = BloodBank.objects.create(
            user=cls.bloodbank_user,
            name='Test Blood Bank',
            license_number='TEST-BB-001',
            contact_person='Test Coordinator',
            emergency_contact='9000000002'
        )

        cls.blood_request = BloodRequest.objects.create(
            requested_by=cls.requester_user,
            hospital=cls.hospital,
            patient_name='Test Patient',
            blood_group=BloodGroupChoices.O_POSITIVE,
            units_required=2,
            required_date=(
                timezone.now() + timedelta(days=1)
            ),
            contact_number='9000000003'
        )

    def test_base_class_fields(self):

        self.assertIsNotNone(self.donor.uuid)

        self.assertIsNotNone(self.donor.created_at)

        self.assertIsNotNone(self.donor.updated_at)

        self.assertTrue(self.donor.active_status)

    def test_donor_profile_relationship(self):

        self.assertEqual(
            self.donor_user.donor_profile,
            self.donor
        )

    def test_duplicate_donor_profile(self):

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                DonorProfile.objects.create(
                    user=self.donor_user,
                    blood_group='A+',
                    date_of_birth=date(2000, 1, 1),
                    weight=60
                )

    def test_invalid_donor_role(self):

        donor = DonorProfile(
            user=self.requester_user,
            blood_group='O+',
            date_of_birth=date(2000, 1, 1),
            weight=65
        )

        with self.assertRaises(ValidationError):

            donor.full_clean()

    def test_future_birth_date(self):

        self.donor.date_of_birth = (
            timezone.localdate() + timedelta(days=1)
        )

        with self.assertRaises(ValidationError):

            self.donor.full_clean()

    def test_hospital_relationship(self):

        self.assertEqual(
            self.hospital_user.hospital_profile,
            self.hospital
        )

    def test_blood_bank_relationship(self):

        self.assertEqual(
            self.bloodbank_user.blood_bank_profile,
            self.bloodbank
        )

    def test_blood_request_creation(self):

        self.assertEqual(
            self.blood_request.status,
            RequestStatusChoices.PENDING
        )

        self.assertEqual(
            self.blood_request.units_required,
            2
        )

    def test_invalid_request_units(self):

        self.blood_request.units_required = 0

        with self.assertRaises(ValidationError):

            self.blood_request.full_clean()

    def test_duplicate_donor_response(self):

        DonorResponse.objects.create(
            blood_request=self.blood_request,
            donor=self.donor
        )

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                DonorResponse.objects.create(
                    blood_request=self.blood_request,
                    donor=self.donor
                )

    def test_donation_requires_one_institution(self):

        donation = Donation(
            donor=self.donor,
            hospital=self.hospital,
            blood_bank=self.bloodbank,
            blood_group='O+',
            donation_date=timezone.localdate()
        )

        with self.assertRaises(ValidationError):

            donation.full_clean()

    def test_completed_donation_requires_verification(self):

        donation = Donation(
            donor=self.donor,
            hospital=self.hospital,
            blood_group='O+',
            donation_date=timezone.localdate(),
            status=DonationStatusChoices.COMPLETED
        )

        with self.assertRaises(ValidationError):

            donation.full_clean()

    def test_inventory_creation(self):

        inventory = BloodInventory.objects.create(
            hospital=self.hospital,
            blood_group='O+',
            blood_component=BloodComponentChoices.RED_CELLS,
            units_available=10,
            batch_number='TEST-BATCH-001',
            expiry_date=(
                timezone.localdate() + timedelta(days=7)
            )
        )

        self.assertEqual(
            inventory.units_available,
            10
        )

        self.assertFalse(inventory.is_expired)

    def test_inventory_requires_institution(self):

        inventory = BloodInventory(
            blood_group='O+',
            blood_component=BloodComponentChoices.RED_CELLS,
            units_available=10,
            batch_number='TEST-BATCH-002',
            expiry_date=timezone.localdate()
        )

        with self.assertRaises(ValidationError):

            inventory.full_clean()

    def test_expired_inventory(self):

        inventory = BloodInventory.objects.create(
            hospital=self.hospital,
            blood_group='O+',
            blood_component=BloodComponentChoices.RED_CELLS,
            units_available=5,
            batch_number='TEST-BATCH-003',
            expiry_date=(
                timezone.localdate() - timedelta(days=1)
            )
        )

        self.assertTrue(inventory.is_expired)

    def test_notification_creation(self):

        notification = Notification.objects.create(
            user=self.donor_user,
            title='Test Notification',
            message='Test notification message'
        )

        self.assertFalse(notification.is_read)

        self.assertFalse(notification.email_sent)

    def test_request_tracking(self):

        tracking = RequestTracking.objects.create(
            blood_request=self.blood_request,
            updated_by=self.requester_user,
            new_status=RequestStatusChoices.PENDING
        )

        self.assertEqual(
            tracking.blood_request,
            self.blood_request
        )

    def test_report_creation(self):

        report = Report.objects.create(
            reported_by=self.requester_user,
            title='Test Report',
            description='Testing report model'
        )

        self.assertEqual(report.status, 'Pending')

    def test_soft_deactivation(self):

        self.donor.active_status = False

        self.donor.save()

        self.donor.refresh_from_db()

        self.assertFalse(self.donor.active_status)

        self.assertTrue(
            DonorProfile.objects.filter(
                pk=self.donor.pk
            ).exists()
        )


class BloodSerializerTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.donor_user = Profile.objects.create_user(
            username='serializerdonor',
            role=RoleChoices.DONOR
        )

        cls.requester = Profile.objects.create_user(
            username='serializerrequester',
            role=RoleChoices.REQUESTER
        )

        cls.hospital_user = Profile.objects.create_user(
            username='serializerhospital',
            role=RoleChoices.HOSPITAL,
            is_verified=True
        )

        cls.bloodbank_user = Profile.objects.create_user(
            username='serializerbloodbank',
            role=RoleChoices.BLOOD_BANK,
            is_verified=True
        )

        cls.donor = DonorProfile.objects.create(
            user=cls.donor_user,
            blood_group='O+',
            date_of_birth=date(2000, 5, 15),
            weight=65,
            is_available=True
        )

        cls.hospital = Hospital.objects.create(
            user=cls.hospital_user,
            name='Serializer Hospital',
            registration_number='SER-HOSP-001',
            contact_person='Test Coordinator',
            emergency_contact='9000000001'
        )

        cls.bloodbank = BloodBank.objects.create(
            user=cls.bloodbank_user,
            name='Serializer Blood Bank',
            license_number='SER-BB-001',
            contact_person='Test Coordinator',
            emergency_contact='9000000002'
        )

        cls.blood_request = BloodRequest.objects.create(
            requested_by=cls.requester,
            hospital=cls.hospital,
            patient_name='Test Patient',
            blood_group='O+',
            units_required=2,
            required_date=(
                timezone.now() + timedelta(days=1)
            ),
            contact_number='9000000003'
        )

        cls.notification = Notification.objects.create(
            user=cls.donor_user,
            title='Test Notification',
            message='Test message'
        )

    def context_for(self, user):

        return {
            'request': SimpleNamespace(user=user)
        }

    def request_data(self):

        return {
            'hospital_uuid': str(self.hospital.uuid),
            'patient_name': 'New Test Patient',
            'blood_group': 'A+',
            'units_required': 2,
            'required_date': (
                timezone.now() + timedelta(days=1)
            ).isoformat(),
            'contact_number': '9000000004',
        }

    def inventory_data(self):

        return {
            'blood_group': 'O+',
            'blood_component': 'Red Cells',
            'units_available': 10,
            'batch_number': 'SER-BATCH-001',
            'expiry_date': (
                timezone.localdate() + timedelta(days=7)
            ).isoformat()
        }

    def test_donor_nested_serialization(self):

        data = DonorProfileSerializer(
            self.donor
        ).data

        self.assertEqual(
            data['user']['username'],
            self.donor_user.username
        )

        self.assertNotIn(
            'password',
            data['user']
        )

        self.assertNotIn(
            'email',
            data['user']
        )

    def test_donor_summary_privacy(self):

        data = DonorSummarySerializer(
            self.donor
        ).data

        for field in [
            'date_of_birth',
            'weight',
            'latitude',
            'longitude',
            'user',
        ]:

            self.assertNotIn(field, data)

    def test_invalid_blood_group(self):

        serializer = DonorProfileSerializer(
            self.donor,
            data={'blood_group': 'XYZ'},
            partial=True,
            context=self.context_for(self.donor_user)
        )

        self.assertFalse(serializer.is_valid())

        self.assertIn(
            'blood_group',
            serializer.errors
        )

    def test_future_date_of_birth(self):

        serializer = DonorProfileSerializer(
            self.donor,
            data={
                'date_of_birth': (
                    timezone.localdate()
                    + timedelta(days=1)
                ).isoformat()
            },
            partial=True,
            context=self.context_for(self.donor_user)
        )

        self.assertFalse(serializer.is_valid())

    def test_invalid_coordinates(self):

        serializer = DonorProfileSerializer(
            self.donor,
            data={'latitude': '100.000000'},
            partial=True,
            context=self.context_for(self.donor_user)
        )

        self.assertFalse(serializer.is_valid())

    def test_coordinate_pair_required(self):

        serializer = DonorProfileSerializer(
            self.donor,
            data={'latitude': '8.524100'},
            partial=True,
            context=self.context_for(self.donor_user)
        )

        self.assertFalse(serializer.is_valid())

    def test_duplicate_donor_profile(self):

        serializer = DonorProfileSerializer(
            data={
                'blood_group': 'O+',
                'date_of_birth': '2000-05-15',
                'weight': '65.00',
            },
            context=self.context_for(self.donor_user)
        )

        self.assertFalse(serializer.is_valid())

    def test_donor_update_protected_fields(self):

        serializer = DonorProfileSerializer(
            self.donor,
            data={
                'is_available': False,
                'active_status': False,
                'user': self.requester.pk,
                'last_donation_date': '2025-01-01',
            },
            partial=True,
            context=self.context_for(self.donor_user)
        )

        self.assertTrue(
            serializer.is_valid(),
            serializer.errors
        )

        donor = serializer.save()

        self.assertFalse(donor.is_available)

        self.assertTrue(donor.active_status)

        self.assertEqual(
            donor.user_id,
            self.donor_user.pk
        )

        self.assertIsNone(
            donor.last_donation_date
        )

    def test_other_user_cannot_update_donor(self):

        serializer = DonorProfileSerializer(
            self.donor,
            data={'is_available': False},
            partial=True,
            context=self.context_for(self.requester)
        )

        self.assertFalse(serializer.is_valid())

    def test_hospital_registration_protected(self):

        serializer = HospitalSerializer(
            self.hospital,
            data={
                'registration_number': 'CHANGED'
            },
            partial=True,
            context=self.context_for(
                self.hospital_user
            )
        )

        self.assertFalse(serializer.is_valid())

    def test_bloodbank_license_protected(self):

        serializer = BloodBankSerializer(
            self.bloodbank,
            data={
                'license_number': 'CHANGED'
            },
            partial=True,
            context=self.context_for(
                self.bloodbank_user
            )
        )

        self.assertFalse(serializer.is_valid())

    def test_blood_request_creation(self):

        serializer = BloodRequestSerializer(
            data=self.request_data(),
            context=self.context_for(self.requester)
        )

        self.assertTrue(
            serializer.is_valid(),
            serializer.errors
        )

        blood_request = serializer.save()

        self.assertEqual(
            blood_request.requested_by,
            self.requester
        )

        self.assertEqual(
            blood_request.hospital,
            self.hospital
        )

    def test_invalid_hospital_uuid(self):

        data = self.request_data()

        data['hospital_uuid'] = (
            '00000000-0000-0000-0000-000000000000'
        )

        serializer = BloodRequestSerializer(
            data=data,
            context=self.context_for(self.requester)
        )

        self.assertFalse(serializer.is_valid())

    def test_unverified_hospital_rejected(self):

        self.hospital_user.is_verified = False

        self.hospital_user.save()

        serializer = BloodRequestSerializer(
            data=self.request_data(),
            context=self.context_for(self.requester)
        )

        self.assertFalse(serializer.is_valid())

    def test_invalid_request_units(self):

        data = self.request_data()

        data['units_required'] = 0

        serializer = BloodRequestSerializer(
            data=data,
            context=self.context_for(self.requester)
        )

        self.assertFalse(serializer.is_valid())

    def test_past_request_date(self):

        data = self.request_data()

        data['required_date'] = (
            timezone.now() - timedelta(days=1)
        ).isoformat()

        serializer = BloodRequestSerializer(
            data=data,
            context=self.context_for(self.requester)
        )

        self.assertFalse(serializer.is_valid())

    def test_request_status_protected(self):

        data = self.request_data()

        data['status'] = 'Completed'

        serializer = BloodRequestSerializer(
            data=data,
            context=self.context_for(self.requester)
        )

        self.assertTrue(
            serializer.is_valid(),
            serializer.errors
        )

        blood_request = serializer.save()

        self.assertEqual(
            blood_request.status,
            'Pending'
        )

    def test_request_summary_privacy(self):

        data = BloodRequestSummarySerializer(
            self.blood_request
        ).data

        self.assertNotIn(
            'patient_name',
            data
        )

        self.assertNotIn(
            'contact_number',
            data
        )

        self.assertNotIn(
            'description',
            data
        )

    def test_donor_response_creation(self):

        serializer = DonorResponseSerializer(
            data={
                'blood_request_uuid': str(
                    self.blood_request.uuid
                ),
                'status': 'Accepted',
            },
            context=self.context_for(self.donor_user)
        )

        self.assertTrue(
            serializer.is_valid(),
            serializer.errors
        )

        response = serializer.save()

        self.assertEqual(
            response.donor,
            self.donor
        )

        self.assertIsNotNone(
            response.responded_at
        )

    def test_duplicate_donor_response(self):

        DonorResponse.objects.create(
            donor=self.donor,
            blood_request=self.blood_request,
            status='Accepted'
        )

        serializer = DonorResponseSerializer(
            data={
                'blood_request_uuid': str(
                    self.blood_request.uuid
                ),
                'status': 'Accepted',
            },
            context=self.context_for(self.donor_user)
        )

        self.assertFalse(serializer.is_valid())

    def test_donation_scheduling(self):

        serializer = DonationCreateSerializer(
            data={
                'donor_uuid': str(self.donor.uuid),
                'blood_component': 'Whole Blood',
                'units_donated': 1,
                'donation_date': (
                    timezone.localdate().isoformat()
                ),
                'status': 'Completed',
            },
            context=self.context_for(
                self.hospital_user
            )
        )

        self.assertTrue(
            serializer.is_valid(),
            serializer.errors
        )

        donation = serializer.save()

        self.assertEqual(
            donation.status,
            'Scheduled'
        )

        self.assertEqual(
            donation.hospital,
            self.hospital
        )

        self.assertIsNone(
            donation.verified_by
        )

    def test_inventory_creation(self):

        serializer = BloodInventorySerializer(
            data=self.inventory_data(),
            context=self.context_for(
                self.hospital_user
            )
        )

        self.assertTrue(
            serializer.is_valid(),
            serializer.errors
        )

        inventory = serializer.save()

        self.assertEqual(
            inventory.hospital,
            self.hospital
        )

        self.assertIsNone(
            inventory.blood_bank
        )

    def test_negative_inventory(self):

        data = self.inventory_data()

        data['units_available'] = -5

        serializer = BloodInventorySerializer(
            data=data,
            context=self.context_for(
                self.hospital_user
            )
        )

        self.assertFalse(serializer.is_valid())

    def test_donor_cannot_create_inventory(self):

        serializer = BloodInventorySerializer(
            data=self.inventory_data(),
            context=self.context_for(
                self.donor_user
            )
        )

        self.assertFalse(serializer.is_valid())

    def test_notification_read_status(self):

        serializer = NotificationReadSerializer(
            self.notification,
            data={'is_read': True},
            partial=True,
            context=self.context_for(self.donor_user)
        )

        self.assertTrue(
            serializer.is_valid(),
            serializer.errors
        )

        notification = serializer.save()

        self.assertTrue(notification.is_read)

        self.assertIsNotNone(
            notification.read_at
        )

    def test_other_user_cannot_read_notification(self):

        serializer = NotificationReadSerializer(
            self.notification,
            data={'is_read': True},
            partial=True,
            context=self.context_for(self.requester)
        )

        self.assertFalse(serializer.is_valid())

    def test_report_creation(self):

        serializer = ReportSerializer(
            data={
                'title': 'Test Report',
                'description': 'Test description',
                'status': 'Resolved',
            },
            context=self.context_for(self.requester)
        )

        self.assertTrue(
            serializer.is_valid(),
            serializer.errors
        )

        report = serializer.save()

        self.assertEqual(
            report.reported_by,
            self.requester
        )

        self.assertEqual(
            report.status,
            'Pending'
        )

    def test_report_self_rejected(self):

        serializer = ReportSerializer(
            data={
                'title': 'Test Report',
                'description': 'Test description',
                'reported_user_id': self.requester.pk,
            },
            context=self.context_for(self.requester)
        )

        self.assertFalse(serializer.is_valid())

    def test_system_serializers_read_only(self):

        for serializer_class in [
            DonationSerializer,
            NotificationSerializer,
            RequestTrackingSerializer,
            AdminReportSerializer,
        ]:

            serializer = serializer_class()

            self.assertTrue(
                all(
                    field.read_only
                    for field in serializer.fields.values()
                )
            )

class DonorAPITests(APITestCase):

    @classmethod
    def setUpTestData(cls):

        cls.donor_user = Profile.objects.create_user(
            username='apidonor',
            password='TestDonor@2026',
            role=RoleChoices.DONOR,
            is_verified=True
        )

        cls.other_donor = Profile.objects.create_user(
            username='apiotherdonor',
            role=RoleChoices.DONOR,
            is_verified=True
        )

        cls.new_donor = Profile.objects.create_user(
            username='apinewdonor',
            role=RoleChoices.DONOR
        )

        cls.requester = Profile.objects.create_user(
            username='apirequester',
            role=RoleChoices.REQUESTER
        )

        cls.hospital_user = Profile.objects.create_user(
            username='apihospital',
            role=RoleChoices.HOSPITAL,
            is_verified=True
        )

        cls.unverified_hospital = (
            Profile.objects.create_user(
                username='apiunverifiedhospital',
                role=RoleChoices.HOSPITAL,
                is_verified=False
            )
        )

        cls.admin_user = Profile.objects.create_superuser(
            username='apiadmin',
            password='TestAdmin@2026',
            role=RoleChoices.ADMIN
        )

        cls.donor = DonorProfile.objects.create(
            user=cls.donor_user,
            blood_group='O+',
            date_of_birth=date(2000, 5, 15),
            weight=65,
            is_available=True
        )

        cls.second_donor = DonorProfile.objects.create(
            user=cls.other_donor,
            blood_group='A+',
            date_of_birth=date(2001, 8, 20),
            weight=70,
            is_available=True
        )

        cls.hospital = Hospital.objects.create(
            user=cls.hospital_user,
            name='API Test Hospital',
            registration_number='API-HOSP-001',
            contact_person='Test Coordinator',
            emergency_contact='9000000001'
        )

        cls.donation = Donation.objects.create(
            donor=cls.donor,
            hospital=cls.hospital,
            blood_group='O+',
            blood_component='Whole Blood',
            units_donated=1,
            donation_date=timezone.localdate(),
            status='Scheduled'
        )

        cls.other_donation = Donation.objects.create(
            donor=cls.second_donor,
            hospital=cls.hospital,
            blood_group='A+',
            blood_component='Whole Blood',
            units_donated=1,
            donation_date=timezone.localdate(),
            status='Scheduled'
        )

    def authenticate(self, user):

        token = issue_session_tokens(user)["access_token"]

        self.client.credentials(
            HTTP_AUTHORIZATION=f'Bearer {token}'
        )

    def list_url(self):

        return reverse('donor_list_create')

    def detail_url(self, donor=None):

        donor = donor or self.donor

        return reverse(
            'donor_detail',
            kwargs={'uuid': donor.uuid}
        )

    def donor_data(self):

        return {
            'blood_group': 'B+',
            'date_of_birth': '2000-06-15',
            'weight': '65.00',
            'is_available': True,
            'latitude': '8.524100',
            'longitude': '76.936600',
        }

    def test_unauthenticated_list(self):

        response = self.client.get(
            self.list_url()
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )

    def test_create_donor_profile(self):

        self.authenticate(self.new_donor)

        response = self.client.post(
            self.list_url(),
            self.donor_data(),
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data
        )

        self.assertTrue(
            DonorProfile.objects.filter(
                user=self.new_donor
            ).exists()
        )

    def test_duplicate_donor_profile(self):

        self.authenticate(self.donor_user)

        response = self.client.post(
            self.list_url(),
            self.donor_data(),
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

    def test_requester_cannot_create_donor(self):

        self.authenticate(self.requester)

        response = self.client.post(
            self.list_url(),
            self.donor_data(),
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

    def test_requester_can_list_donors(self):

        self.authenticate(self.requester)

        response = self.client.get(
            self.list_url()
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.assertEqual(
            response.data['count'],
            2
        )

    def test_donor_list_privacy(self):

        self.authenticate(self.requester)

        response = self.client.get(
            self.list_url()
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        donor = response.data['results'][0]

        for field in [
            'user',
            'date_of_birth',
            'weight',
            'latitude',
            'longitude',
            'last_donation_date',
        ]:

            self.assertNotIn(
                field,
                donor
            )

    def test_filter_blood_group(self):

        self.authenticate(self.requester)

        response = self.client.get(
            self.list_url(),
            {'blood_group': 'O+'}
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.assertEqual(
            response.data['count'],
            1
        )

        self.assertEqual(
            response.data['results'][0]['blood_group'],
            'O+'
        )

    def test_unavailable_donor_excluded(self):

        self.donor.is_available = False

        self.donor.save()

        self.authenticate(self.requester)

        response = self.client.get(
            self.list_url()
        )

        self.assertEqual(
            response.data['count'],
            1
        )

    def test_unverified_donor_excluded(self):

        self.donor_user.is_verified = False

        self.donor_user.save()

        self.authenticate(self.requester)

        response = self.client.get(
            self.list_url()
        )

        self.assertEqual(
            response.data['count'],
            1
        )

    def test_inactive_user_excluded(self):

        self.donor_user.is_active = False

        self.donor_user.save()

        self.authenticate(self.requester)

        response = self.client.get(
            self.list_url()
        )

        self.assertEqual(
            response.data['count'],
            1
        )

    def test_verified_hospital_can_list(self):

        self.authenticate(self.hospital_user)

        response = self.client.get(
            self.list_url()
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

    def test_unverified_hospital_cannot_list(self):

        self.authenticate(
            self.unverified_hospital
        )

        response = self.client.get(
            self.list_url()
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

    def test_admin_can_list_unavailable_donors(self):

        self.donor.is_available = False

        self.donor.save()

        self.authenticate(self.admin_user)

        response = self.client.get(
            self.list_url()
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.assertEqual(
            response.data['count'],
            2
        )

    def test_get_own_donor_profile(self):

        self.authenticate(self.donor_user)

        response = self.client.get(
            reverse('donor_me')
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.assertEqual(
            response.data['uuid'],
            str(self.donor.uuid)
        )

    def test_get_donor_by_uuid(self):

        self.authenticate(self.donor_user)

        response = self.client.get(
            self.detail_url()
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

    def test_admin_can_retrieve_donor(self):

        self.authenticate(self.admin_user)

        response = self.client.get(
            self.detail_url()
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

    def test_requester_cannot_retrieve_full_profile(self):

        self.authenticate(self.requester)

        response = self.client.get(
            self.detail_url()
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

    def test_other_donor_cannot_retrieve(self):

        self.authenticate(self.other_donor)

        response = self.client.get(
            self.detail_url()
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND
        )

    def test_partial_donor_update(self):

        self.authenticate(self.donor_user)

        response = self.client.patch(
            self.detail_url(),
            {'weight': '68.50'},
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data
        )

        self.donor.refresh_from_db()

        self.assertEqual(
            str(self.donor.weight),
            '68.50'
        )

    def test_full_donor_update(self):

        self.authenticate(self.donor_user)

        response = self.client.put(
            self.detail_url(),
            self.donor_data(),
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data
        )

    def test_other_donor_cannot_update(self):

        self.authenticate(self.other_donor)

        response = self.client.patch(
            self.detail_url(),
            {'weight': '80.00'},
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND
        )

    def test_admin_cannot_update_donor(self):

        self.authenticate(self.admin_user)

        response = self.client.patch(
            self.detail_url(),
            {'weight': '80.00'},
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

    def test_invalid_donor_weight(self):

        self.authenticate(self.donor_user)

        response = self.client.patch(
            self.detail_url(),
            {'weight': '-5.00'},
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

    def test_update_availability(self):

        self.authenticate(self.donor_user)

        response = self.client.patch(
            reverse('donor_availability'),
            {'is_available': False},
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data
        )

        self.donor.refresh_from_db()

        self.assertFalse(
            self.donor.is_available
        )

    def test_missing_availability(self):

        self.authenticate(self.donor_user)

        response = self.client.patch(
            reverse('donor_availability'),
            {},
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

    def test_requester_cannot_update_availability(self):

        self.authenticate(self.requester)

        response = self.client.patch(
            reverse('donor_availability'),
            {'is_available': False},
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

    def test_soft_delete_donor(self):

        self.authenticate(self.donor_user)

        response = self.client.delete(
            self.detail_url()
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT
        )

        self.donor.refresh_from_db()

        self.assertFalse(
            self.donor.active_status
        )

        self.assertFalse(
            self.donor.is_available
        )

        self.assertTrue(
            DonorProfile.objects.filter(
                pk=self.donor.pk
            ).exists()
        )

        self.donor_user.refresh_from_db()

        self.assertTrue(
            self.donor_user.is_active
        )

    def test_deleted_donor_not_retrievable(self):

        self.donor.active_status = False

        self.donor.save()

        self.authenticate(self.donor_user)

        response = self.client.get(
            self.detail_url()
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND
        )

    def test_other_donor_cannot_delete(self):

        self.authenticate(self.other_donor)

        response = self.client.delete(
            self.detail_url()
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND
        )

    def test_soft_deleted_donor_excluded_from_list(self):

        self.donor.active_status = False

        self.donor.save()

        self.authenticate(self.requester)

        response = self.client.get(
            self.list_url()
        )

        self.assertEqual(
            response.data['count'],
            1
        )

    def test_donation_history_ownership(self):

        self.authenticate(self.donor_user)

        response = self.client.get(
            reverse('donor_donation_history')
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.assertEqual(
            response.data['count'],
            1
        )

        self.assertEqual(
            response.data['results'][0]['uuid'],
            str(self.donation.uuid)
        )

    def test_deleted_donor_can_view_history(self):

        self.donor.active_status = False

        self.donor.save()

        self.authenticate(self.donor_user)

        response = self.client.get(
            reverse('donor_donation_history')
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.assertEqual(
            response.data['count'],
            1
        )


class BloodRequestAPITests(APITestCase):

    @classmethod
    def setUpTestData(cls):

        cls.requester = Profile.objects.create_user(
            username='requesttestowner',
            role=RoleChoices.REQUESTER
        )

        cls.other_requester = Profile.objects.create_user(
            username='requesttestother',
            role=RoleChoices.REQUESTER
        )

        cls.hospital_user = Profile.objects.create_user(
            username='requesttesthospital',
            role=RoleChoices.HOSPITAL,
            is_verified=True
        )

        cls.donor_user = Profile.objects.create_user(
            username='requesttestdonor',
            role=RoleChoices.DONOR,
            is_verified=True
        )

        cls.wrong_group_user = Profile.objects.create_user(
            username='requesttestwronggroup',
            role=RoleChoices.DONOR,
            is_verified=True
        )

        cls.unverified_donor = Profile.objects.create_user(
            username='requesttestunverified',
            role=RoleChoices.DONOR,
            is_verified=False
        )

        cls.admin_user = Profile.objects.create_superuser(
            username='requesttestadmin',
            password='TestAdmin@2026',
            role=RoleChoices.ADMIN
        )

        cls.hospital = Hospital.objects.create(
            user=cls.hospital_user,
            name='Request Test Hospital',
            registration_number='REQ-HOSP-001',
            contact_person='Test Coordinator',
            emergency_contact='9000000001'
        )

        cls.donor = DonorProfile.objects.create(
            user=cls.donor_user,
            blood_group='A+',
            date_of_birth=date(2000, 5, 15),
            weight=65,
            is_available=True
        )

        cls.wrong_group_donor = DonorProfile.objects.create(
            user=cls.wrong_group_user,
            blood_group='O+',
            date_of_birth=date(2000, 5, 15),
            weight=65,
            is_available=True
        )

        cls.blood_request = BloodRequest.objects.create(
            requested_by=cls.requester,
            hospital=cls.hospital,
            patient_name='Test Patient',
            blood_group='A+',
            blood_component='Red Cells',
            units_required=2,
            urgency='Emergency',
            required_date=(
                timezone.now() + timedelta(days=2)
            ),
            contact_number='9000000002'
        )

    def authenticate(self, user):

        token = issue_session_tokens(user)["access_token"]

        self.client.credentials(
            HTTP_AUTHORIZATION=f'Bearer {token}'
        )

    def list_url(self):

        return reverse(
            'blood_request_list_create'
        )

    def request_url(self, name='blood_request_detail'):

        return reverse(
            name,
            kwargs={
                'uuid': self.blood_request.uuid
            }
        )

    def request_data(self):

        return {
            'hospital': str(self.hospital.uuid),
            'patient_name': 'New Test Patient',
            'blood_group': 'A+',
            'blood_component': 'Red Cells',
            'units_required': 2,
            'urgency': 'Emergency',
            'required_date': (
                timezone.now() + timedelta(days=2)
            ).isoformat(),
            'contact_number': '9000000002',
            'description': 'Automated test request',
        }

    def change_status(self, new_status, remarks=''):

        return self.client.patch(
            self.request_url(
                'blood_request_status'
            ),
            {
                'status': new_status,
                'remarks': remarks
            },
            format='json'
        )

    def test_unauthenticated_request_list(self):

        response = self.client.get(
            self.list_url()
        )

        self.assertEqual(response.status_code, 401)

    def test_create_blood_request(self):

        self.authenticate(self.requester)

        response = self.client.post(
            self.list_url(),
            self.request_data(),
            format='json'
        )

        self.assertEqual(
            response.status_code,
            201,
            response.data
        )

        self.assertEqual(
            response.data['status'],
            'Pending'
        )

        created_request = BloodRequest.objects.get(
            uuid=response.data['uuid']
        )

        self.assertEqual(
            created_request.requested_by,
            self.requester
        )

        self.assertTrue(
            RequestTracking.objects.filter(
                blood_request=created_request,
                new_status='Pending'
            ).exists()
        )

    def test_donor_cannot_create_request(self):

        self.authenticate(self.donor_user)

        response = self.client.post(
            self.list_url(),
            self.request_data(),
            format='json'
        )

        self.assertEqual(response.status_code, 403)

    def test_invalid_units_required(self):

        self.authenticate(self.requester)

        data = self.request_data()

        data['units_required'] = 0

        response = self.client.post(
            self.list_url(),
            data,
            format='json'
        )

        self.assertEqual(response.status_code, 400)

    def test_past_required_date(self):

        self.authenticate(self.requester)

        data = self.request_data()

        data['required_date'] = (
            timezone.now() - timedelta(days=1)
        ).isoformat()

        response = self.client.post(
            self.list_url(),
            data,
            format='json'
        )

        self.assertEqual(response.status_code, 400)

    def test_unverified_hospital_rejected(self):

        self.hospital_user.is_verified = False

        self.hospital_user.save()

        self.authenticate(self.requester)

        response = self.client.post(
            self.list_url(),
            self.request_data(),
            format='json'
        )

        self.assertEqual(response.status_code, 400)

    def test_requester_list_own_requests(self):

        self.authenticate(self.requester)

        response = self.client.get(
            self.list_url()
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data['count'], 1)

    def test_other_requester_list_empty(self):

        self.authenticate(self.other_requester)

        response = self.client.get(
            self.list_url()
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data['count'], 0)

    def test_donor_matching_request_list(self):

        self.authenticate(self.donor_user)

        response = self.client.get(
            self.list_url()
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data['count'], 1)

    def test_wrong_blood_group_excluded(self):

        self.authenticate(self.wrong_group_user)

        response = self.client.get(
            self.list_url()
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data['count'], 0)

    def test_donor_patient_privacy(self):

        self.authenticate(self.donor_user)

        response = self.client.get(
            self.request_url()
        )

        self.assertEqual(response.status_code, 200)

        self.assertNotIn(
            'patient_name',
            response.data
        )

        self.assertNotIn(
            'contact_number',
            response.data
        )

        self.assertNotIn(
            'description',
            response.data
        )

    def test_hospital_assigned_request_list(self):

        self.authenticate(self.hospital_user)

        response = self.client.get(
            self.list_url()
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data['count'], 1)

    def test_other_requester_cannot_retrieve(self):

        self.authenticate(self.other_requester)

        response = self.client.get(
            self.request_url()
        )

        self.assertEqual(response.status_code, 404)

    def test_admin_can_retrieve_request(self):

        self.authenticate(self.admin_user)

        response = self.client.get(
            self.request_url()
        )

        self.assertEqual(response.status_code, 200)

    def test_owner_can_update_pending_request(self):

        self.authenticate(self.requester)

        response = self.client.patch(
            self.request_url(),
            {'units_required': 3},
            format='json'
        )

        self.assertEqual(
            response.status_code,
            200,
            response.data
        )

        self.blood_request.refresh_from_db()

        self.assertEqual(
            self.blood_request.units_required,
            3
        )

    def test_owner_full_update(self):

        self.authenticate(self.requester)

        response = self.client.put(
            self.request_url(),
            self.request_data(),
            format='json'
        )

        self.assertEqual(
            response.status_code,
            200,
            response.data
        )

    def test_other_requester_cannot_update(self):

        self.authenticate(self.other_requester)

        response = self.client.patch(
            self.request_url(),
            {'units_required': 5},
            format='json'
        )

        self.assertEqual(response.status_code, 404)

    def test_accepted_request_cannot_be_edited(self):

        self.blood_request.status = 'Accepted'

        self.blood_request.save()

        self.authenticate(self.requester)

        response = self.client.patch(
            self.request_url(),
            {'units_required': 5},
            format='json'
        )

        self.assertEqual(response.status_code, 400)

    def test_soft_delete_request(self):

        self.authenticate(self.requester)

        response = self.client.delete(
            self.request_url()
        )

        self.assertEqual(response.status_code, 204)

        self.blood_request.refresh_from_db()

        self.assertFalse(
            self.blood_request.active_status
        )

        self.assertEqual(
            self.blood_request.status,
            'Cancelled'
        )

        self.assertTrue(
            RequestTracking.objects.filter(
                blood_request=self.blood_request,
                new_status='Cancelled'
            ).exists()
        )

    def test_deleted_request_not_retrievable(self):

        self.blood_request.active_status = False

        self.blood_request.save()

        self.authenticate(self.requester)

        response = self.client.get(
            self.request_url()
        )

        self.assertEqual(response.status_code, 404)

    def test_accepted_request_cannot_be_deleted(self):

        self.blood_request.status = 'Accepted'

        self.blood_request.save()

        self.authenticate(self.requester)

        response = self.client.delete(
            self.request_url()
        )

        self.assertEqual(response.status_code, 400)

    def test_hospital_accepts_request(self):

        self.authenticate(self.hospital_user)

        response = self.change_status(
            'Accepted'
        )

        self.assertEqual(
            response.status_code,
            200,
            response.data
        )

        self.blood_request.refresh_from_db()

        self.assertEqual(
            self.blood_request.status,
            'Accepted'
        )

    def test_requester_cannot_accept_request(self):

        self.authenticate(self.requester)

        response = self.change_status(
            'Accepted'
        )

        self.assertEqual(response.status_code, 403)

    def test_invalid_status_transition(self):

        self.authenticate(self.hospital_user)

        response = self.change_status(
            'Completed'
        )

        self.assertEqual(response.status_code, 400)

    def test_complete_status_workflow(self):

        self.authenticate(self.hospital_user)

        for new_status in [
            'Accepted',
            'In Progress'
        ]:

            response = self.change_status(
                new_status,
                'Simulated hospital confirmation'
            )

            self.assertEqual(
                response.status_code,
                200,
                response.data
            )

        response = self.change_status(
            'Completed',
            'Simulated hospital confirmation'
        )

        self.assertEqual(
            response.status_code,
            400,
            response.data
        )

        self.assertIn('status', response.data)
        self.assertIn(
            'verified blood fulfillment',
            str(response.data['status'])
        )

        self.blood_request.refresh_from_db()

        self.assertEqual(
            self.blood_request.status,
            'In Progress'
        )

        self.assertEqual(
            RequestTracking.objects.filter(
                blood_request=self.blood_request
            ).count(),
            2
        )

    def test_completion_requires_remarks(self):

        self.blood_request.status = 'In Progress'

        self.blood_request.save()

        self.authenticate(self.hospital_user)

        response = self.change_status(
            'Completed'
        )

        self.assertEqual(response.status_code, 400)

    def test_completed_request_cannot_reopen(self):

        self.blood_request.status = 'Completed'

        self.blood_request.save()

        self.authenticate(self.hospital_user)

        response = self.change_status(
            'Pending'
        )

        self.assertEqual(response.status_code, 400)

    def test_requester_can_cancel_pending(self):

        self.authenticate(self.requester)

        response = self.change_status(
            'Cancelled'
        )

        self.assertEqual(response.status_code, 200)

    def test_requester_cannot_cancel_in_progress(self):

        self.blood_request.status = 'In Progress'

        self.blood_request.save()

        self.authenticate(self.requester)

        response = self.change_status(
            'Cancelled'
        )

        self.assertEqual(response.status_code, 403)

    def test_future_request_cannot_expire(self):

        self.authenticate(self.requester)

        response = self.change_status(
            'Expired'
        )

        self.assertEqual(response.status_code, 400)

    def test_overdue_request_can_expire(self):

        self.blood_request.required_date = (
            timezone.now() - timedelta(days=1)
        )

        self.blood_request.save()

        self.authenticate(self.requester)

        response = self.change_status(
            'Expired'
        )

        self.assertEqual(response.status_code, 200)

    def test_donor_accepts_request(self):

        self.authenticate(self.donor_user)

        response = self.client.post(
            self.request_url(
                'blood_request_respond'
            ),
            {'status': 'Accepted'},
            format='json'
        )

        self.assertEqual(
            response.status_code,
            201,
            response.data
        )

        self.assertTrue(
            DonorResponse.objects.filter(
                blood_request=self.blood_request,
                donor=self.donor,
                status='Accepted'
            ).exists()
        )

        self.blood_request.refresh_from_db()

        self.assertEqual(
            self.blood_request.status,
            'Pending'
        )

    def test_donor_updates_existing_response(self):

        self.authenticate(self.donor_user)

        url = self.request_url(
            'blood_request_respond'
        )

        first = self.client.post(
            url,
            {'status': 'Accepted'},
            format='json'
        )

        second = self.client.post(
            url,
            {'status': 'Rejected'},
            format='json'
        )

        self.assertEqual(first.status_code, 201)

        self.assertEqual(second.status_code, 200)

        self.assertEqual(
            DonorResponse.objects.filter(
                blood_request=self.blood_request,
                donor=self.donor
            ).count(),
            1
        )

    def test_wrong_blood_group_cannot_respond(self):

        self.authenticate(self.wrong_group_user)

        response = self.client.post(
            self.request_url(
                'blood_request_respond'
            ),
            {'status': 'Accepted'},
            format='json'
        )

        self.assertEqual(response.status_code, 400)

    def test_unverified_donor_cannot_respond(self):

        self.authenticate(self.unverified_donor)

        response = self.client.post(
            self.request_url(
                'blood_request_respond'
            ),
            {'status': 'Accepted'},
            format='json'
        )

        self.assertEqual(response.status_code, 403)

    def test_unavailable_donor_cannot_accept(self):

        self.donor.is_available = False

        self.donor.save()

        self.authenticate(self.donor_user)

        response = self.client.post(
            self.request_url(
                'blood_request_respond'
            ),
            {'status': 'Accepted'},
            format='json'
        )

        self.assertEqual(response.status_code, 400)

    def test_completed_request_rejects_response(self):

        self.blood_request.status = 'Completed'

        self.blood_request.save()

        self.authenticate(self.donor_user)

        response = self.client.post(
            self.request_url(
                'blood_request_respond'
            ),
            {'status': 'Accepted'},
            format='json'
        )

        self.assertEqual(response.status_code, 400)

    def test_owner_can_list_donor_responses(self):

        DonorResponse.objects.create(
            blood_request=self.blood_request,
            donor=self.donor,
            status='Accepted'
        )

        self.authenticate(self.requester)

        response = self.client.get(
            self.request_url(
                'blood_request_responses'
            )
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data['count'], 1)

    def test_other_requester_cannot_list_responses(self):

        self.authenticate(self.other_requester)

        response = self.client.get(
            self.request_url(
                'blood_request_responses'
            )
        )

        self.assertEqual(response.status_code, 404)

    def test_owner_can_view_tracking(self):

        RequestTracking.objects.create(
            blood_request=self.blood_request,
            updated_by=self.requester,
            previous_status='',
            new_status='Pending'
        )

        self.authenticate(self.requester)

        response = self.client.get(
            self.request_url(
                'blood_request_tracking'
            )
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data['count'], 1)

    def test_other_requester_cannot_view_tracking(self):

        self.authenticate(self.other_requester)

        response = self.client.get(
            self.request_url(
                'blood_request_tracking'
            )
        )

        self.assertEqual(response.status_code, 404)

    def test_deleted_request_tracking_preserved(self):

        self.authenticate(self.requester)

        delete_response = self.client.delete(
            self.request_url()
        )

        self.assertEqual(
            delete_response.status_code,
            204
        )

        response = self.client.get(
            self.request_url(
                'blood_request_tracking'
            )
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data['count'], 1)

class SmartDonorSearchTests(APITestCase):

    @classmethod
    def setUpTestData(cls):

        cls.hospital_user = Profile.objects.create_user(

            username='searchhospital',

            role=RoleChoices.HOSPITAL,

            is_verified=True

        )

        cls.hospital = Hospital.objects.create(

            user=cls.hospital_user,

            name='Search Test Hospital',

            registration_number='SEARCH-HOSP-001',

            contact_person='Test Coordinator',

            emergency_contact='9000000001',

            latitude=Decimal('8.530000'),

            longitude=Decimal('76.940000')

        )

        cls.requester = Profile.objects.create_user(

            username='searchrequester',

            role=RoleChoices.REQUESTER

        )

        cls.other_requester = Profile.objects.create_user(

            username='searchotherrequester',

            role=RoleChoices.REQUESTER

        )

        cls.admin_user = Profile.objects.create_superuser(

            username='searchadmin',

            password='TestAdmin@2026',

            role=RoleChoices.ADMIN

        )

        cls.unverified_hospital = Profile.objects.create_user(

            username='searchunverifiedhospital',

            role=RoleChoices.HOSPITAL,

            is_verified=False

        )

        cls.bank_user = Profile.objects.create_user(

            username='searchbloodbank',

            role=RoleChoices.BLOOD_BANK,

            is_verified=True

        )

        cls.bank = BloodBank.objects.create(

            user=cls.bank_user,

            name='Search Test Blood Bank',

            license_number='SEARCH-BANK-001',

            contact_person='Test Coordinator',

            emergency_contact='9000000003',

            latitude=Decimal('8.530000'),

            longitude=Decimal('76.940000')

        )

        cls.near = cls.create_donor(

            'searchnear',

            'A+',

            '8.531000',

            '76.940000'

        )

        cls.middle = cls.create_donor(

            'searchmiddle',

            'A+',

            '8.560000',

            '76.940000'

        )

        cls.far = cls.create_donor(

            'searchfar',

            'A+',

            '8.600000',

            '76.940000'

        )

        cls.wrong_group = cls.create_donor(

            'searchwronggroup',

            'O+',

            '8.531000',

            '76.940000'

        )

        cls.blood_request = BloodRequest.objects.create(

            requested_by=cls.requester,

            hospital=cls.hospital,

            patient_name='Search Test Patient',

            blood_group='A+',

            blood_component='Red Cells',

            units_required=2,

            urgency='Emergency',

            required_date=(
                timezone.now() + timedelta(days=2)
            ),

            contact_number='9000000002'

        )

    @classmethod
    def create_donor(
        cls,
        username,
        blood_group,
        latitude,
        longitude
    ):

        user = Profile.objects.create_user(

            username=username,

            role=RoleChoices.DONOR,

            is_verified=True,

            city='Thiruvananthapuram',

            district='Thiruvananthapuram'

        )

        return DonorProfile.objects.create(

            user=user,

            blood_group=blood_group,

            date_of_birth=date(2000, 5, 15),

            weight=Decimal('65.00'),

            is_available=True,

            latitude=Decimal(latitude),

            longitude=Decimal(longitude)

        )

    def setUp(self):

        cache.clear()

    def authenticate(self, user):

        token = issue_session_tokens(user)["access_token"]

        self.client.credentials(

            HTTP_AUTHORIZATION=f'Bearer {token}'

        )

    def search_url(self):

        return reverse(
            'smart_donor_search'
        )

    def matching_url(self):

        return reverse(

            'blood_request_matching_donors',

            kwargs={
                'uuid': self.blood_request.uuid
            }

        )

    def search(self, **kwargs):

        data = {

            'blood_group': 'A+',

            'radius': 10

        }

        data.update(kwargs)

        return self.client.get(

            self.search_url(),

            data

        )

    def test_zero_distance(self):

        distance = calculate_distance(

            8.53,

            76.94,

            8.53,

            76.94

        )

        self.assertAlmostEqual(
            distance,
            0
        )

    def test_distance_is_positive(self):

        distance = calculate_distance(

            8.53,

            76.94,

            8.56,

            76.94

        )

        self.assertGreater(
            distance,
            3
        )

        self.assertLess(
            distance,
            4
        )

    def test_utility_distance_ranking(self):

        results = find_matching_donors(

            blood_group='A+',

            latitude=self.hospital.latitude,

            longitude=self.hospital.longitude,

            radius=10

        )

        self.assertEqual(

            [item['uuid'] for item in results],

            [
                self.near.uuid,
                self.middle.uuid,
                self.far.uuid
            ]

        )

    def test_hospital_smart_search(self):

        self.authenticate(
            self.hospital_user
        )

        response = self.search()

        self.assertEqual(

            response.status_code,

            200,

            response.data

        )

        self.assertEqual(
            response.data['count'],
            3
        )

    def test_api_distance_ranking(self):

        self.authenticate(
            self.hospital_user
        )

        response = self.search()

        results = response.data['results']

        self.assertEqual(

            [item['uuid'] for item in results],

            [
                str(self.near.uuid),
                str(self.middle.uuid),
                str(self.far.uuid)
            ]

        )

        self.assertEqual(

            [item['rank'] for item in results],

            [1, 2, 3]

        )

    def test_small_search_radius(self):

        self.authenticate(
            self.hospital_user
        )

        response = self.search(
            radius=1
        )

        self.assertEqual(
            response.status_code,
            200
        )

        self.assertEqual(
            response.data['count'],
            1
        )

    def test_search_result_limit(self):

        self.authenticate(
            self.hospital_user
        )

        response = self.search(
            limit=1
        )

        self.assertEqual(
            response.data['count'],
            1
        )

        self.assertEqual(

            response.data['results'][0]['uuid'],

            str(self.near.uuid)

        )

    def test_wrong_blood_group_excluded(self):

        self.authenticate(
            self.hospital_user
        )

        response = self.search()

        uuids = [

            item['uuid']

            for item in response.data['results']

        ]

        self.assertNotIn(

            str(self.wrong_group.uuid),

            uuids

        )

    def test_unavailable_donor_excluded(self):

        self.near.is_available = False

        self.near.save()

        self.authenticate(
            self.hospital_user
        )

        response = self.search()

        self.assertEqual(
            response.data['count'],
            2
        )

    def test_inactive_donor_excluded(self):

        self.near.active_status = False

        self.near.save()

        self.authenticate(
            self.hospital_user
        )

        response = self.search()

        self.assertEqual(
            response.data['count'],
            2
        )

    def test_unverified_donor_excluded(self):

        user = self.near.user

        user.is_verified = False

        user.save()

        self.authenticate(
            self.hospital_user
        )

        response = self.search()

        self.assertEqual(
            response.data['count'],
            2
        )

    def test_inactive_user_excluded(self):

        user = self.near.user

        user.is_active = False

        user.save()

        self.authenticate(
            self.hospital_user
        )

        response = self.search()

        self.assertEqual(
            response.data['count'],
            2
        )

    def test_missing_coordinates_excluded(self):

        self.near.latitude = None

        self.near.longitude = None

        self.near.save()

        self.authenticate(
            self.hospital_user
        )

        response = self.search()

        self.assertEqual(
            response.data['count'],
            2
        )

    def test_city_filter(self):

        user = self.near.user

        user.city = 'Kollam'

        user.save()

        self.authenticate(
            self.hospital_user
        )

        response = self.search(

            city='Thiruvananthapuram'

        )

        self.assertEqual(
            response.data['count'],
            2
        )

    def test_district_filter(self):

        user = self.near.user

        user.district = 'Kollam'

        user.save()

        self.authenticate(
            self.hospital_user
        )

        response = self.search(

            district='Thiruvananthapuram'

        )

        self.assertEqual(
            response.data['count'],
            2
        )

    def test_no_matching_donors(self):

        self.authenticate(
            self.hospital_user
        )

        response = self.search(
            blood_group='AB-'
        )

        self.assertEqual(
            response.status_code,
            200
        )

        self.assertEqual(
            response.data['count'],
            0
        )

        self.assertEqual(
            response.data['results'],
            []
        )

    def test_invalid_blood_group(self):

        self.authenticate(
            self.hospital_user
        )

        response = self.search(
            blood_group='XYZ'
        )

        self.assertEqual(
            response.status_code,
            400
        )

    def test_invalid_radius(self):

        self.authenticate(
            self.hospital_user
        )

        response = self.search(
            radius=100
        )

        self.assertEqual(
            response.status_code,
            400
        )

    def test_zero_radius(self):

        self.authenticate(
            self.hospital_user
        )

        response = self.search(
            radius=0
        )

        self.assertEqual(
            response.status_code,
            400
        )

    def test_invalid_limit(self):

        self.authenticate(
            self.hospital_user
        )

        response = self.search(
            limit=100
        )

        self.assertEqual(
            response.status_code,
            400
        )

    def test_missing_blood_group(self):

        self.authenticate(
            self.hospital_user
        )

        response = self.client.get(

            self.search_url(),

            {'radius': 10}

        )

        self.assertEqual(
            response.status_code,
            400
        )

    def test_missing_hospital_coordinates(self):

        self.hospital.latitude = None

        self.hospital.longitude = None

        self.hospital.save()

        self.authenticate(
            self.hospital_user
        )

        response = self.search()

        self.assertEqual(
            response.status_code,
            400
        )

    def test_owner_can_match_donors(self):

        self.authenticate(
            self.requester
        )

        response = self.client.get(

            self.matching_url()

        )

        self.assertEqual(
            response.status_code,
            200
        )

        self.assertEqual(
            response.data['count'],
            3
        )

    def test_other_requester_cannot_match(self):

        self.authenticate(
            self.other_requester
        )

        response = self.client.get(

            self.matching_url()

        )

        self.assertEqual(
            response.status_code,
            404
        )

    def test_hospital_can_match_donors(self):

        self.authenticate(
            self.hospital_user
        )

        response = self.client.get(

            self.matching_url()

        )

        self.assertEqual(
            response.status_code,
            200
        )

    def test_completed_request_cannot_match(self):

        self.blood_request.status = 'Completed'

        self.blood_request.save()

        self.authenticate(
            self.requester
        )

        response = self.client.get(

            self.matching_url()

        )

        self.assertEqual(
            response.status_code,
            400
        )

    def test_expired_request_cannot_match(self):

        self.blood_request.required_date = (

            timezone.now() - timedelta(days=1)

        )

        self.blood_request.save()

        self.authenticate(
            self.requester
        )

        response = self.client.get(

            self.matching_url()

        )

        self.assertEqual(
            response.status_code,
            400
        )

    def test_deleted_request_cannot_match(self):

        self.blood_request.active_status = False

        self.blood_request.save()

        self.authenticate(
            self.requester
        )

        response = self.client.get(

            self.matching_url()

        )

        self.assertEqual(
            response.status_code,
            404
        )

    def test_request_matching_uses_request_group(self):

        self.authenticate(
            self.requester
        )

        response = self.client.get(

            self.matching_url(),

            {'blood_group': 'O+'}

        )

        self.assertEqual(
            response.status_code,
            200
        )

        self.assertEqual(

            response.data['blood_group'],

            'A+'

        )

        for donor in response.data['results']:

            self.assertEqual(

                donor['blood_group'],

                'A+'

            )

    def test_donor_cannot_use_request_matching(self):

        self.authenticate(
            self.near.user
        )

        response = self.client.get(

            self.matching_url()

        )

        self.assertEqual(
            response.status_code,
            403
        )

    def test_invalid_hospital_uuid(self):

        self.authenticate(
            self.admin_user
        )

        response = self.search(

            hospital_uuid='invalid-uuid'

        )

        self.assertEqual(
            response.status_code,
            400
        )

    def test_hospital_cannot_change_search_origin(self):

        import uuid

        self.authenticate(
            self.hospital_user
        )

        response = self.search(

            hospital_uuid=str(uuid.uuid4())

        )

        self.assertEqual(
            response.status_code,
            403
        )

    def test_search_throttling(self):

        self.authenticate(
            self.hospital_user
        )

        for _ in range(30):

            response = self.search()

            self.assertEqual(

                response.status_code,

                200

            )

        response = self.search()

        self.assertEqual(

            response.status_code,

            429

        )


@override_settings(
    GEMINI_API_KEY='test-api-key',
    GEMINI_MODEL='test-model',
    GEMINI_TIMEOUT_MS=15000
)
class GeminiUtilityTests(SimpleTestCase):

    def setUp(self):

        self.donors = [

            {
                'rank': 1,
                'uuid': 'private-donor-uuid-1',
                'blood_group': 'A+',
                'city': 'Test City',
                'district': 'Test District',
                'distance_band_km': '0-2',
                'is_available': True,
                'is_verified': True
            },

            {
                'rank': 2,
                'uuid': 'private-donor-uuid-2',
                'blood_group': 'A+',
                'city': 'Test City',
                'district': 'Test District',
                'distance_band_km': '2-4',
                'is_available': True,
                'is_verified': True
            }

        ]

    def make_plan(self, ids):

        return DonorPriorityPlan(

            prioritized_donors=[

                PrioritizedDonor(

                    candidate_id=candidate_id,

                    reason='Nearby candidate'

                )

                for candidate_id in ids

            ],

            coordination_steps=[

                'Confirm hospital requirements',

                'Confirm donor willingness',

                'Complete professional screening'

            ]

        )

    def mock_client(self, mock_get_client, ids):

        client = MagicMock()

        client.models.generate_content.return_value.parsed = (
            self.make_plan(ids)
        )

        mock_get_client.return_value = client

        return client


    # Test 1

    def test_prepare_ai_candidates(self):

        candidates, mapping = (
            prepare_ai_candidates(self.donors)
        )

        self.assertEqual(len(candidates), 2)

        self.assertEqual(
            candidates[0]['candidate_id'],
            1
        )

        self.assertEqual(
            mapping[1],
            self.donors[0]
        )


    # Test 2

    def test_ai_candidates_hide_private_data(self):

        candidates, _ = (
            prepare_ai_candidates(self.donors)
        )

        serialized = json.dumps(candidates)

        self.assertNotIn(
            'private-donor-uuid',
            serialized
        )

        self.assertNotIn(
            'Test City',
            serialized
        )

        self.assertNotIn(
            'Test District',
            serialized
        )


    # Test 3

    def test_fallback_preserves_order(self):

        plan = generate_fallback_plan(
            self.donors
        )

        self.assertEqual(
            plan['source'],
            'fallback'
        )

        self.assertFalse(plan['ai_used'])

        self.assertEqual(

            [
                item['uuid']

                for item in plan['prioritized_donors']
            ],

            [
                item['uuid']

                for item in self.donors
            ]

        )


    # Test 4

    @patch('bloodlink.utils.get_gemini_client')
    def test_empty_candidates_skip_ai(self, mock_client):

        plan = generate_donor_priority(
            [],
            'Emergency'
        )

        self.assertEqual(
            plan['source'],
            'no_candidates'
        )

        self.assertEqual(
            plan['prioritized_donors'],
            []
        )

        mock_client.assert_not_called()


    # Test 5

    @override_settings(GEMINI_API_KEY='')
    @patch('bloodlink.utils.get_gemini_client')
    def test_missing_api_key_fallback(self, mock_client):

        plan = generate_donor_priority(
            self.donors,
            'Emergency'
        )

        self.assertEqual(
            plan['source'],
            'fallback'
        )

        mock_client.assert_not_called()



    # Test 6

    @patch('bloodlink.utils.get_gemini_client')
    def test_valid_ai_plan(self, mock_get_client):

        client = self.mock_client(
            mock_get_client,
            [1, 2]
        )

        plan = generate_donor_priority(
            self.donors,
            'Emergency'
        )

        self.assertEqual(
            plan['source'],
            'gemini'
        )

        self.assertTrue(plan['ai_used'])

        self.assertEqual(
            len(plan['prioritized_donors']),
            2
        )

        client.close.assert_called_once()


    # Test 7

    @patch('bloodlink.utils.get_gemini_client')
    def test_unknown_candidate_fallback(
        self,
        mock_get_client):

        self.mock_client(
            mock_get_client,
            [1, 99]
        )

        plan = generate_donor_priority(
            self.donors,
            'Emergency'
        )

        self.assertEqual(
            plan['source'],
            'fallback'
        )


    # Test 8

    @patch('bloodlink.utils.get_gemini_client')
    def test_duplicate_candidate_fallback(
        self,
        mock_get_client
    ):

        self.mock_client(
            mock_get_client,
            [1, 1]
        )

        plan = generate_donor_priority(
            self.donors,
            'Emergency'
        )

        self.assertEqual(
            plan['source'],
            'fallback'
        )


    # Test 9

    @patch('bloodlink.utils.get_gemini_client')
    def test_missing_candidate_fallback(
        self,
        mock_get_client
    ):

        self.mock_client(
            mock_get_client,
            [1]
        )

        plan = generate_donor_priority(
            self.donors,
            'Emergency'
        )

        self.assertEqual(
            plan['source'],
            'fallback'
        )


    # Test 10

    @patch('bloodlink.utils.get_gemini_client')
    def test_invalid_distance_order_fallback(
        self,
        mock_get_client
    ):

        self.mock_client(
            mock_get_client,
            [2, 1]
        )

        plan = generate_donor_priority(
            self.donors,
            'Emergency'
        )

        self.assertEqual(
            plan['source'],
            'fallback'
        )


    # Test 11

    @patch('bloodlink.utils.get_gemini_client')
    def test_api_failure_fallback(
        self,
        mock_get_client
    ):

        mock_get_client.side_effect = (
            RuntimeError('Simulated API failure')
        )

        plan = generate_donor_priority(
            self.donors,
            'Emergency'
        )

        self.assertEqual(
            plan['source'],
            'fallback'
        )


    # Test 12

    @patch('bloodlink.utils.get_gemini_client')
    def test_missing_parsed_response_fallback(
        self,
        mock_get_client
    ):

        client = MagicMock()

        client.models.generate_content.return_value.parsed = (
            None
        )

        mock_get_client.return_value = client

        plan = generate_donor_priority(
            self.donors,
            'Emergency'
        )

        self.assertEqual(
            plan['source'],
            'fallback'
        )


    # Test 13

    @patch('bloodlink.utils.get_gemini_client')
    def test_invalid_schema_fallback(
        self,
        mock_get_client
    ):

        client = MagicMock()

        client.models.generate_content.return_value.parsed = {

            'prioritized_donors': [

                {
                    'candidate_id': 'invalid',
                    'reason': 'Unknown reason'
                }

            ],

            'coordination_steps': []

        }

        mock_get_client.return_value = client

        plan = generate_donor_priority(
            self.donors,
            'Emergency'
        )

        self.assertEqual(
            plan['source'],
            'fallback'
        )


    # Test 14

    @patch('bloodlink.utils.get_gemini_client')
    def test_prompt_contains_no_private_identifiers(
        self,
        mock_get_client
    ):

        client = self.mock_client(
            mock_get_client,
            [1, 2]
        )

        generate_donor_priority(
            self.donors,
            'Emergency'
        )

        prompt = (

            client.models.generate_content

            .call_args.kwargs['contents']

        )

        self.assertNotIn(
            'private-donor-uuid',
            prompt
        )

        self.assertNotIn(
            'Test City',
            prompt
        )

        self.assertNotIn(
            'Test District',
            prompt
        )


    # Test 15

    @patch('bloodlink.utils.get_gemini_client')
    def test_missing_required_steps_fallback(
        self,
        mock_get_client
    ):

        client = self.mock_client(
            mock_get_client,
            [1, 2]
        )

        plan = self.make_plan([1, 2])

        plan.coordination_steps = [
            'Confirm donation appointment'
        ]

        client.models.generate_content.return_value.parsed = (
            plan
        )

        result = generate_donor_priority(
            self.donors,
            'Emergency'
        )

        self.assertEqual(
            result['source'],
            'fallback'
        )


class AIDonorPriorityAPITests(APITestCase):

    @classmethod
    def setUpTestData(cls):

        cls.requester = Profile.objects.create_user(

            username='airequester',

            role=RoleChoices.REQUESTER

        )

        cls.other_requester = Profile.objects.create_user(

            username='aiotherrequester',

            role=RoleChoices.REQUESTER

        )

        cls.hospital_user = Profile.objects.create_user(

            username='aihospital',

            role=RoleChoices.HOSPITAL,

            is_verified=True

        )

        cls.donor_user = Profile.objects.create_user(

            username='aidonor',

            role=RoleChoices.DONOR,

            is_verified=True

        )

        cls.admin_user = Profile.objects.create_superuser(

            username='aiadmin',

            password='TestAdmin@2026',

            role=RoleChoices.ADMIN

        )

        cls.hospital = Hospital.objects.create(

            user=cls.hospital_user,

            name='AI Test Hospital',

            registration_number='AI-HOSP-001',

            contact_person='Test Coordinator',

            emergency_contact='9000000001',

            latitude=Decimal('8.530000'),

            longitude=Decimal('76.940000')

        )

        cls.donor = DonorProfile.objects.create(

            user=cls.donor_user,

            blood_group='A+',

            date_of_birth=date(2000, 5, 15),

            weight=Decimal('65.00'),

            is_available=True,

            latitude=Decimal('8.531000'),

            longitude=Decimal('76.940000')

        )

        cls.blood_request = BloodRequest.objects.create(

            requested_by=cls.requester,

            hospital=cls.hospital,

            patient_name='AI Test Patient',

            blood_group='A+',

            blood_component='Red Cells',

            units_required=2,

            urgency='Emergency',

            required_date=(

                timezone.now() + timedelta(days=2)

            ),

            contact_number='9000000002'

        )

    def setUp(self):

        cache.clear()

    def authenticate(self, user):

        token = issue_session_tokens(user)["access_token"]

        self.client.credentials(

            HTTP_AUTHORIZATION=f'Bearer {token}'

        )

    def ai_url(self):

        return reverse(

            'ai_donor_priority',

            kwargs={

                'uuid': self.blood_request.uuid

            }

        )

    def generate_plan(self, **kwargs):

        data = {

            'radius': 10,

            'limit': 10,

            'use_ai': False

        }

        data.update(kwargs)

        return self.client.post(

            self.ai_url(),

            data,

            format='json'

        )

    # Test 1

    def test_unauthenticated_ai_access(self):

        response = self.generate_plan()

        self.assertEqual(
            response.status_code,
            401
        )


    # Test 2

    def test_request_owner_can_generate_plan(self):

        self.authenticate(self.requester)

        response = self.generate_plan()

        self.assertEqual(

            response.status_code,

            200,

            response.data

        )

        self.assertEqual(
            response.data['count'],
            1
        )


    # Test 3

    def test_other_requester_denied(self):

        self.authenticate(self.other_requester)

        response = self.generate_plan()

        self.assertEqual(
            response.status_code,
            404
        )


    # Test 4

    def test_donor_ai_access_denied(self):

        self.authenticate(self.donor_user)

        response = self.generate_plan()

        self.assertEqual(
            response.status_code,
            403
        )


    # Test 5

    def test_assigned_hospital_can_generate(self):

        self.authenticate(self.hospital_user)

        response = self.generate_plan()

        self.assertEqual(
            response.status_code,
            200
        )


    # Test 6

    def test_admin_can_generate(self):

        self.authenticate(self.admin_user)

        response = self.generate_plan()

        self.assertEqual(
            response.status_code,
            200
        )


    # Test 7

    def test_invalid_radius(self):

        self.authenticate(self.requester)

        response = self.generate_plan(
            radius=100
        )

        self.assertEqual(
            response.status_code,
            400
        )


    # Test 8

    def test_invalid_limit(self):

        self.authenticate(self.requester)

        response = self.generate_plan(
            limit=100
        )

        self.assertEqual(
            response.status_code,
            400
        )


    # Test 9

    def test_completed_request_denied(self):

        self.blood_request.status = 'Completed'

        self.blood_request.save()

        self.authenticate(self.requester)

        response = self.generate_plan()

        self.assertEqual(
            response.status_code,
            400
        )


    # Test 10

    def test_expired_request_denied(self):

        self.blood_request.required_date = (

            timezone.now() - timedelta(days=1)

        )

        self.blood_request.save()

        self.authenticate(self.requester)

        response = self.generate_plan()

        self.assertEqual(
            response.status_code,
            400
        )
     
    # Test 11   
    def test_deleted_request_denied(self):
    
        self.blood_request.active_status = False
        self.blood_request.save()

        self.authenticate(self.requester)

        response = self.generate_plan()

        self.assertEqual(
            response.status_code,
            404
        )
        
    # Test 12
    
    def test_missing_hospital_coordinates(self):

        self.hospital.latitude = None
        self.hospital.longitude = None
        self.hospital.save()

        self.authenticate(self.requester)

        response = self.generate_plan()

        self.assertEqual(
            response.status_code,
            400
        )
    
    # Test 13
    
    def test_no_matching_donors(self):

        self.donor.is_available = False
        self.donor.save()

        self.authenticate(self.requester)

        response = self.generate_plan()

        self.assertEqual(
            response.status_code,
            200
        )

        self.assertEqual(
            response.data['count'],
            0
        )
    
    # Test 14
    
    def test_unverified_hospital_denied(self):

        self.hospital_user.is_verified = False
        self.hospital_user.save()

        self.authenticate(self.hospital_user)

        response = self.generate_plan()

        self.assertEqual(
            response.status_code,
            403
        )
    
    # Test 15
    
    def test_zero_radius_denied(self):

        self.authenticate(self.requester)

        response = self.generate_plan(
            radius=0
        )

        self.assertEqual(
            response.status_code,
            400
        )
        
@override_settings(

    EMAIL_BACKEND=(
        'django.core.mail.backends.locmem.EmailBackend'
    ),

    DEFAULT_FROM_EMAIL='bloodlink@example.com',

    DONOR_ALERT_RADIUS_KM=10,

    DONOR_ALERT_LIMIT=20

)
class NotificationServiceTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.requester = Profile.objects.create_user(

            username='notificationrequester',

            email='requester@example.com',

            role=RoleChoices.REQUESTER

        )

        cls.hospital_user = Profile.objects.create_user(

            username='notificationhospital',

            email='hospital@example.com',

            role=RoleChoices.HOSPITAL,

            is_verified=True

        )

        cls.donor_user = Profile.objects.create_user(

            username='notificationdonor',

            email='donor@example.com',

            role=RoleChoices.DONOR,

            is_verified=True

        )

        cls.hospital = Hospital.objects.create(

            user=cls.hospital_user,

            name='Notification Test Hospital',

            registration_number='NOT-HOSP-001',

            contact_person='Test Coordinator',

            emergency_contact='9000000001',

            latitude='8.530000',

            longitude='76.940000'

        )

        cls.donor = DonorProfile.objects.create(

            user=cls.donor_user,

            blood_group='A+',

            date_of_birth=date(2000, 5, 15),

            weight=65,

            is_available=True,

            receive_emergency_emails=True,

            latitude='8.531000',

            longitude='76.940000'

        )

        cls.blood_request = BloodRequest.objects.create(

            requested_by=cls.requester,

            hospital=cls.hospital,

            patient_name='Private Test Patient',

            blood_group='A+',

            blood_component='Red Cells',

            units_required=2,

            urgency='Emergency',

            required_date=(
                timezone.now() + timedelta(days=2)
            ),

            contact_number='9000000099'

        )

    def setUp(self):

        mail.outbox = []

    def make_notification(self, **kwargs):

        data = {

            'user': self.donor_user,

            'title': 'Test Notification',

            'message': 'Test message',

            'notification_type': 'General',

            'event_key': 'test-event',

            'blood_request': self.blood_request

        }

        data.update(kwargs)

        return create_notification(**data)


    # Test 1

    def test_create_notification(self):

        notification, created = self.make_notification()

        self.assertTrue(created)

        self.assertFalse(notification.is_read)


    # Test 2

    def test_duplicate_notification_prevented(self):

        first, _ = self.make_notification()

        second, created = self.make_notification()

        self.assertFalse(created)

        self.assertEqual(first.pk, second.pk)

        self.assertEqual(Notification.objects.count(), 1)


    # Test 3

    def test_inactive_recipient_skipped(self):

        self.donor_user.is_active = False

        self.donor_user.save()

        notification, created = self.make_notification()

        self.assertIsNone(notification)

        self.assertFalse(created)


    # Test 4

    def test_emergency_notification_created(self):

        with self.captureOnCommitCallbacks(execute=True):

            count = notify_emergency_donors(
                self.blood_request
            )

        self.assertEqual(count, 1)

        self.assertEqual(Notification.objects.count(), 1)


    # Test 5

    def test_normal_request_skips_emergency_alert(self):

        self.blood_request.urgency = 'Normal'

        self.blood_request.save()

        count = notify_emergency_donors(
            self.blood_request
        )

        self.assertEqual(count, 0)


    # Test 6

    def test_expired_request_skipped(self):

        self.blood_request.required_date = (
            timezone.now() - timedelta(days=1)
        )

        self.blood_request.save()

        self.assertEqual(

            notify_emergency_donors(self.blood_request),

            0

        )


    # Test 7

    def test_unavailable_donor_skipped(self):

        self.donor.is_available = False

        self.donor.save()

        self.assertEqual(

            notify_emergency_donors(self.blood_request),

            0

        )


    # Test 8

    def test_unverified_donor_skipped(self):

        self.donor_user.is_verified = False

        self.donor_user.save()

        self.assertEqual(

            notify_emergency_donors(self.blood_request),

            0

        )


    # Test 9

    def test_wrong_blood_group_skipped(self):

        self.donor.blood_group = 'O+'

        self.donor.save()

        self.assertEqual(

            notify_emergency_donors(self.blood_request),

            0

        )


    # Test 10

    def test_emergency_duplicate_prevented(self):

        with self.captureOnCommitCallbacks(execute=True):

            first = notify_emergency_donors(
                self.blood_request
            )

            second = notify_emergency_donors(
                self.blood_request
            )

        self.assertEqual(first, 1)

        self.assertEqual(second, 0)

        self.assertEqual(len(mail.outbox), 1)


    # Test 11

    def test_email_consent_required(self):

        self.donor.receive_emergency_emails = False

        self.donor.save()

        with self.captureOnCommitCallbacks(execute=True):

            count = notify_emergency_donors(
                self.blood_request
            )

        self.assertEqual(count, 1)

        self.assertEqual(len(mail.outbox), 0)


    # Test 12

    def test_emergency_email_sent(self):

        with self.captureOnCommitCallbacks(execute=True):

            notify_emergency_donors(
                self.blood_request
            )

        self.assertEqual(len(mail.outbox), 1)

        notification = Notification.objects.get()

        self.assertTrue(notification.email_sent)

        self.assertIsNotNone(
            notification.email_attempted_at
        )


    # Test 13

    @patch(
        'blood.services.send_html_email',
        return_value=False
    )
    def test_email_failure_preserves_notification(
        self,
        mock_email
    ):

        with self.captureOnCommitCallbacks(execute=True):

            notify_emergency_donors(
                self.blood_request
            )

        notification = Notification.objects.get()

        self.assertFalse(notification.email_sent)

        self.assertTrue(notification.active_status)

        self.assertIsNotNone(
            notification.email_attempted_at
        )

        mock_email.assert_called_once()


    # Test 14

    def test_email_privacy(self):

        with self.captureOnCommitCallbacks(execute=True):

            notify_emergency_donors(
                self.blood_request
            )

        email = mail.outbox[0]

        content = email.body + email.alternatives[0][0]

        self.assertNotIn(
            'Private Test Patient',
            content
        )

        self.assertNotIn(
            '9000000099',
            content
        )

        self.assertNotIn(
            'notificationdonor',
            content
        )


    # Test 15

    def test_donor_response_notification(self):

        response = DonorResponse.objects.create(

            blood_request=self.blood_request,

            donor=self.donor,

            status='Accepted',

            responded_at=timezone.now()

        )

        with self.captureOnCommitCallbacks(execute=True):

            count = notify_donor_response(response)

        self.assertEqual(count, 2)

        self.assertEqual(

            Notification.objects.filter(

                notification_type='Donor Response'

            ).count(),

            2

        )


    # Test 16

    def test_status_notification(self):

        tracking = RequestTracking.objects.create(

            blood_request=self.blood_request,

            updated_by=self.hospital_user,

            previous_status='Pending',

            new_status='Accepted'

        )

        with self.captureOnCommitCallbacks(execute=True):

            count = notify_request_status(tracking)

        self.assertEqual(count, 1)

        self.assertTrue(

            Notification.objects.filter(

                user=self.requester,

                notification_type='Status Update'

            ).exists()

        )


    # Test 17

    def test_duplicate_email_attempt_prevented(self):

        with self.captureOnCommitCallbacks(execute=True):

            notify_emergency_donors(
                self.blood_request
            )

        notification = Notification.objects.get()

        result = deliver_notification_email(

            notification.pk,

            'emails/emergency_alert.html',

            {}

        )

        self.assertFalse(result)

        self.assertEqual(len(mail.outbox), 1)


    # Test 18

    def test_missing_hospital_coordinates(self):

        self.hospital.latitude = None

        self.hospital.longitude = None

        self.hospital.save()

        self.assertEqual(

            notify_emergency_donors(self.blood_request),

            0

        )


    # Test 19

    def test_unverified_hospital_skipped(self):

        self.hospital_user.is_verified = False

        self.hospital_user.save()

        self.assertEqual(

            notify_emergency_donors(self.blood_request),

            0

        )


    # Test 20

    def test_email_utility_invalid_recipient(self):

        result = send_html_email(

            recipient='invalid-email',

            subject='Test',

            context={},

            template='emails/emergency_alert.html'

        )

        self.assertFalse(result)

        self.assertEqual(len(mail.outbox), 0)
        
@override_settings(

    EMAIL_BACKEND=(
        'django.core.mail.backends.locmem.EmailBackend'
    )

)
class NotificationAPITests(APITestCase):

    @classmethod
    def setUpTestData(cls):

        cls.user = Profile.objects.create_user(

            username='notificationapiuser',

            role=RoleChoices.DONOR

        )

        cls.other_user = Profile.objects.create_user(

            username='notificationapiother',

            role=RoleChoices.REQUESTER

        )

        cls.notification = Notification.objects.create(

            user=cls.user,

            title='Test Notification',

            message='Test message',

            notification_type='General'

        )

        cls.second_notification = Notification.objects.create(

            user=cls.user,

            title='Second Notification',

            message='Another message',

            notification_type='Blood Request'

        )

        cls.other_notification = Notification.objects.create(

            user=cls.other_user,

            title='Private Notification',

            message='Private message',

            notification_type='General'

        )

    def authenticate(self, user=None):

        user = user or self.user

        token = issue_session_tokens(user)["access_token"]

        self.client.credentials(

            HTTP_AUTHORIZATION=f'Bearer {token}'

        )

    def detail_url(self):

        return reverse(

            'notification_detail',

            kwargs={'uuid': self.notification.uuid}

        )

    def read_url(self):

        return reverse(

            'notification_read_status',

            kwargs={'uuid': self.notification.uuid}

        )

    def delete_url(self):

        return reverse(

            'notification_delete',

            kwargs={'uuid': self.notification.uuid}

        )


    # Test 1

    def test_unauthenticated_access(self):

        response = self.client.get(

            reverse('notification_list')

        )

        self.assertEqual(response.status_code, 401)


    # Test 2

    def test_list_own_notifications(self):

        self.authenticate()

        response = self.client.get(

            reverse('notification_list')

        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data['count'], 2)


    # Test 3

    def test_other_user_notification_excluded(self):

        self.authenticate()

        response = self.client.get(

            reverse('notification_list')

        )

        uuids = [

            item['uuid']

            for item in response.data['results']

        ]

        self.assertNotIn(

            str(self.other_notification.uuid),

            uuids

        )


    # Test 4

    def test_notification_detail(self):

        self.authenticate()

        response = self.client.get(self.detail_url())

        self.assertEqual(response.status_code, 200)


    # Test 5

    def test_other_user_detail_denied(self):

        self.authenticate(self.other_user)

        response = self.client.get(self.detail_url())

        self.assertEqual(response.status_code, 404)


    # Test 6

    def test_mark_notification_read(self):

        self.authenticate()

        response = self.client.patch(

            self.read_url(),

            {'is_read': True},

            format='json'

        )

        self.assertEqual(response.status_code, 200)

        self.notification.refresh_from_db()

        self.assertTrue(self.notification.is_read)

        self.assertIsNotNone(self.notification.read_at)


    # Test 7

    def test_mark_notification_unread(self):

        self.notification.is_read = True

        self.notification.read_at = timezone.now()

        self.notification.save()

        self.authenticate()

        response = self.client.patch(

            self.read_url(),

            {'is_read': False},

            format='json'

        )

        self.assertEqual(response.status_code, 200)

        self.notification.refresh_from_db()

        self.assertFalse(self.notification.is_read)

        self.assertIsNone(self.notification.read_at)


    # Test 8

    def test_missing_read_status(self):

        self.authenticate()

        response = self.client.patch(

            self.read_url(),

            {},

            format='json'

        )

        self.assertEqual(response.status_code, 400)


    # Test 9

    def test_invalid_read_status(self):

        self.authenticate()

        response = self.client.patch(

            self.read_url(),

            {'is_read': 'invalid'},

            format='json'

        )

        self.assertEqual(response.status_code, 400)


    # Test 10

    def test_other_user_cannot_update(self):

        self.authenticate(self.other_user)

        response = self.client.patch(

            self.read_url(),

            {'is_read': True},

            format='json'

        )

        self.assertEqual(response.status_code, 404)


    # Test 11

    def test_unread_count(self):

        self.authenticate()

        response = self.client.get(

            reverse('notification_unread_count')

        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(

            response.data['unread_count'],

            2

        )


    # Test 12

    def test_mark_all_read(self):

        self.authenticate()

        response = self.client.patch(

            reverse('notification_mark_all_read')

        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(

            response.data['updated_count'],

            2

        )


    # Test 13

    def test_mark_all_preserves_other_user(self):

        self.authenticate()

        self.client.patch(

            reverse('notification_mark_all_read')

        )

        self.other_notification.refresh_from_db()

        self.assertFalse(

            self.other_notification.is_read

        )


    # Test 14

    def test_filter_unread_notifications(self):

        self.notification.is_read = True

        self.notification.save()

        self.authenticate()

        response = self.client.get(

            reverse('notification_list'),

            {'is_read': 'false'}

        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data['count'], 1)


    # Test 15

    def test_filter_notification_type(self):

        self.authenticate()

        response = self.client.get(

            reverse('notification_list'),

            {'notification_type': 'Blood Request'}

        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data['count'], 1)


    # Test 16

    def test_soft_delete_notification(self):

        self.authenticate()

        response = self.client.delete(self.delete_url())

        self.assertEqual(response.status_code, 204)

        self.notification.refresh_from_db()

        self.assertFalse(

            self.notification.active_status

        )


    # Test 17

    def test_deleted_notification_excluded(self):

        self.notification.active_status = False

        self.notification.save()

        self.authenticate()

        response = self.client.get(

            reverse('notification_list')

        )

        self.assertEqual(response.data['count'], 1)


    # Test 18

    def test_other_user_cannot_delete(self):

        self.authenticate(self.other_user)

        response = self.client.delete(self.delete_url())

        self.assertEqual(response.status_code, 404)


    # Test 19

    def test_notification_privacy(self):

        self.authenticate()

        response = self.client.get(self.detail_url())

        self.assertEqual(response.status_code, 200)

        for field in [

            'user',

            'email',

            'event_key',

            'email_attempted_at',

            'patient_name',

            'contact_number'

        ]:

            self.assertNotIn(field, response.data)


    # Test 20

    def test_notification_creation_not_allowed(self):

        self.authenticate()

        response = self.client.post(

            reverse('notification_list'),

            {

                'title': 'Fake notification',

                'message': 'Fake message'

            },

            format='json'

        )

        self.assertEqual(response.status_code, 405)
        
        # ==================================================
# PHASE 13 TEST FIXTURES
# ==================================================

class InstitutionTestMixin:

    @classmethod
    def setUpTestData(cls):

        cls.requester = Profile.objects.create_user(

            username='phase13requester',

            role=RoleChoices.REQUESTER

        )

        cls.donor = Profile.objects.create_user(

            username='phase13donor',

            role=RoleChoices.DONOR,

            is_verified=True

        )

        cls.hospital_user = Profile.objects.create_user(

            username='phase13hospital',

            role=RoleChoices.HOSPITAL,

            is_verified=True,

            city='Thiruvananthapuram',

            district='Thiruvananthapuram'

        )

        cls.bank_user = Profile.objects.create_user(

            username='phase13bank',

            role=RoleChoices.BLOOD_BANK,

            is_verified=True,

            city='Kollam',

            district='Kollam'

        )

        cls.new_hospital_user = Profile.objects.create_user(

            username='phase13newhospital',

            role=RoleChoices.HOSPITAL

        )

        cls.new_bank_user = Profile.objects.create_user(

            username='phase13newbank',

            role=RoleChoices.BLOOD_BANK

        )

        cls.admin_user = Profile.objects.create_superuser(

            username='phase13admin',

            email='admin@example.com',

            password='AdminTestPassword123!',

            role=RoleChoices.ADMIN,

            is_verified=True

        )

        cls.hospital = Hospital.objects.create(

            user=cls.hospital_user,

            name='Phase 13 Hospital',

            registration_number='PH13-HOSP-001',

            contact_person='Test Coordinator',

            emergency_contact='9000000001'

        )

        cls.blood_bank = BloodBank.objects.create(

            user=cls.bank_user,

            name='Phase 13 Blood Bank',

            license_number='PH13-BANK-001',

            contact_person='Test Coordinator',

            emergency_contact='9000000002'

        )

        cls.inventory = BloodInventory.objects.create(

            hospital=cls.hospital,

            blood_group='A+',

            blood_component='Red Cells',

            units_available=10,

            expiry_date=(
                timezone.localdate() + timedelta(days=30)
            ),

            batch_number='PH13-HOSP-BATCH-001'

        )

        cls.bank_inventory = BloodInventory.objects.create(

            blood_bank=cls.blood_bank,

            blood_group='A+',

            blood_component='Red Cells',

            units_available=15,

            expiry_date=(
                timezone.localdate() + timedelta(days=30)
            ),

            batch_number='PH13-BANK-BATCH-001'

        )

    def authenticate(self, user):

        token = issue_session_tokens(user)["access_token"]

        self.client.credentials(

            HTTP_AUTHORIZATION=f'Bearer {token}'

        )

    def hospital_data(self):

        return {

            'name': 'New Test Hospital',

            'registration_number': 'PH13-HOSP-NEW',

            'contact_person': 'Test Coordinator',

            'emergency_contact': '9000000003'

        }

    def bank_data(self):

        return {

            'name': 'New Test Blood Bank',

            'license_number': 'PH13-BANK-NEW',

            'contact_person': 'Test Coordinator',

            'emergency_contact': '9000000004'

        }

    def inventory_data(self, **kwargs):

        data = {

            'blood_group': 'A+',

            'blood_component': 'Red Cells',

            'units_available': 5,

            'expiry_date': (

                timezone.localdate() + timedelta(days=30)

            ).isoformat(),

            'batch_number': 'PH13-NEW-BATCH'

        }

        data.update(kwargs)

        return data

    def inventory_url(self, inventory=None):

        inventory = inventory or self.inventory

        return reverse(

            'inventory_detail',

            kwargs={'uuid': inventory.uuid}

        )
        
        # ==================================================
# INSTITUTION API TESTS - 20 TESTS
# ==================================================

class InstitutionAPITests(
    InstitutionTestMixin,
    APITestCase
):

    def test_unauthenticated_hospital_list(self):

        response = self.client.get(
            reverse('hospital_list_create')
        )

        self.assertEqual(response.status_code, 401)

    def test_hospital_registration(self):

        self.authenticate(self.new_hospital_user)

        response = self.client.post(

            reverse('hospital_list_create'),

            self.hospital_data(),

            format='json'

        )

        self.assertEqual(response.status_code, 201)

    def test_duplicate_hospital_profile(self):

        self.authenticate(self.hospital_user)

        response = self.client.post(

            reverse('hospital_list_create'),

            self.hospital_data(),

            format='json'

        )

        self.assertEqual(response.status_code, 400)

    def test_requester_cannot_register_hospital(self):

        self.authenticate(self.requester)

        response = self.client.post(

            reverse('hospital_list_create'),

            self.hospital_data(),

            format='json'

        )

        self.assertEqual(response.status_code, 403)

    def test_hospital_directory(self):

        self.authenticate(self.requester)

        response = self.client.get(
            reverse('hospital_list_create')
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data['count'], 1)

    def test_unverified_hospital_hidden(self):

        self.hospital_user.is_verified = False

        self.hospital_user.save()

        self.authenticate(self.requester)

        response = self.client.get(
            reverse('hospital_list_create')
        )

        self.assertEqual(response.data['count'], 0)

    def test_hospital_detail(self):

        self.authenticate(self.requester)

        response = self.client.get(

            reverse(

                'hospital_detail',

                kwargs={'uuid': self.hospital.uuid}

            )

        )

        self.assertEqual(response.status_code, 200)

    def test_hospital_detail_privacy(self):

        self.authenticate(self.requester)

        response = self.client.get(

            reverse(

                'hospital_detail',

                kwargs={'uuid': self.hospital.uuid}

            )

        )

        self.assertEqual(response.status_code, 200)

        for field in [

            'user',

            'registration_number',

            'contact_person',

            'latitude',

            'longitude'

        ]:

            self.assertNotIn(field, response.data)

    def test_own_hospital_profile(self):

        self.authenticate(self.hospital_user)

        response = self.client.get(
            reverse('hospital_me')
        )

        self.assertEqual(response.status_code, 200)

    def test_update_hospital_profile(self):

        self.authenticate(self.hospital_user)

        response = self.client.patch(

            reverse('hospital_me'),

            {'contact_person': 'Updated Coordinator'},

            format='json'

        )

        self.assertEqual(response.status_code, 200)

    def test_hospital_registration_number_immutable(self):

        self.authenticate(self.hospital_user)

        response = self.client.patch(

            reverse('hospital_me'),

            {'registration_number': 'CHANGED'},

            format='json'

        )

        self.assertEqual(response.status_code, 400)

    def test_blood_bank_registration(self):

        self.authenticate(self.new_bank_user)

        response = self.client.post(

            reverse('blood_bank_list_create'),

            self.bank_data(),

            format='json'

        )

        self.assertEqual(response.status_code, 201)

    def test_duplicate_blood_bank_profile(self):

        self.authenticate(self.bank_user)

        response = self.client.post(

            reverse('blood_bank_list_create'),

            self.bank_data(),

            format='json'

        )

        self.assertEqual(response.status_code, 400)

    def test_donor_cannot_register_blood_bank(self):

        self.authenticate(self.donor)

        response = self.client.post(

            reverse('blood_bank_list_create'),

            self.bank_data(),

            format='json'

        )

        self.assertEqual(response.status_code, 403)

    def test_blood_bank_directory(self):

        self.authenticate(self.requester)

        response = self.client.get(
            reverse('blood_bank_list_create')
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data['count'], 1)

    def test_unverified_blood_bank_hidden(self):

        self.bank_user.is_verified = False

        self.bank_user.save()

        self.authenticate(self.requester)

        response = self.client.get(
            reverse('blood_bank_list_create')
        )

        self.assertEqual(response.data['count'], 0)

    def test_own_blood_bank_profile(self):

        self.authenticate(self.bank_user)

        response = self.client.get(
            reverse('blood_bank_me')
        )

        self.assertEqual(response.status_code, 200)

    def test_update_blood_bank_profile(self):

        self.authenticate(self.bank_user)

        response = self.client.patch(

            reverse('blood_bank_me'),

            {'contact_person': 'Updated Coordinator'},

            format='json'

        )

        self.assertEqual(response.status_code, 200)

    def test_blood_bank_license_immutable(self):

        self.authenticate(self.bank_user)

        response = self.client.patch(

            reverse('blood_bank_me'),

            {'license_number': 'CHANGED'},

            format='json'

        )

        self.assertEqual(response.status_code, 400)

    def test_verify_hospital_without_profile_denied(self):

        self.authenticate(self.admin_user)

        response = self.client.patch(

            reverse(

                'account_verification',

                kwargs={'pk': self.new_hospital_user.pk}

            ),

            {'is_verified': True},

            format='json'

        )

        self.assertEqual(response.status_code, 400)
        
        # ==================================================
# BLOOD INVENTORY API TESTS - 20 TESTS
# ==================================================

class BloodInventoryAPITests(
    InstitutionTestMixin,
    APITestCase
):

    def create_inventory(self, **kwargs):

        return self.client.post(

            reverse('inventory_list_create'),

            self.inventory_data(**kwargs),

            format='json'

        )

    def test_unauthenticated_inventory_access(self):

        response = self.client.get(
            reverse('inventory_list_create')
        )

        self.assertEqual(response.status_code, 401)

    def test_hospital_create_inventory(self):

        self.authenticate(self.hospital_user)

        response = self.create_inventory()

        self.assertEqual(response.status_code, 201)

    def test_blood_bank_create_inventory(self):

        self.authenticate(self.bank_user)

        response = self.create_inventory()

        self.assertEqual(response.status_code, 201)

    def test_unverified_institution_denied(self):

        self.hospital_user.is_verified = False

        self.hospital_user.save()

        self.authenticate(self.hospital_user)

        response = self.create_inventory()

        self.assertEqual(response.status_code, 403)

    def test_requester_create_denied(self):

        self.authenticate(self.requester)

        response = self.create_inventory()

        self.assertEqual(response.status_code, 403)

    def test_admin_create_denied(self):

        self.authenticate(self.admin_user)

        response = self.create_inventory()

        self.assertEqual(response.status_code, 403)

    def test_duplicate_batch_denied(self):

        self.authenticate(self.hospital_user)

        response = self.create_inventory(

            batch_number=self.inventory.batch_number

        )

        self.assertEqual(response.status_code, 400)

    def test_expired_batch_denied(self):

        self.authenticate(self.hospital_user)

        response = self.create_inventory(

            expiry_date=(

                timezone.localdate() - timedelta(days=1)

            ).isoformat()

        )

        self.assertEqual(response.status_code, 400)

    def test_negative_units_denied(self):

        self.authenticate(self.hospital_user)

        response = self.create_inventory(
            units_available=-1
        )

        self.assertEqual(response.status_code, 400)

    def test_hospital_own_inventory_list(self):

        self.authenticate(self.hospital_user)

        response = self.client.get(
            reverse('inventory_list_create')
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data['count'], 1)

    def test_admin_inventory_list(self):

        self.authenticate(self.admin_user)

        response = self.client.get(
            reverse('inventory_list_create')
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data['count'], 2)

    def test_inventory_detail(self):

        self.authenticate(self.hospital_user)

        response = self.client.get(
            self.inventory_url()
        )

        self.assertEqual(response.status_code, 200)

    def test_other_institution_detail_denied(self):

        self.authenticate(self.bank_user)

        response = self.client.get(
            self.inventory_url()
        )

        self.assertEqual(response.status_code, 404)

    def test_update_units(self):

        self.authenticate(self.hospital_user)

        response = self.client.patch(

            self.inventory_url(),

            {'units_available': 7},

            format='json'

        )

        self.assertEqual(response.status_code, 200)

        self.inventory.refresh_from_db()

        self.assertEqual(
            self.inventory.units_available,
            7
        )

    def test_batch_number_immutable(self):

        self.authenticate(self.hospital_user)

        response = self.client.patch(

            self.inventory_url(),

            {'batch_number': 'CHANGED'},

            format='json'

        )

        self.assertEqual(response.status_code, 400)

    def test_expiry_date_immutable(self):

        self.authenticate(self.hospital_user)

        response = self.client.patch(

            self.inventory_url(),

            {

                'expiry_date': (

                    timezone.localdate() + timedelta(days=60)

                ).isoformat()

            },

            format='json'

        )

        self.assertEqual(response.status_code, 400)

    def test_other_institution_update_denied(self):

        self.authenticate(self.bank_user)

        response = self.client.patch(

            self.inventory_url(),

            {'units_available': 100},

            format='json'

        )

        self.assertEqual(response.status_code, 404)

    def test_soft_delete_inventory(self):

        self.authenticate(self.hospital_user)

        response = self.client.delete(
            self.inventory_url()
        )

        self.assertEqual(response.status_code, 204)

        self.inventory.refresh_from_db()

        self.assertFalse(
            self.inventory.active_status
        )

    def test_deleted_inventory_hidden(self):

        self.inventory.active_status = False

        self.inventory.save()

        self.authenticate(self.hospital_user)

        response = self.client.get(
            self.inventory_url()
        )

        self.assertEqual(response.status_code, 404)

    def test_inventory_summary(self):

        self.authenticate(self.hospital_user)

        response = self.client.get(
            reverse('inventory_summary')
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(

            response.data['available_units'],

            10

        )
        
        # ==================================================
# BLOOD STOCK SEARCH TESTS - 10 TESTS
# ==================================================

class BloodStockSearchTests(
    InstitutionTestMixin,
    APITestCase
):

    def search(self, **kwargs):

        data = {'blood_group': 'A+'}

        data.update(kwargs)

        return self.client.get(

            reverse('blood_stock_search'),

            data

        )

    def test_public_stock_search(self):

        self.authenticate(self.requester)

        response = self.search()

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data['count'], 2)

    def test_missing_blood_group(self):

        self.authenticate(self.requester)

        response = self.client.get(
            reverse('blood_stock_search')
        )

        self.assertEqual(response.status_code, 400)

    def test_invalid_blood_group(self):

        self.authenticate(self.requester)

        response = self.search(
            blood_group='X'
        )

        self.assertEqual(response.status_code, 400)

    def test_expired_stock_excluded(self):

        self.inventory.expiry_date = (

            timezone.localdate() - timedelta(days=1)

        )

        self.inventory.save()

        self.authenticate(self.requester)

        response = self.search()

        self.assertEqual(response.data['count'], 1)

    def test_zero_stock_excluded(self):

        self.inventory.units_available = 0

        self.inventory.save()

        self.authenticate(self.requester)

        response = self.search()

        self.assertEqual(response.data['count'], 1)

    def test_unverified_institution_excluded(self):

        self.hospital_user.is_verified = False

        self.hospital_user.save()

        self.authenticate(self.requester)

        response = self.search()

        self.assertEqual(response.data['count'], 1)

    def test_city_filter(self):

        self.authenticate(self.requester)

        response = self.search(
            city='Thiruvananthapuram'
        )

        self.assertEqual(response.data['count'], 1)

        self.assertEqual(

            response.data['results'][0]['institution_type'],

            'Hospital'

        )

    def test_minimum_units_filter(self):

        self.authenticate(self.requester)

        response = self.search(
            min_units=12
        )

        self.assertEqual(response.data['count'], 1)

        self.assertEqual(

            response.data['results'][0]['units_available'],

            15

        )

    def test_stock_aggregation(self):

        BloodInventory.objects.create(

            hospital=self.hospital,

            blood_group='A+',

            blood_component='Red Cells',

            units_available=5,

            expiry_date=(

                timezone.localdate() + timedelta(days=20)

            ),

            batch_number='AGGREGATE-TEST-001'

        )

        self.authenticate(self.requester)

        response = self.search(
            institution_type='Hospital'
        )

        self.assertEqual(response.data['count'], 1)

        self.assertEqual(

            response.data['results'][0]['units_available'],

            15

        )

    def test_public_stock_privacy(self):

        self.authenticate(self.requester)

        response = self.search()

        self.assertEqual(response.status_code, 200)

        for result in response.data['results']:

            for field in [

                'batch_number',

                'expiry_date',

                'user',

                'email',

                'registration_number',

                'license_number',

                'latitude',

                'longitude'

            ]:

                self.assertNotIn(field, result)

            self.assertTrue(

                result['medical_verification_required']

            )
            
  # ==================================================
# PHASE 14 TEST FIXTURES
# ==================================================

class DonationTestMixin:

    @classmethod
    def setUpTestData(cls):

        cls.requester = Profile.objects.create_user(

            username='phase14requester',

            role=RoleChoices.REQUESTER

        )

        cls.donor_user = Profile.objects.create_user(

            username='phase14donor',

            role=RoleChoices.DONOR,

            is_verified=True

        )

        cls.other_donor = Profile.objects.create_user(

            username='phase14otherdonor',

            role=RoleChoices.DONOR,

            is_verified=True

        )

        cls.hospital_user = Profile.objects.create_user(

            username='phase14hospital',

            role=RoleChoices.HOSPITAL,

            is_verified=True

        )

        cls.bank_user = Profile.objects.create_user(

            username='phase14bank',

            role=RoleChoices.BLOOD_BANK,

            is_verified=True

        )

        cls.admin_user = Profile.objects.create_superuser(

            username='phase14admin',

            email='phase14admin@example.com',

            password='TestAdminPassword123!',

            role=RoleChoices.ADMIN,

            is_verified=True

        )

        cls.hospital = Hospital.objects.create(

            user=cls.hospital_user,

            name='Phase 14 Hospital',

            registration_number='PH14-HOSP-001',

            contact_person='Test Coordinator',

            emergency_contact='9000000001'

        )

        cls.bank = BloodBank.objects.create(

            user=cls.bank_user,

            name='Phase 14 Blood Bank',

            license_number='PH14-BANK-001',

            contact_person='Test Coordinator',

            emergency_contact='9000000002'

        )

        cls.donor = DonorProfile.objects.create(

            user=cls.donor_user,

            blood_group='A+',

            date_of_birth=date(2000, 5, 15),

            weight=65,

            is_available=True

        )

        cls.blood_request = BloodRequest.objects.create(

            requested_by=cls.requester,

            hospital=cls.hospital,

            patient_name='Private Test Patient',

            blood_group='A+',

            blood_component='Red Cells',

            units_required=2,

            urgency='Normal',

            required_date=timezone.now() + timedelta(days=2),

            contact_number='9000000099',

            status='In Progress'

        )

        cls.response = DonorResponse.objects.create(

            donor=cls.donor,

            blood_request=cls.blood_request,

            status='Accepted',

            responded_at=timezone.now()

        )

    def authenticate(self, user):

        token = issue_session_tokens(user)["access_token"]

        self.client.credentials(

            HTTP_AUTHORIZATION=f'Bearer {token}'

        )

    def schedule_data(self, **kwargs):

        data = {

            'donor_uuid': str(self.donor.uuid),

            'blood_request_uuid': str(
                self.blood_request.uuid
            ),

            'blood_component': 'Red Cells',

            'units_donated': 1,

            'donation_date': timezone.localdate().isoformat()

        }

        data.update(kwargs)

        return data

    def schedule(self, **kwargs):

        return self.client.post(

            reverse('donation_list_create'),

            self.schedule_data(**kwargs),

            format='json'

        )

    def make_donation(self, completed=False):

        return Donation.objects.create(

            donor=self.donor,

            blood_request=self.blood_request,

            hospital=self.hospital,

            blood_group='A+',

            blood_component='Red Cells',

            units_donated=1,

            donation_date=timezone.localdate(),

            status='Completed' if completed else 'Scheduled',

            verified_by=(
                self.hospital_user if completed else None
            ),

            verified_at=(
                timezone.now() if completed else None
            )

        )

    def complete(self, donation, **kwargs):

        data = {

            'donation_date': timezone.localdate().isoformat(),

            'units_donated': 1,

            'medical_screening_confirmed': True

        }

        data.update(kwargs)

        return self.client.patch(

            reverse(

                'donation_complete',

                kwargs={'uuid': donation.uuid}

            ),

            data,

            format='json'

        )

    def cancel(self, donation):

        return self.client.patch(

            reverse(

                'donation_cancel',

                kwargs={'uuid': donation.uuid}

            ),

            {'remarks': 'Test cancellation'},

            format='json'

        )

    def fulfill(self, donation, **kwargs):

        data = {

            'donation_uuid': str(donation.uuid),

            'units_fulfilled': 1,

            'blood_release_confirmed': True

        }

        data.update(kwargs)

        return self.client.post(

            reverse(

                'request_fulfillment_create',

                kwargs={'uuid': self.blood_request.uuid}

            ),

            data,

            format='json'

        )
        
        # ==================================================
# DONATION SCHEDULING TESTS - 15 TESTS
# ==================================================

class DonationSchedulingTests(
    DonationTestMixin,
    APITestCase
):

    def test_unauthenticated_schedule(self):

        self.assertEqual(
            self.schedule().status_code,
            401
        )

    def test_hospital_schedule(self):

        self.authenticate(self.hospital_user)

        self.assertEqual(
            self.schedule().status_code,
            201
        )

    def test_blood_bank_standalone_schedule(self):

        self.authenticate(self.bank_user)

        self.assertEqual(

            self.schedule(
                blood_request_uuid=None
            ).status_code,

            201

        )

    def test_requester_schedule_denied(self):

        self.authenticate(self.requester)

        self.assertEqual(
            self.schedule().status_code,
            403
        )

    def test_donor_schedule_denied(self):

        self.authenticate(self.donor_user)

        self.assertEqual(
            self.schedule().status_code,
            403
        )

    def test_unverified_hospital_denied(self):

        self.hospital_user.is_verified = False

        self.hospital_user.save()

        self.authenticate(self.hospital_user)

        self.assertEqual(
            self.schedule().status_code,
            403
        )

    def test_unavailable_donor_denied(self):

        self.donor.is_available = False

        self.donor.save()

        self.authenticate(self.hospital_user)

        self.assertEqual(
            self.schedule().status_code,
            400
        )

    def test_unverified_donor_denied(self):

        self.donor_user.is_verified = False

        self.donor_user.save()

        self.authenticate(self.hospital_user)

        self.assertEqual(
            self.schedule().status_code,
            404
        )

    def test_wrong_blood_group_denied(self):

        self.donor.blood_group = 'O+'

        self.donor.save()

        self.authenticate(self.hospital_user)

        self.assertEqual(
            self.schedule().status_code,
            400
        )

    def test_wrong_component_denied(self):

        self.authenticate(self.hospital_user)

        self.assertEqual(

            self.schedule(
                blood_component='Plasma'
            ).status_code,

            400

        )

    def test_missing_accepted_response(self):

        self.response.status = 'Rejected'

        self.response.save()

        self.authenticate(self.hospital_user)

        self.assertEqual(
            self.schedule().status_code,
            400
        )

    def test_duplicate_schedule_denied(self):

        self.make_donation()

        self.authenticate(self.hospital_user)

        self.assertEqual(
            self.schedule().status_code,
            400
        )

    def test_past_date_denied(self):

        self.authenticate(self.hospital_user)

        response = self.schedule(

            donation_date=(

                timezone.localdate() - timedelta(days=1)

            ).isoformat()

        )

        self.assertEqual(response.status_code, 400)

    def test_invalid_uuid_denied(self):

        self.authenticate(self.hospital_user)

        self.assertEqual(

            self.schedule(
                donor_uuid='invalid-uuid'
            ).status_code,

            400

        )

    def test_expired_request_denied(self):

        self.blood_request.required_date = (

            timezone.now() - timedelta(days=1)

        )

        self.blood_request.save()

        self.authenticate(self.hospital_user)

        self.assertEqual(
            self.schedule().status_code,
            400
        )
        
        # ==================================================
# DONATION LIFECYCLE TESTS - 15 TESTS
# ==================================================

class DonationLifecycleTests(
    DonationTestMixin,
    APITestCase
):

    def test_complete_donation(self):

        donation = self.make_donation()

        self.authenticate(self.hospital_user)

        self.assertEqual(

            self.complete(donation).status_code,

            200

        )

        donation.refresh_from_db()

        self.assertEqual(donation.status, 'Completed')

    def test_completion_sets_verifier(self):

        donation = self.make_donation()

        self.authenticate(self.hospital_user)

        self.complete(donation)

        donation.refresh_from_db()

        self.assertEqual(

            donation.verified_by_id,

            self.hospital_user.pk

        )

        self.assertIsNotNone(donation.verified_at)

    def test_completion_updates_last_donation(self):

        donation = self.make_donation()

        self.authenticate(self.hospital_user)

        self.complete(donation)

        self.donor.refresh_from_db()

        self.assertEqual(

            self.donor.last_donation_date,

            timezone.localdate()

        )

    def test_completion_disables_availability(self):

        donation = self.make_donation()

        self.authenticate(self.hospital_user)

        self.complete(donation)

        self.donor.refresh_from_db()

        self.assertFalse(self.donor.is_available)

    def test_screening_required(self):

        donation = self.make_donation()

        self.authenticate(self.hospital_user)

        response = self.complete(

            donation,

            medical_screening_confirmed=False

        )

        self.assertEqual(response.status_code, 400)

    def test_future_completion_date_denied(self):

        donation = self.make_donation()

        self.authenticate(self.hospital_user)

        response = self.complete(

            donation,

            donation_date=(

                timezone.localdate() + timedelta(days=1)

            ).isoformat()

        )

        self.assertEqual(response.status_code, 400)

    def test_duplicate_completion_denied(self):

        donation = self.make_donation(
            completed=True
        )

        self.authenticate(self.hospital_user)

        self.assertEqual(

            self.complete(donation).status_code,

            400

        )

    def test_other_institution_completion_denied(self):

        donation = self.make_donation()

        self.authenticate(self.bank_user)

        self.assertEqual(

            self.complete(donation).status_code,

            404

        )

    def test_donor_completion_denied(self):

        donation = self.make_donation()

        self.authenticate(self.donor_user)

        self.assertEqual(

            self.complete(donation).status_code,

            403

        )

    def test_cancel_donation(self):

        donation = self.make_donation()

        self.authenticate(self.hospital_user)

        self.assertEqual(

            self.cancel(donation).status_code,

            200

        )

        donation.refresh_from_db()

        self.assertEqual(donation.status, 'Cancelled')

    def test_cancel_completed_denied(self):

        donation = self.make_donation(
            completed=True
        )

        self.authenticate(self.hospital_user)

        self.assertEqual(

            self.cancel(donation).status_code,

            400

        )

    def test_cancelled_completion_denied(self):

        donation = self.make_donation()

        donation.status = 'Cancelled'

        donation.save()

        self.authenticate(self.hospital_user)

        self.assertEqual(

            self.complete(donation).status_code,

            400

        )

    def test_cancellation_preserves_donor_date(self):

        donation = self.make_donation()

        self.authenticate(self.hospital_user)

        self.cancel(donation)

        self.donor.refresh_from_db()

        self.assertIsNone(self.donor.last_donation_date)

    def test_invalid_units_denied(self):

        donation = self.make_donation()

        self.authenticate(self.hospital_user)

        self.assertEqual(

            self.complete(
                donation,
                units_donated=0
            ).status_code,

            400

        )

    def test_bank_can_complete_own_donation(self):

        donation = self.make_donation()

        donation.hospital = None

        donation.blood_bank = self.bank

        donation.blood_request = None

        donation.save()

        self.authenticate(self.bank_user)

        self.assertEqual(

            self.complete(donation).status_code,

            200

        )
        
        # ==================================================
# DONATION HISTORY TESTS - 10 TESTS
# ==================================================

class DonationHistoryTests(
    DonationTestMixin,
    APITestCase
):

    def detail_url(self, donation):

        return reverse(

            'donation_detail',

            kwargs={'uuid': donation.uuid}

        )

    def test_donor_own_history(self):

        self.make_donation()

        self.authenticate(self.donor_user)

        response = self.client.get(
            reverse('donation_list_create')
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data['count'], 1)

    def test_other_donor_history_hidden(self):

        self.make_donation()

        self.authenticate(self.other_donor)

        response = self.client.get(
            reverse('donation_list_create')
        )

        self.assertEqual(response.data['count'], 0)

    def test_hospital_history(self):

        self.make_donation()

        self.authenticate(self.hospital_user)

        response = self.client.get(
            reverse('donation_list_create')
        )

        self.assertEqual(response.data['count'], 1)

    def test_admin_history(self):

        self.make_donation()

        self.authenticate(self.admin_user)

        response = self.client.get(
            reverse('donation_list_create')
        )

        self.assertEqual(response.data['count'], 1)

    def test_requester_history_denied(self):

        self.authenticate(self.requester)

        response = self.client.get(
            reverse('donation_list_create')
        )

        self.assertEqual(response.status_code, 403)

    def test_other_institution_detail_hidden(self):

        donation = self.make_donation()

        self.authenticate(self.bank_user)

        response = self.client.get(
            self.detail_url(donation)
        )

        self.assertEqual(response.status_code, 404)

    def test_donation_privacy(self):

        donation = self.make_donation()

        self.authenticate(self.donor_user)

        response = self.client.get(
            self.detail_url(donation)
        )

        self.assertEqual(response.status_code, 200)

        for field in [

            'patient_name',

            'contact_number',

            'verified_by',

            'remarks',

            'email'

        ]:

            self.assertNotIn(field, response.data)

    def test_donation_summary(self):

        self.make_donation(
            completed=True
        )

        self.authenticate(self.donor_user)

        response = self.client.get(
            reverse('donation_summary')
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(

            response.data['completed_donations'],

            1

        )

        self.assertEqual(

            response.data['total_verified_units'],

            1

        )

    def test_eligibility_information(self):

        self.authenticate(self.donor_user)

        response = self.client.get(
            reverse('donor_eligibility')
        )

        self.assertEqual(response.status_code, 200)

        self.assertTrue(

            response.data['medical_verification_required']

        )

        self.assertEqual(

            response.data['eligibility_status'],

            'Medical Assessment Required'

        )

    def test_eligibility_requester_denied(self):

        self.authenticate(self.requester)

        response = self.client.get(
            reverse('donor_eligibility')
        )

        self.assertEqual(response.status_code, 403)
        
        # ==================================================
# BLOOD FULFILLMENT TESTS - 10 TESTS
# ==================================================

class BloodFulfillmentTests(
    DonationTestMixin,
    APITestCase
):

    def test_partial_fulfillment(self):

        donation = self.make_donation(
            completed=True
        )

        self.authenticate(self.hospital_user)

        response = self.fulfill(donation)

        self.assertEqual(response.status_code, 201)

        self.assertEqual(

            response.data['units_remaining'],

            1

        )

        self.blood_request.refresh_from_db()

        self.assertEqual(

            self.blood_request.status,

            'In Progress'

        )

    def test_full_fulfillment_completes_request(self):

        donation = self.make_donation(
            completed=True
        )

        donation.units_donated = 2

        donation.save()

        self.authenticate(self.hospital_user)

        response = self.fulfill(

            donation,

            units_fulfilled=2

        )

        self.assertEqual(response.status_code, 201)

        self.blood_request.refresh_from_db()

        self.assertEqual(

            self.blood_request.status,

            'Completed'

        )

    def test_duplicate_fulfillment_denied(self):

        donation = self.make_donation(
            completed=True
        )

        self.authenticate(self.hospital_user)

        self.assertEqual(

            self.fulfill(donation).status_code,

            201

        )

        self.assertEqual(

            self.fulfill(donation).status_code,

            400

        )

    def test_uncompleted_donation_denied(self):

        donation = self.make_donation()

        self.authenticate(self.hospital_user)

        self.assertEqual(

            self.fulfill(donation).status_code,

            400

        )

    def test_units_exceed_donation_denied(self):

        donation = self.make_donation(
            completed=True
        )

        self.authenticate(self.hospital_user)

        self.assertEqual(

            self.fulfill(

                donation,

                units_fulfilled=2

            ).status_code,

            400

        )

    def test_units_exceed_request_denied(self):

        donation = self.make_donation(
            completed=True
        )

        donation.units_donated = 3

        donation.save()

        self.authenticate(self.hospital_user)

        self.assertEqual(

            self.fulfill(

                donation,

                units_fulfilled=3

            ).status_code,

            400

        )

    def test_bank_fulfillment_denied(self):

        donation = self.make_donation(
            completed=True
        )

        self.authenticate(self.bank_user)

        self.assertEqual(

            self.fulfill(donation).status_code,

            403

        )

    def test_release_confirmation_required(self):

        donation = self.make_donation(
            completed=True
        )

        self.authenticate(self.hospital_user)

        self.assertEqual(

            self.fulfill(

                donation,

                blood_release_confirmed=False

            ).status_code,

            400

        )

    def test_completion_creates_tracking(self):

        donation = self.make_donation(
            completed=True
        )

        donation.units_donated = 2

        donation.save()

        self.authenticate(self.hospital_user)

        response = self.fulfill(

            donation,

            units_fulfilled=2

        )

        self.assertEqual(response.status_code, 201)

        self.assertTrue(

            RequestTracking.objects.filter(

                blood_request=self.blood_request,

                previous_status='In Progress',

                new_status='Completed'

            ).exists()

        )

    def test_fulfillment_summary(self):

        donation = self.make_donation(
            completed=True
        )

        self.authenticate(self.hospital_user)

        self.fulfill(donation)

        self.authenticate(self.requester)

        response = self.client.get(

            reverse(

                'request_fulfillment_summary',

                kwargs={

                    'uuid': self.blood_request.uuid

                }

            )

        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(

            response.data['units_fulfilled'],

            1

        )

        self.assertEqual(

            response.data['fulfillment_percentage'],

            50.0

        )
        
                  
                  
                  # ==================================================
# PHASE 15 TEST FIXTURES
# ==================================================

class AdminDashboardTestMixin:

    @classmethod
    def setUpTestData(cls):

        cls.admin_user = Profile.objects.create_superuser(

            username='phase15admin',

            email='phase15admin@example.com',

            password='TestAdminPassword123!',

            role=RoleChoices.ADMIN,

            is_verified=True

        )

        cls.requester = Profile.objects.create_user(

            username='phase15requester',

            role=RoleChoices.REQUESTER,

            city='Thiruvananthapuram'

        )

        cls.donor_user = Profile.objects.create_user(

            username='phase15donor',

            role=RoleChoices.DONOR,

            is_verified=True,

            city='Thiruvananthapuram'

        )

        cls.hospital_user = Profile.objects.create_user(

            username='phase15hospital',

            role=RoleChoices.HOSPITAL,

            is_verified=True,

            city='Thiruvananthapuram'

        )

        cls.bank_user = Profile.objects.create_user(

            username='phase15bank',

            role=RoleChoices.BLOOD_BANK,

            is_verified=True,

            city='Kollam'

        )

        cls.donor = DonorProfile.objects.create(

            user=cls.donor_user,

            blood_group='A+',

            date_of_birth=date(2000, 5, 15),

            weight=65,

            is_available=True

        )

        cls.hospital = Hospital.objects.create(

            user=cls.hospital_user,

            name='Phase 15 Hospital',

            registration_number='PH15-HOSP-001',

            contact_person='Test Coordinator',

            emergency_contact='9000000001'

        )

        cls.bank = BloodBank.objects.create(

            user=cls.bank_user,

            name='Phase 15 Blood Bank',

            license_number='PH15-BANK-001',

            contact_person='Test Coordinator',

            emergency_contact='9000000002'

        )

        cls.blood_request = BloodRequest.objects.create(

            requested_by=cls.requester,

            hospital=cls.hospital,

            patient_name='Private Test Patient',

            blood_group='A+',

            blood_component='Red Cells',

            units_required=2,

            urgency='Emergency',

            required_date=timezone.now() + timedelta(days=2),

            contact_number='9000000003'

        )

        cls.inventory = BloodInventory.objects.create(

            hospital=cls.hospital,

            blood_group='A+',

            blood_component='Red Cells',

            units_available=10,

            expiry_date=timezone.localdate() + timedelta(days=30),

            batch_number='PH15-BATCH-001'

        )

        cls.donation = Donation.objects.create(

            donor=cls.donor,

            hospital=cls.hospital,

            blood_group='A+',

            blood_component='Red Cells',

            units_donated=1,

            donation_date=timezone.localdate(),

            status='Completed',

            verified_by=cls.hospital_user,

            verified_at=timezone.now()

        )

        cls.report = Report.objects.create(

            reported_by=cls.requester,

            title='Phase 15 Test Report',

            description='Testing the report review workflow.',

            status='Pending'

        )

    def authenticate(self, user):

        token = issue_session_tokens(user)["access_token"]

        self.client.credentials(

            HTTP_AUTHORIZATION=f'Bearer {token}'

        )

    def analytics(self, section, **filters):

        return self.client.get(

            reverse(

                'admin_analytics',

                kwargs={'section': section}

            ),

            filters

        )

    def submit(self, **kwargs):

        data = {

            'title': 'Demonstration report',

            'description': 'This is a valid demonstration report.'

        }

        data.update(kwargs)

        return self.client.post(

            reverse('report_list_create'),

            data,

            format='json'

        )

    def review(self, status_value, **kwargs):

        data = {

            'status': status_value,

            'admin_remarks': 'Administrative test review.'

        }

        data.update(kwargs)

        return self.client.patch(

            reverse(

                'admin_report_review',

                kwargs={'uuid': self.report.uuid}

            ),

            data,

            format='json'

        )
        
        # ==================================================
# ADMIN DASHBOARD TESTS - 20 TESTS
# ==================================================

class AdminDashboardTests(
    AdminDashboardTestMixin,
    APITestCase
):

    def test_admin_dashboard(self):

        self.authenticate(self.admin_user)

        response = self.client.get(
            reverse('admin_dashboard')
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn('dashboard', response.data)

    def test_unauthenticated_dashboard(self):

        response = self.client.get(
            reverse('admin_dashboard')
        )

        self.assertEqual(response.status_code, 401)

    def test_donor_dashboard_denied(self):

        self.authenticate(self.donor_user)

        response = self.client.get(
            reverse('admin_dashboard')
        )

        self.assertEqual(response.status_code, 403)

    def test_hospital_dashboard_denied(self):

        self.authenticate(self.hospital_user)

        response = self.client.get(
            reverse('admin_dashboard')
        )

        self.assertEqual(response.status_code, 403)

    def test_user_statistics(self):

        self.authenticate(self.admin_user)

        response = self.analytics('users')

        self.assertEqual(response.status_code, 200)

        self.assertEqual(

            response.data['statistics']['total_users'],

            5

        )

    def test_user_role_filter(self):

        self.authenticate(self.admin_user)

        response = self.analytics(

            'users',

            role='Hospital'

        )

        self.assertEqual(

            response.data['statistics']['total_users'],

            1

        )

    def test_institution_statistics(self):

        self.authenticate(self.admin_user)

        response = self.analytics('institutions')

        self.assertEqual(

            response.data['statistics']['hospitals'][
                'verified_institutions'
            ],

            1

        )

    def test_donor_statistics(self):

        self.authenticate(self.admin_user)

        response = self.analytics('donors')

        self.assertEqual(

            response.data['statistics']['available_donors'],

            1

        )

    def test_donor_blood_group_filter(self):

        self.authenticate(self.admin_user)

        response = self.analytics(

            'donors',

            blood_group='O-'

        )

        self.assertEqual(

            response.data['statistics']['total_donors'],

            0

        )

    def test_donor_city_filter(self):

        self.authenticate(self.admin_user)

        response = self.analytics(

            'donors',

            city='Kollam'

        )

        self.assertEqual(

            response.data['statistics']['total_donors'],

            0

        )

    def test_request_statistics(self):

        self.authenticate(self.admin_user)

        response = self.analytics('requests')

        self.assertEqual(

            response.data['statistics']['total_requests'],

            1

        )

    def test_inventory_statistics(self):

        self.authenticate(self.admin_user)

        response = self.analytics('inventory')

        self.assertEqual(

            response.data['statistics']['available_units'],

            10

        )

    def test_expired_inventory_excluded(self):

        self.inventory.expiry_date = (

            timezone.localdate() - timedelta(days=1)

        )

        self.inventory.save()

        self.authenticate(self.admin_user)

        response = self.analytics('inventory')

        self.assertEqual(

            response.data['statistics']['available_units'],

            0

        )

    def test_donation_statistics(self):

        self.authenticate(self.admin_user)

        response = self.analytics('donations')

        self.assertEqual(

            response.data['statistics']['completed_donations'],

            1

        )

    def test_report_statistics(self):

        self.authenticate(self.admin_user)

        response = self.analytics('reports')

        self.assertEqual(

            response.data['statistics']['pending_reports'],

            1

        )

    def test_monthly_chart(self):

        self.authenticate(self.admin_user)

        response = self.analytics(

            'monthly',

            months=6

        )

        self.assertEqual(response.status_code, 200)

        chart = response.data['statistics']

        self.assertEqual(len(chart['labels']), 6)

        for dataset in chart['datasets']:

            self.assertEqual(len(dataset['data']), 6)

    def test_invalid_blood_group(self):

        self.authenticate(self.admin_user)

        response = self.analytics(

            'donors',

            blood_group='XYZ'

        )

        self.assertEqual(response.status_code, 400)

    def test_invalid_date_range(self):

        self.authenticate(self.admin_user)

        response = self.analytics(

            'requests',

            start_date='2026-12-31',

            end_date='2026-01-01'

        )

        self.assertEqual(response.status_code, 400)

    def test_unknown_analytics_section(self):

        self.authenticate(self.admin_user)

        response = self.analytics('unknown')

        self.assertEqual(response.status_code, 404)

    def test_dashboard_privacy(self):

        self.authenticate(self.admin_user)

        response = self.client.get(

            reverse('admin_dashboard')

        )

        content = response.content.decode()

        self.assertNotIn(

            'Private Test Patient',

            content

        )

        self.assertNotIn(

            'phase15admin@example.com',

            content

        )
        
        # ==================================================
# REPORT SUBMISSION TESTS - 15 TESTS
# ==================================================

class ReportSubmissionTests(
    AdminDashboardTestMixin,
    APITestCase
):

    def test_unauthenticated_report_denied(self):

        self.assertEqual(

            self.submit().status_code,

            401

        )

    def test_requester_report(self):

        self.authenticate(self.requester)

        self.assertEqual(

            self.submit().status_code,

            201

        )

    def test_donor_report(self):

        self.authenticate(self.donor_user)

        self.assertEqual(

            self.submit().status_code,

            201

        )

    def test_hospital_report(self):

        self.authenticate(self.hospital_user)

        self.assertEqual(

            self.submit().status_code,

            201

        )

    def test_blood_bank_report(self):

        self.authenticate(self.bank_user)

        self.assertEqual(

            self.submit().status_code,

            201

        )

    def test_admin_public_report_denied(self):

        self.authenticate(self.admin_user)

        self.assertEqual(

            self.submit().status_code,

            403

        )

    def test_blank_title_denied(self):

        self.authenticate(self.requester)

        self.assertEqual(

            self.submit(title='').status_code,

            400

        )

    def test_short_description_denied(self):

        self.authenticate(self.requester)

        self.assertEqual(

            self.submit(description='Short').status_code,

            400

        )

    def test_self_report_denied(self):

        self.authenticate(self.requester)

        response = self.submit(

            reported_user_id=self.requester.pk

        )

        self.assertEqual(response.status_code, 400)

    def test_related_request_report(self):

        self.authenticate(self.requester)

        response = self.submit(

            blood_request_uuid=str(
                self.blood_request.uuid
            )

        )

        self.assertEqual(response.status_code, 201)

    def test_unrelated_request_hidden(self):

        self.authenticate(self.bank_user)

        response = self.submit(

            blood_request_uuid=str(
                self.blood_request.uuid
            )

        )

        self.assertEqual(response.status_code, 404)

    def test_report_unrelated_account_denied(self):

        self.authenticate(self.requester)

        response = self.submit(

            blood_request_uuid=str(
                self.blood_request.uuid
            ),

            reported_user_id=self.bank_user.pk

        )

        self.assertEqual(response.status_code, 404)

    def test_own_report_list(self):

        self.authenticate(self.requester)

        response = self.client.get(

            reverse('report_list_create')

        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data['count'], 1)

    def test_other_report_detail_hidden(self):

        self.authenticate(self.donor_user)

        response = self.client.get(

            reverse(

                'report_detail',

                kwargs={'uuid': self.report.uuid}

            )

        )

        self.assertEqual(response.status_code, 404)

    def test_user_report_privacy(self):

        self.authenticate(self.requester)

        response = self.client.get(

            reverse(

                'report_detail',

                kwargs={'uuid': self.report.uuid}

            )

        )

        self.assertEqual(response.status_code, 200)

        self.assertNotIn(

            'admin_remarks',

            response.data

        )

        self.assertNotIn(

            'reviewed_by_id',

            response.data

        )
        
        # ==================================================
# REPORT REVIEW TESTS - 15 TESTS
# ==================================================

class ReportReviewTests(
    AdminDashboardTestMixin,
    APITestCase
):

    def test_admin_report_list(self):

        self.authenticate(self.admin_user)

        response = self.client.get(

            reverse('admin_report_list')

        )

        self.assertEqual(response.status_code, 200)

    def test_requester_admin_list_denied(self):

        self.authenticate(self.requester)

        response = self.client.get(

            reverse('admin_report_list')

        )

        self.assertEqual(response.status_code, 403)

    def test_admin_report_detail(self):

        self.authenticate(self.admin_user)

        response = self.client.get(

            reverse(

                'admin_report_detail',

                kwargs={'uuid': self.report.uuid}

            )

        )

        self.assertEqual(response.status_code, 200)

        self.assertIn('admin_remarks', response.data)

    def test_admin_starts_review(self):

        self.authenticate(self.admin_user)

        response = self.review('Under Review')

        self.assertEqual(response.status_code, 200)

        self.report.refresh_from_db()

        self.assertEqual(

            self.report.status,

            'Under Review'

        )

    def test_pending_resolution_denied(self):

        self.authenticate(self.admin_user)

        self.assertEqual(

            self.review('Resolved').status_code,

            400

        )

    def test_admin_resolves_report(self):

        self.authenticate(self.admin_user)

        self.review('Under Review')

        response = self.review('Resolved')

        self.assertEqual(response.status_code, 200)

        self.report.refresh_from_db()

        self.assertEqual(self.report.status, 'Resolved')

    def test_admin_rejects_report(self):

        self.authenticate(self.admin_user)

        self.review('Under Review')

        response = self.review('Rejected')

        self.assertEqual(response.status_code, 200)

        self.report.refresh_from_db()

        self.assertEqual(self.report.status, 'Rejected')

    def test_resolved_report_cannot_reopen(self):

        self.authenticate(self.admin_user)

        self.review('Under Review')

        self.review('Resolved')

        self.assertEqual(

            self.review('Under Review').status_code,

            400

        )

    def test_rejected_report_cannot_reopen(self):

        self.authenticate(self.admin_user)

        self.review('Under Review')

        self.review('Rejected')

        self.assertEqual(

            self.review('Under Review').status_code,

            400

        )

    def test_missing_remarks_denied(self):

        self.authenticate(self.admin_user)

        response = self.review(

            'Under Review',

            admin_remarks=''

        )

        self.assertEqual(response.status_code, 400)

    def test_non_admin_review_denied(self):

        self.authenticate(self.hospital_user)

        self.assertEqual(

            self.review('Under Review').status_code,

            403

        )

    def test_review_sets_administrator(self):

        self.authenticate(self.admin_user)

        self.review('Under Review')

        self.report.refresh_from_db()

        self.assertEqual(

            self.report.reviewed_by_id,

            self.admin_user.pk

        )

        self.assertIsNotNone(self.report.reviewed_at)

    def test_review_creates_notification(self):

        self.authenticate(self.admin_user)

        response = self.review('Under Review')

        self.assertEqual(response.status_code, 200)

        self.assertTrue(

            Notification.objects.filter(

                user=self.requester,

                title='Report status updated'

            ).exists()

        )

    def test_review_creates_audit_record(self):

        self.authenticate(self.admin_user)

        self.review('Under Review')

        self.assertTrue(

            AdminAuditLog.objects.filter(

                action=AuditActionChoices.REPORT_REVIEW,

                target_identifier=str(self.report.uuid)

            ).exists()

        )

    def test_report_status_filter(self):

        self.authenticate(self.admin_user)

        response = self.client.get(

            reverse('admin_report_list'),

            {'status': 'Pending'}

        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data['count'], 1)
        
        # ==================================================
# ADMIN AUDIT TESTS - 10 TESTS
# ==================================================

class AdminAuditTests(
    AdminDashboardTestMixin,
    APITestCase
):

    def make_audit(self):

        return AdminAuditLog.objects.create(

            actor=self.admin_user,

            action=AuditActionChoices.ACCOUNT_VERIFICATION,

            target_type='Profile',

            target_identifier=str(self.donor_user.pk),

            previous_value={'is_verified': False},

            new_value={'is_verified': True}

        )

    def verification_url(self):

        return reverse(

            'account_verification',

            kwargs={'pk': self.donor_user.pk}

        )

    def status_url(self):

        return reverse(

            'account_status',

            kwargs={'pk': self.donor_user.pk}

        )

    def test_admin_audit_list(self):

        self.make_audit()

        self.authenticate(self.admin_user)

        response = self.client.get(

            reverse('admin_audit_log_list')

        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data['count'], 1)

    def test_non_admin_audit_denied(self):

        self.authenticate(self.requester)

        response = self.client.get(

            reverse('admin_audit_log_list')

        )

        self.assertEqual(response.status_code, 403)

    def test_unauthenticated_audit_denied(self):

        response = self.client.get(

            reverse('admin_audit_log_list')

        )

        self.assertEqual(response.status_code, 401)

    def test_audit_detail(self):

        audit = self.make_audit()

        self.authenticate(self.admin_user)

        response = self.client.get(

            reverse(

                'admin_audit_log_detail',

                kwargs={'uuid': audit.uuid}

            )

        )

        self.assertEqual(response.status_code, 200)

    def test_audit_deletion_denied(self):

        audit = self.make_audit()

        self.authenticate(self.admin_user)

        response = self.client.delete(

            reverse(

                'admin_audit_log_detail',

                kwargs={'uuid': audit.uuid}

            )

        )

        self.assertEqual(response.status_code, 405)

        self.assertTrue(

            AdminAuditLog.objects.filter(

                pk=audit.pk

            ).exists()

        )

    def test_audit_filter(self):

        self.make_audit()

        self.authenticate(self.admin_user)

        response = self.client.get(

            reverse('admin_audit_log_list'),

            {'action': 'Account Verification'}

        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data['count'], 1)

    def test_account_verification_audit(self):

        self.authenticate(self.admin_user)

        response = self.client.patch(

            self.verification_url(),

            {'is_verified': False},

            format='json'

        )

        self.assertEqual(response.status_code, 200)

        self.assertTrue(

            AdminAuditLog.objects.filter(

                action=AuditActionChoices.ACCOUNT_VERIFICATION,

                target_identifier=str(self.donor_user.pk)

            ).exists()

        )

    def test_account_status_audit(self):

        self.authenticate(self.admin_user)

        response = self.client.patch(

            self.status_url(),

            {'is_active': False},

            format='json'

        )

        self.assertEqual(response.status_code, 200)

        self.assertTrue(

            AdminAuditLog.objects.filter(

                action=AuditActionChoices.ACCOUNT_STATUS,

                target_identifier=str(self.donor_user.pk)

            ).exists()

        )

    def test_no_change_creates_no_audit(self):

        self.authenticate(self.admin_user)

        response = self.client.patch(

            self.verification_url(),

            {'is_verified': True},

            format='json'

        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(

            AdminAuditLog.objects.count(),

            0

        )

    def test_review_transaction_rollback(self):

        self.authenticate(self.admin_user)

        with patch(

            'blood.report_services.create_notification',

            side_effect=RuntimeError('Test rollback')

        ):

            with self.assertRaises(RuntimeError):

                self.review('Under Review')

        self.report.refresh_from_db()

        self.assertEqual(

            self.report.status,

            'Pending'

        )

        self.assertEqual(

            AdminAuditLog.objects.count(),

            0

        )
        
        