from pathlib import Path
from uuid import uuid4

from django.conf import settings
from django.test import SimpleTestCase
from django.urls import reverse, resolve
from django.contrib.staticfiles import finders

from frontend.views import (
    DonationsPageView,
    DonationHistoryPageView,
    FulfillmentPageView,
)


class DonationFrontendTests(SimpleTestCase):

    def setUp(self):
        self.request_uuid = uuid4()

        self.donations_url = reverse(
            'frontend:donations'
        )

        self.history_url = reverse(
            'frontend:donation_history'
        )

        self.fulfillment_url = reverse(
            'frontend:fulfillment',
            kwargs={'uuid': self.request_uuid}
        )

    def donations(self):
        return self.client.get(self.donations_url)

    def history(self):
        return self.client.get(self.history_url)

    def fulfillment(self):
        return self.client.get(self.fulfillment_url)

    def read_static(self, name):
        path = finders.find(name)

        self.assertIsNotNone(path)

        return Path(path).read_text(
            encoding='utf-8'
        )

    # Routing tests

    def test_01_donations_page_loads(self):
        self.assertEqual(
            self.donations().status_code, 200
        )

    def test_02_history_page_loads(self):
        self.assertEqual(
            self.history().status_code, 200
        )

    def test_03_fulfillment_page_loads(self):
        self.assertEqual(
            self.fulfillment().status_code, 200
        )

    def test_04_donations_view(self):
        self.assertEqual(
            resolve(self.donations_url).func.view_class,
            DonationsPageView
        )

    def test_05_history_view(self):
        self.assertEqual(
            resolve(self.history_url).func.view_class,
            DonationHistoryPageView
        )

    def test_06_fulfillment_view(self):
        self.assertEqual(
            resolve(self.fulfillment_url).func.view_class,
            FulfillmentPageView
        )

    def test_07_invalid_request_uuid_returns_404(self):
        response = self.client.get(
            '/requests/invalid/fulfillment/'
        )

        self.assertEqual(response.status_code, 404)

    def test_08_fulfillment_uuid_context(self):
        self.assertEqual(
            self.fulfillment().context['request_uuid'],
            str(self.request_uuid)
        )

    # Template tests

    def test_09_donations_template(self):
        self.assertTemplateUsed(
            self.donations(),
            'frontend/pages/donations.html'
        )

    def test_10_history_template(self):
        self.assertTemplateUsed(
            self.history(),
            'frontend/pages/donation_history.html'
        )

    def test_11_fulfillment_template(self):
        self.assertTemplateUsed(
            self.fulfillment(),
            'frontend/pages/fulfillment.html'
        )

    def test_12_schedule_form(self):
        self.assertContains(
            self.donations(),
            'id="scheduleForm"'
        )

    def test_13_standalone_mode(self):
        self.assertContains(
            self.donations(),
            'value="standalone"'
        )

    def test_14_request_linked_mode(self):
        self.assertContains(
            self.donations(),
            'value="linked"'
        )

    def test_15_authorized_donor_selection(self):
        self.assertContains(
            self.donations(),
            'id="selectedDonor"'
        )

    def test_16_accepted_response_loading(self):
        self.assertContains(
            self.donations(),
            'id="loadResponses"'
        )

    def test_17_donation_date_input(self):
        self.assertContains(
            self.donations(),
            'id="donationDate"'
        )

    def test_18_medical_screening_input(self):
        self.assertContains(
            self.donations(),
            'id="medicalScreening"'
        )

    def test_19_cancellation_remarks(self):
        self.assertContains(
            self.donations(),
            'id="actionRemarks"'
        )

    def test_20_donation_summary(self):
        self.assertContains(
            self.donations(),
            'id="totalDonations"'
        )

    def test_21_verified_units_summary(self):
        self.assertContains(
            self.donations(),
            'id="verifiedUnits"'
        )

    def test_22_donation_filters(self):
        self.assertContains(
            self.donations(),
            'id="donationFilters"'
        )

    def test_23_donation_pagination(self):
        self.assertContains(
            self.donations(),
            'id="donationPagination"'
        )

    def test_24_donation_empty_state(self):
        self.assertContains(
            self.donations(),
            'id="donationEmpty"'
        )

    def test_25_donation_loading_state(self):
        self.assertContains(
            self.donations(),
            'id="donationLoading"'
        )

    def test_26_donation_error_state(self):
        self.assertContains(
            self.donations(),
            'id="donationMessage"'
        )

    def test_27_eligibility_notice(self):
        self.assertContains(
            self.history(),
            'does not'
        )

        self.assertContains(
            self.history(),
            'medical clearance'
        )

    def test_28_eligibility_date(self):
        self.assertContains(
            self.history(),
            'id="nextEligibleDate"'
        )

    def test_29_donation_history_records(self):
        self.assertContains(
            self.history(),
            'id="historyRecords"'
        )

    def test_30_fulfillment_progress(self):
        self.assertContains(
            self.fulfillment(),
            'id="fulfillmentProgress"'
        )

    def test_31_remaining_units(self):
        self.assertContains(
            self.fulfillment(),
            'id="remainingUnits"'
        )

    def test_32_blood_release_confirmation(self):
        self.assertContains(
            self.fulfillment(),
            'id="bloodReleaseConfirmed"'
        )

    def test_33_fulfillment_form(self):
        self.assertContains(
            self.fulfillment(),
            'id="fulfillmentForm"'
        )

    def test_34_completed_request_notice(self):
        self.assertContains(
            self.fulfillment(),
            'id="requestCompleted"'
        )

    # Static integration contract tests

    def test_35_donation_stylesheet_exists(self):
        self.assertIsNotNone(
            finders.find('css/donations.css')
        )

    def test_36_donation_api_uses_central_client(self):
        source = self.read_static(
            'js/modules/donations-api.js'
        )

        self.assertIn(
            'from "../api.js"',
            source
        )

        self.assertIn('apiRequest', source)

    def test_37_completion_confirmation_payload(self):
        source = self.read_static(
            'js/modules/donations.js'
        )

        self.assertIn(
            'medical_screening_confirmed: true',
            source
        )

    def test_38_fulfillment_confirmation_payload(self):
        source = self.read_static(
            'js/modules/fulfillment.js'
        )

        self.assertIn(
            'blood_release_confirmed: true',
            source
        )

    def test_39_safe_text_rendering(self):
        source = self.read_static(
            'js/modules/donations-ui.js'
        )

        self.assertIn('textContent', source)
        self.assertNotIn('innerHTML', source)

    
    def test_40_no_manual_request_completion(self):

        source = self.read_static(
            'js/modules/fulfillment.js'
        )

        # Completed donation filtering is permitted.

        self.assertRegex(
            source,
            r'listDonations\s*\(\s*\{\s*status\s*:\s*["\']Completed["\']'
        )

        # Manual request status updates are prohibited.

        self.assertNotIn(
            'updateRequestStatus',
            source
        )

        self.assertNotRegex(
            source,
            r'blood/requests/[^"\']*/status/'
        )

        # Fulfillment must use the authorized API.

        self.assertRegex(
            source,
            r'await\s+recordFulfillment\s*\('
        )

        # The fulfillment payload must not manually
        # set the blood request status.

        self.assertNotRegex(
            source,
            r'recordFulfillment\s*\(\s*requestId\s*,\s*\{[^}]*\bstatus\s*:'
        )

        # Verified blood release confirmation is required.

        self.assertIn(
            'blood_release_confirmed: true',
            source
        )
