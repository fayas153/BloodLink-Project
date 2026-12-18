
from django.urls import reverse

from rest_framework import status

from rest_framework.test import APITestCase

from .models import Profile, RoleChoices

from blood.models import Hospital

from authentication.session_services import issue_session_tokens


class AuthenticationTests(APITestCase):

    def setUp(self):

        self.password = 'Secure@Test2026Password'

        self.user = Profile.objects.create_user(
            username='testdonor',
            email='testdonor@example.com',
            password=self.password,
            role=RoleChoices.DONOR
        )

        self.register_url = reverse('register')

        self.login_url = reverse('login')

        self.profile_url = reverse('profile')

        self.logout_url = reverse('logout')

        self.refresh_url = reverse('token_refresh')

    def get_tokens(self):

        response = self.client.post(
            self.login_url,
            {
                'username': self.user.username,
                'password': self.password
            },
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        return response.data

    def test_user_registration(self):

        data = {
            'username': 'newdonor',
            'email': 'newdonor@example.com',
            'password': self.password,
            'confirm_password': self.password,
            'role': RoleChoices.DONOR
        }

        response = self.client.post(
            self.register_url,
            data,
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED
        )

        user = Profile.objects.get(
            username='newdonor'
        )

        self.assertTrue(
            user.check_password(self.password)
        )

        self.assertFalse(user.is_staff)

        self.assertFalse(user.is_verified)

    def test_admin_registration_blocked(self):

        data = {
            'username': 'fakeadmin',
            'email': 'fakeadmin@example.com',
            'password': self.password,
            'confirm_password': self.password,
            'role': RoleChoices.ADMIN
        }

        response = self.client.post(
            self.register_url,
            data,
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

        self.assertFalse(
            Profile.objects.filter(
                username='fakeadmin'
            ).exists()
        )

    def test_login_success(self):

        data = self.get_tokens()

        self.assertIn('access_token', data)

        self.assertIn('refresh_token', data)

    def test_invalid_login(self):

        response = self.client.post(
            self.login_url,
            {
                'username': self.user.username,
                'password': 'wrongpassword'
            },
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

    def test_profile_requires_authentication(self):

        response = self.client.get(
            self.profile_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )

    def test_profile_update(self):

        tokens = self.get_tokens()

        self.client.credentials(
            HTTP_AUTHORIZATION=(
                f"Bearer {tokens['access_token']}"
            )
        )

        response = self.client.patch(
            self.profile_url,
            {
                'city': 'Pattom',
                'role': RoleChoices.ADMIN,
                'is_verified': True
            },
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.user.refresh_from_db()

        self.assertEqual(
            self.user.city,
            'Pattom'
        )

        self.assertEqual(
            self.user.role,
            RoleChoices.DONOR
        )

        self.assertFalse(
            self.user.is_verified
        )

    def test_token_refresh(self):

        tokens = self.get_tokens()

        response = self.client.post(
            self.refresh_url,
            {
                'refresh': tokens['refresh_token']
            },
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.assertIn('access', response.data)

        self.assertIn('refresh', response.data)

    def test_logout(self):

        tokens = self.get_tokens()

        self.client.credentials(
            HTTP_AUTHORIZATION=(
                f"Bearer {tokens['access_token']}"
            )
        )

        response = self.client.post(
            self.logout_url,
            {
                'refresh_token': tokens['refresh_token']
            },
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.client.credentials()

        response = self.client.post(
            self.refresh_url,
            {
                'refresh': tokens['refresh_token']
            },
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )


from types import SimpleNamespace

from rest_framework_simplejwt.tokens import RefreshToken

from .permissions import (
    IsAdmin,
    IsVerifiedHospital,
    IsVerifiedBloodBank,
    IsVerifiedDonor,
    CanCreateBloodRequest,
    CanManageInventory,
    IsOwnerOrAdmin,
)


class PermissionTests(APITestCase):

    def setUp(self):

        self.password = 'Secure@Test2026Password'

        self.admin = Profile.objects.create_superuser(
            username='testadmin',
            email='testadmin@example.com',
            password=self.password,
            role=RoleChoices.ADMIN,
            is_verified=True
        )

        self.donor = Profile.objects.create_user(
            username='permissiondonor',
            email='permissiondonor@example.com',
            password=self.password,
            role=RoleChoices.DONOR
        )

        self.hospital = Profile.objects.create_user(
            username='permissionhospital',
            email='permissionhospital@example.com',
            password=self.password,
            role=RoleChoices.HOSPITAL
        )

        self.requester = Profile.objects.create_user(
            username='permissionrequester',
            email='permissionrequester@example.com',
            password=self.password,
            role=RoleChoices.REQUESTER
        )

        self.blood_bank = Profile.objects.create_user(
            username='permissionbloodbank',
            email='permissionbloodbank@example.com',
            password=self.password,
            role=RoleChoices.BLOOD_BANK
        )

        self.user_list_url = reverse(
            'admin_user_list'
        )

    def authenticate_user(self, user):

        from authentication.session_services import issue_session_tokens

        tokens = issue_session_tokens(user)

        token = RefreshToken(
            tokens['refresh_token']
        )

        self.client.credentials(
            HTTP_AUTHORIZATION=(
                f'Bearer {tokens["access_token"]}'
            )
        )

        return token

    def test_admin_can_list_users(self):

        self.authenticate_user(self.admin)

        response = self.client.get(
            self.user_list_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.assertEqual(
            response.data['count'],
            5
        )

    def test_donor_cannot_list_users(self):

        self.authenticate_user(self.donor)

        response = self.client.get(
            self.user_list_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

    def test_unauthenticated_admin_access(self):

        response = self.client.get(
            self.user_list_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )

    def test_admin_can_verify_hospital(self):

        Hospital.objects.create(
            user=self.hospital,
            name='Test Hospital',
            registration_number='HOSP-TEST-001',
            contact_person='Test Manager',
            emergency_contact='9876543210',
            active_status=True
        )

        self.authenticate_user(self.admin)

        url = reverse(
            'account_verification',
            kwargs={'pk': self.hospital.pk}
        )

        response = self.client.patch(
            url,
            {'is_verified': True},
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data
        )

        self.hospital.refresh_from_db()

        self.assertTrue(
            self.hospital.is_verified
        )
        
    def test_admin_cannot_verify_hospital_without_profile(self):

        self.authenticate_user(self.admin)

        url = reverse(
            'account_verification',
            kwargs={'pk': self.hospital.pk}
        )

        response = self.client.patch(
            url,
            {'is_verified': True},
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

        self.hospital.refresh_from_db()

        self.assertFalse(
            self.hospital.is_verified
        )

    def test_donor_cannot_verify_own_account(self):

        self.authenticate_user(self.donor)

        url = reverse(
            'account_verification',
            kwargs={'pk': self.donor.pk}
        )

        response = self.client.patch(
            url,
            {'is_verified': True},
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

        self.donor.refresh_from_db()

        self.assertFalse(
            self.donor.is_verified
        )

    def test_admin_can_deactivate_donor(self):

        donor_token = self.authenticate_user(
            self.donor
        )

        self.authenticate_user(self.admin)

        url = reverse(
            'account_status',
            kwargs={'pk': self.donor.pk}
        )

        response = self.client.patch(
            url,
            {'is_active': False},
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.donor.refresh_from_db()

        self.assertFalse(
            self.donor.is_active
        )

        self.client.credentials(
            HTTP_AUTHORIZATION=(
                f'Bearer {donor_token.access_token}'
            )
        )

        response = self.client.get(
            reverse('profile')
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )

        self.client.credentials()

        response = self.client.post(
            reverse('token_refresh'),
            {'refresh': str(donor_token)},
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )

    def test_admin_can_reactivate_donor(self):

        self.donor.is_active = False

        self.donor.save()

        self.authenticate_user(self.admin)

        url = reverse(
            'account_status',
            kwargs={'pk': self.donor.pk}
        )

        response = self.client.patch(
            url,
            {'is_active': True},
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.donor.refresh_from_db()

        self.assertTrue(
            self.donor.is_active
        )

    def test_admin_cannot_deactivate_self(self):

        self.authenticate_user(self.admin)

        url = reverse(
            'account_status',
            kwargs={'pk': self.admin.pk}
        )

        response = self.client.patch(
            url,
            {'is_active': False},
            format='json'
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

        self.admin.refresh_from_db()

        self.assertTrue(
            self.admin.is_active
        )

    def test_verified_hospital_permission(self):

        request = SimpleNamespace(
            user=self.hospital
        )

        permission = IsVerifiedHospital()

        self.assertFalse(
            permission.has_permission(request, None)
        )

        self.hospital.is_verified = True

        self.assertTrue(
            permission.has_permission(request, None)
        )

    def test_verified_blood_bank_permission(self):

        request = SimpleNamespace(
            user=self.blood_bank
        )

        permission = IsVerifiedBloodBank()

        self.assertFalse(
            permission.has_permission(request, None)
        )

        self.blood_bank.is_verified = True

        self.assertTrue(
            permission.has_permission(request, None)
        )

    def test_verified_donor_permission(self):

        request = SimpleNamespace(
            user=self.donor
        )

        permission = IsVerifiedDonor()

        self.assertFalse(
            permission.has_permission(request, None)
        )

        self.donor.is_verified = True

        self.assertTrue(
            permission.has_permission(request, None)
        )

    def test_blood_request_permission(self):

        permission = CanCreateBloodRequest()

        self.assertTrue(
            permission.has_permission(
                SimpleNamespace(user=self.requester),
                None
            )
        )

        self.assertFalse(
            permission.has_permission(
                SimpleNamespace(user=self.donor),
                None
            )
        )

        self.assertFalse(
            permission.has_permission(
                SimpleNamespace(user=self.hospital),
                None
            )
        )

        self.hospital.is_verified = True

        self.assertTrue(
            permission.has_permission(
                SimpleNamespace(user=self.hospital),
                None
            )
        )

    def test_inventory_permission(self):

        permission = CanManageInventory()

        self.assertFalse(
            permission.has_permission(
                SimpleNamespace(user=self.donor),
                None
            )
        )

        self.assertFalse(
            permission.has_permission(
                SimpleNamespace(user=self.blood_bank),
                None
            )
        )

        self.blood_bank.is_verified = True

        self.assertTrue(
            permission.has_permission(
                SimpleNamespace(user=self.blood_bank),
                None
            )
        )

    def test_owner_or_admin_permission(self):

        permission = IsOwnerOrAdmin()

        obj = SimpleNamespace(
            user_id=self.donor.pk
        )

        self.assertTrue(
            permission.has_object_permission(
                SimpleNamespace(user=self.donor),
                None,
                obj
            )
        )

        self.assertFalse(
            permission.has_object_permission(
                SimpleNamespace(user=self.requester),
                None,
                obj
            )
        )

        self.assertTrue(
            permission.has_object_permission(
                SimpleNamespace(user=self.admin),
                None,
                obj
            )
        )

    def test_admin_role_requires_staff_status(self):

        self.admin.is_staff = False

        permission = IsAdmin()

        self.assertFalse(
            permission.has_permission(
                SimpleNamespace(user=self.admin),
                None
            )
        )
