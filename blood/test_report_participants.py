from unittest.mock import patch
from uuid import uuid4

from django.urls import reverse

from rest_framework.test import APITestCase
from rest_framework import status

from authentication.models import Profile, RoleChoices


class ReportParticipantEndpointTests(APITestCase):

    def setUp(self):

        self.requester = Profile.objects.create_user(
            username='participant_requester',
            password='TestPassword123!',
            role=RoleChoices.REQUESTER
        )

        self.donor = Profile.objects.create_user(
            username='participant_donor',
            password='TestPassword123!',
            role=RoleChoices.DONOR
        )

        self.outsider = Profile.objects.create_user(
            username='participant_outsider',
            password='TestPassword123!',
            role=RoleChoices.DONOR
        )

        self.admin = Profile.objects.create_user(
            username='participant_admin',
            password='TestPassword123!',
            role=RoleChoices.ADMIN,
            is_staff=True
        )

        self.request_uuid = uuid4()

        self.url = reverse(
            'report_participant_list',
            kwargs={
                'uuid': self.request_uuid
            }
        )

    def test_unauthenticated_user_denied(self):
        response = self.client.get(self.url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )

    def test_admin_cannot_use_participant_endpoint(self):
        self.client.force_authenticate(
            user=self.admin
        )

        response = self.client.get(self.url)

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND
        )

    def test_nonexistent_request_returns_404(self):
        self.client.force_authenticate(
            user=self.requester
        )

        response = self.client.get(self.url)

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND
        )

    @patch('blood.views.get_request_participants')
    @patch('blood.views.get_object_or_404')
    def test_unrelated_user_denied(
        self,
        mock_request,
        mock_participants
    ):
        mock_participants.return_value = {
            self.requester.pk,
            self.donor.pk
        }

        self.client.force_authenticate(
            user=self.outsider
        )

        response = self.client.get(self.url)

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND
        )

    @patch('blood.views.get_request_participants')
    @patch('blood.views.get_object_or_404')
    def test_only_authorized_participants_returned(
        self,
        mock_request,
        mock_participants
    ):
        mock_request.return_value.uuid = (
            self.request_uuid
        )

        mock_participants.return_value = {
            self.requester.pk,
            self.donor.pk,
            self.admin.pk
        }

        self.client.force_authenticate(
            user=self.requester
        )

        response = self.client.get(self.url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        participants = response.data[
            'participants'
        ]

        self.assertEqual(
            len(participants),
            1
        )

        self.assertEqual(
            participants[0]['id'],
            self.donor.pk
        )

    @patch('blood.views.get_request_participants')
    @patch('blood.views.get_object_or_404')
    def test_private_fields_not_exposed(
        self,
        mock_request,
        mock_participants
    ):
        mock_request.return_value.uuid = (
            self.request_uuid
        )

        mock_participants.return_value = {
            self.requester.pk,
            self.donor.pk
        }

        self.client.force_authenticate(
            user=self.requester
        )

        response = self.client.get(self.url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        participant = response.data[
            'participants'
        ][0]

        self.assertEqual(
            set(participant.keys()),
            {'id', 'role', 'label'}
        )