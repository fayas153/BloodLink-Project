
from django.test import SimpleTestCase

from django.urls import reverse

from django.contrib.staticfiles import finders


class FrontendPageTests(SimpleTestCase):

    def test_home_page_loads(self):

        response = self.client.get(
            reverse('frontend:home')
        )

        self.assertEqual(response.status_code, 200)


    def test_home_page_template(self):

        response = self.client.get(
            reverse('frontend:home')
        )

        self.assertTemplateUsed(
            response,
            'frontend/index.html'
        )


    def test_home_page_brand(self):

        response = self.client.get(
            reverse('frontend:home')
        )

        self.assertContains(
            response,
            'BloodLink'
        )


    def test_home_page_medical_notice(self):

        response = self.client.get('/')

        self.assertEqual(
            response.status_code,
            200
        )

        content = ' '.join(
            response.content.decode('utf-8').split()
        )

        self.assertIn(
            'not an emergency medical service',
            content
        )

        self.assertIn(
            'does not provide emergency medical treatment',
            content
        )

        self.assertIn(
            'does not determine clinical blood compatibility',
            content
        )

        self.assertIn(
            'Donation eligibility, screening and blood release '
            'must be confirmed by qualified healthcare professionals.',
            content
        )


    def test_login_page_loads(self):

        response = self.client.get(
            reverse('frontend:login')
        )

        self.assertEqual(response.status_code, 200)


    def test_login_page_template(self):

        response = self.client.get(
            reverse('frontend:login')
        )

        self.assertTemplateUsed(
            response,
            'frontend/auth/login.html'
        )


    def test_register_page_loads(self):

        response = self.client.get(
            reverse('frontend:register')
        )

        self.assertEqual(response.status_code, 200)


    def test_register_page_template(self):

        response = self.client.get(
            reverse('frontend:register')
        )

        self.assertTemplateUsed(
            response,
            'frontend/auth/register.html'
        )


# ==================================================
# PHASE 16C FRONTEND AUTHENTICATION TESTS
# ==================================================

class FrontendAuthenticationTests(SimpleTestCase):

    def test_login_form_exists(self):

        response = self.client.get(
            reverse('frontend:login')
        )

        self.assertContains(response, 'id="loginForm"')


    def test_login_username_field(self):

        response = self.client.get(
            reverse('frontend:login')
        )

        self.assertContains(response, 'name="username"')


    def test_login_password_field(self):

        response = self.client.get(
            reverse('frontend:login')
        )

        self.assertContains(response, 'name="password"')


    def test_login_password_visibility_control(self):

        response = self.client.get(
            reverse('frontend:login')
        )

        self.assertContains(
            response,
            'data-password-toggle="password"'
        )


    def test_registration_form_exists(self):

        response = self.client.get(
            reverse('frontend:register')
        )

        self.assertContains(
            response,
            'id="registerForm"'
        )


    def test_registration_has_donor_role(self):

        response = self.client.get(
            reverse('frontend:register')
        )

        self.assertContains(response, 'value="Donor"')


    def test_registration_has_requester_role(self):

        response = self.client.get(
            reverse('frontend:register')
        )

        self.assertContains(
            response,
            'value="Requester"'
        )


    def test_registration_has_hospital_role(self):

        response = self.client.get(
            reverse('frontend:register')
        )

        self.assertContains(
            response,
            'value="Hospital"'
        )


    def test_registration_has_blood_bank_role(self):

        response = self.client.get(
            reverse('frontend:register')
        )

        self.assertContains(
            response,
            'value="Blood Bank"'
        )


    def test_registration_excludes_admin_role(self):

        response = self.client.get(
            reverse('frontend:register')
        )

        self.assertNotContains(
            response,
            'value="ADMIN"'
        )


    def test_registration_confirmation_field(self):

        response = self.client.get(
            reverse('frontend:register')
        )

        self.assertContains(
            response,
            'name="confirm_password"'
        )


    def test_dashboard_gateway_loads(self):

        response = self.client.get(
            reverse('frontend:dashboard')
        )

        self.assertEqual(response.status_code, 200)

        self.assertTemplateUsed(
            response,
            'frontend/dashboards/gateway.html'
        )


    def test_donor_dashboard_role(self):

        response = self.client.get(
            reverse('frontend:donor_dashboard')
        )

        self.assertEqual(response.status_code, 200)

        self.assertContains(
            response,
            'data-role="Donor"'
        )


    def test_requester_dashboard_role(self):

        response = self.client.get(
            reverse('frontend:requester_dashboard')
        )

        self.assertContains(
            response,
            'data-role="Requester"'
        )


    def test_hospital_dashboard_role(self):

        response = self.client.get(
            reverse('frontend:hospital_dashboard')
        )

        self.assertContains(
            response,
            'data-role="Hospital"'
        )


    def test_blood_bank_dashboard_role(self):

        response = self.client.get(
            reverse('frontend:blood_bank_dashboard')
        )

        self.assertContains(
            response,
            'data-role="Blood Bank"'
        )


    def test_admin_dashboard_role(self):

        response = self.client.get(
            reverse('frontend:admin_dashboard')
        )

        self.assertContains(
            response,
            'data-role="ADMIN"'
        )


    def test_dashboard_content_initially_hidden(self):

        response = self.client.get(
            reverse('frontend:dashboard')
        )

        self.assertContains(
            response,
            'id="protectedContent" hidden'
        )


    def test_profile_page_loads(self):

        response = self.client.get(
            reverse('frontend:profile')
        )

        self.assertEqual(response.status_code, 200)

        self.assertTemplateUsed(
            response,
            'frontend/pages/profile.html'
        )


    def test_profile_form_exists(self):

        response = self.client.get(
            reverse('frontend:profile')
        )

        self.assertContains(
            response,
            'id="profileForm"'
        )


    def test_profile_picture_field(self):

        response = self.client.get(
            reverse('frontend:profile')
        )

        self.assertContains(
            response,
            'name="profile_picture"'
        )


    def test_profile_has_no_editable_role_field(self):

        response = self.client.get(
            reverse('frontend:profile')
        )

        self.assertNotContains(
            response,
            'name="role"'
        )


    def test_profile_has_no_verification_input(self):

        response = self.client.get(
            reverse('frontend:profile')
        )

        self.assertNotContains(
            response,
            'name="is_verified"'
        )


    def test_authenticated_navigation_initially_hidden(self):

        response = self.client.get(
            reverse('frontend:home')
        )

        self.assertContains(
            response,
            'data-auth-only hidden'
        )


# ==================================================
# PHASE 16D DASHBOARD TESTS
# ==================================================

class FrontendDashboardTests(SimpleTestCase):

    def dashboard_response(self):

        return self.client.get(
            reverse('frontend:donor_dashboard')
        )


    def test_donor_dashboard_loads(self):

        response = self.client.get(
            reverse('frontend:donor_dashboard')
        )

        self.assertEqual(response.status_code, 200)


    def test_requester_dashboard_loads(self):

        response = self.client.get(
            reverse('frontend:requester_dashboard')
        )

        self.assertEqual(response.status_code, 200)


    def test_hospital_dashboard_loads(self):

        response = self.client.get(
            reverse('frontend:hospital_dashboard')
        )

        self.assertEqual(response.status_code, 200)


    def test_blood_bank_dashboard_loads(self):

        response = self.client.get(
            reverse('frontend:blood_bank_dashboard')
        )

        self.assertEqual(response.status_code, 200)


    def test_admin_dashboard_loads(self):

        response = self.client.get(
            reverse('frontend:admin_dashboard')
        )

        self.assertEqual(response.status_code, 200)


    def test_dashboard_uses_shared_template(self):

        self.assertTemplateUsed(

            self.dashboard_response(),

            'frontend/dashboards/gateway.html'

        )


    def test_dashboard_uses_sidebar_template(self):

        self.assertTemplateUsed(

            self.dashboard_response(),

            'frontend/includes/dashboard_sidebar.html'

        )


    def test_dashboard_sidebar_exists(self):

        self.assertContains(

            self.dashboard_response(),

            'id="dashboardSidebar"'

        )


    def test_sidebar_toggle_exists(self):

        self.assertContains(

            self.dashboard_response(),

            'id="sidebarToggle"'

        )


    def test_sidebar_overlay_exists(self):

        self.assertContains(

            self.dashboard_response(),

            'id="sidebarOverlay"'

        )


    def test_dashboard_statistics_container(self):

        self.assertContains(

            self.dashboard_response(),

            'id="dashboardStats"'

        )


    def test_dashboard_username_container(self):

        self.assertContains(

            self.dashboard_response(),

            'id="dashboardUsername"'

        )


    def test_dashboard_role_container(self):

        self.assertContains(

            self.dashboard_response(),

            'id="dashboardRole"'

        )


    def test_dashboard_verification_container(self):

        self.assertContains(

            self.dashboard_response(),

            'id="dashboardVerification"'

        )


    def test_dashboard_verification_notice(self):

        self.assertContains(

            self.dashboard_response(),

            'id="verificationNotice"'

        )


    def test_dashboard_quick_actions(self):

        self.assertContains(

            self.dashboard_response(),

            'id="quickActions"'

        )


    def test_dashboard_notification_counter(self):

        self.assertContains(

            self.dashboard_response(),

            'id="notificationCount"'

        )


    def test_dashboard_notification_list(self):

        self.assertContains(

            self.dashboard_response(),

            'id="notificationList"'

        )


    def test_dashboard_activity_list(self):

        self.assertContains(

            self.dashboard_response(),

            'id="activityList"'

        )


    def test_dashboard_refresh_button(self):

        self.assertContains(

            self.dashboard_response(),

            'id="refreshDashboard"'

        )


    def test_dashboard_profile_section(self):

        self.assertContains(

            self.dashboard_response(),

            'id="roleProfileSection"'

        )


    def test_dashboard_profile_form(self):

        self.assertContains(

            self.dashboard_response(),

            'id="roleProfileForm"'

        )


    def test_dashboard_profile_fields_container(self):

        self.assertContains(

            self.dashboard_response(),

            'id="roleProfileFields"'

        )


    def test_donor_availability_control(self):

        self.assertContains(

            self.dashboard_response(),

            'id="donorAvailability"'

        )


    def test_dashboard_loading_indicator(self):

        self.assertContains(

            self.dashboard_response(),

            'id="pageLoading"'

        )


    def test_dashboard_content_initially_hidden(self):

        self.assertContains(

            self.dashboard_response(),

            'id="protectedContent" hidden'

        )


    def test_dashboard_stylesheet_exists(self):

        self.assertIsNotNone(

            finders.find('css/dashboard.css')

        )


    def test_dashboard_javascript_exists(self):

        self.assertIsNotNone(

            finders.find('js/modules/dashboard.js')

        )


    def test_dashboard_configuration_exists(self):

        self.assertIsNotNone(

            finders.find(
                'js/modules/dashboard_config.js'
            )

        )


    def test_role_profile_module_exists(self):

        self.assertIsNotNone(

            finders.find(
                'js/modules/role_profile.js'
            )

        )


# ==================================================
# PHASE 16E BLOOD REQUEST FRONTEND TESTS
# ==================================================

class FrontendBloodRequestTests(SimpleTestCase):

    def get_page(self):

        return self.client.get(
            reverse('frontend:blood_requests')
        )

    def assert_element(self, element_id):

        self.assertContains(
            self.get_page(),
            f'id="{element_id}"'
        )

    def test_blood_requests_page_loads(self):

        self.assertEqual(
            self.get_page().status_code,
            200
        )

    def test_blood_requests_template(self):

        self.assertTemplateUsed(
            self.get_page(),
            'frontend/pages/blood_requests.html'
        )

    def test_blood_requests_url(self):

        self.assertEqual(
            reverse('frontend:blood_requests'),
            '/blood-requests/'
        )

    def test_page_loading_indicator(self):

        self.assert_element('pageLoading')

    def test_protected_content_exists(self):

        self.assert_element('protectedContent')

    def test_protected_content_initially_hidden(self):

        self.assertContains(
            self.get_page(),
            'id="protectedContent" hidden'
        )

    def test_new_request_button(self):

        self.assert_element('newRequestButton')

    def test_request_message_container(self):

        self.assert_element('requestMessage')

    def test_verification_notice(self):

        self.assert_element('requestVerificationNotice')

    def test_filter_form(self):

        self.assert_element('requestFilterForm')

    def test_search_input(self):

        self.assert_element('requestSearch')

    def test_blood_group_filter(self):

        self.assert_element('filterBloodGroup')

    def test_component_filter(self):

        self.assert_element('filterComponent')

    def test_urgency_filter(self):

        self.assert_element('filterUrgency')

    def test_status_filter(self):

        self.assert_element('filterStatus')

    def test_reset_filters_button(self):

        self.assert_element('resetFilters')

    def test_my_requests_button(self):

        self.assert_element('myRequestsButton')

    def test_request_list(self):

        self.assert_element('requestList')

    def test_request_count(self):

        self.assert_element('requestCount')

    def test_request_loading_indicator(self):

        self.assert_element('requestListLoading')

    def test_pagination_container(self):

        self.assert_element('requestPagination')

    def test_previous_page_button(self):

        self.assert_element('previousPage')

    def test_next_page_button(self):

        self.assert_element('nextPage')

    def test_request_form_modal(self):

        self.assert_element('requestFormModal')

    def test_request_form(self):

        self.assert_element('bloodRequestForm')

    def test_hospital_selection(self):

        self.assert_element('requestHospital')

    def test_patient_name_field(self):

        self.assert_element('patientName')

    def test_contact_number_field(self):

        self.assert_element('requestContact')

    def test_request_blood_group(self):

        self.assert_element('requestBloodGroup')

    def test_request_component(self):

        self.assert_element('requestComponent')

    def test_units_field(self):

        self.assert_element('requestUnits')

    def test_required_date_field(self):

        self.assert_element('requestRequiredDate')

    def test_request_detail_modal(self):

        self.assert_element('requestDetailModal')

    def test_request_status_form(self):

        self.assert_element('requestStatusForm')

    def test_donor_response_form(self):

        self.assert_element('donorResponseForm')

    def test_donor_response_container(self):

        self.assert_element('requestResponses')

    def test_tracking_timeline(self):

        self.assert_element('requestTimeline')

    def test_request_stylesheet_exists(self):

        self.assertIsNotNone(
            finders.find('css/requests.css')
        )

    def test_request_service_exists(self):

        self.assertIsNotNone(
            finders.find('js/modules/request_service.js')
        )

    def test_request_module_exists(self):

        self.assertIsNotNone(
            finders.find('js/modules/blood_requests.js')
        )



# ==================================================
# PHASE 16F SMART MATCHING FRONTEND TESTS
# ==================================================

class FrontendMatchingTests(SimpleTestCase):

    def get_page(self):

        return self.client.get(
            reverse('frontend:donor_matching')
        )

    def assert_element(self, element_id):

        self.assertContains(
            self.get_page(),
            f'id="{element_id}"'
        )

    def test_matching_page_loads(self):

        self.assertEqual(
            self.get_page().status_code,
            200
        )

    def test_matching_template(self):

        self.assertTemplateUsed(
            self.get_page(),
            'frontend/pages/donor_matching.html'
        )

    def test_matching_url(self):

        self.assertEqual(
            reverse('frontend:donor_matching'),
            '/donor-matching/'
        )

    def test_page_loading(self):

        self.assert_element('pageLoading')

    def test_protected_content(self):

        self.assertContains(
            self.get_page(),
            'id="protectedContent" hidden'
        )

    def test_matching_workspace(self):

        self.assert_element('matchingWorkspace')

    def test_access_denied_container(self):

        self.assert_element('matchingAccessDenied')

    def test_matching_message(self):

        self.assert_element('matchingMessage')

    def test_request_context(self):

        self.assert_element('matchingRequestContext')

    def test_matching_form(self):

        self.assert_element('matchingForm')

    def test_hospital_section(self):

        self.assert_element('matchingHospitalSection')

    def test_hospital_selection(self):

        self.assert_element('matchingHospital')

    def test_blood_group_selection(self):

        self.assert_element('matchingBloodGroup')

    def test_radius_selection(self):

        self.assert_element('matchingRadius')

    def test_radius_value(self):

        self.assert_element('matchingRadiusValue')

    def test_city_filter(self):

        self.assert_element('matchingCity')

    def test_district_filter(self):

        self.assert_element('matchingDistrict')

    def test_result_limit(self):

        self.assert_element('matchingLimit')

    def test_ai_section(self):

        self.assert_element('matchingAISection')

    def test_ai_checkbox(self):

        self.assert_element('matchingUseAI')

    def test_search_button(self):

        self.assert_element('matchingSearchButton')

    def test_reset_button(self):

        self.assert_element('matchingResetButton')

    def test_matching_map(self):

        self.assert_element('matchingMap')

    def test_matching_loading(self):

        self.assert_element('matchingLoading')

    def test_matching_results(self):

        self.assert_element('matchingResults')

    def test_coordination_steps(self):

        self.assert_element('coordinationSteps')

    def test_matching_stylesheet(self):

        self.assertIsNotNone(
            finders.find('css/matching.css')
        )

    def test_maps_module(self):

        self.assertIsNotNone(
            finders.find('js/modules/maps.js')
        )

    def test_matching_service_module(self):

        self.assertIsNotNone(
            finders.find(
                'js/modules/matching_service.js'
            )
        )

    def test_matching_main_module(self):

        self.assertIsNotNone(
            finders.find(
                'js/modules/donor_matching.js'
            )
        )


# ==================================================
# PHASE 16G INVENTORY FRONTEND TESTS
# ==================================================

class FrontendInventoryTests(SimpleTestCase):

    def get_page(self):

        return self.client.get(
            reverse('frontend:inventory')
        )

    def assert_element(self, element_id):

        self.assertContains(
            self.get_page(),
            f'id="{element_id}"'
        )

    def test_inventory_page_loads(self):

        self.assertEqual(
            self.get_page().status_code,
            200
        )

    def test_inventory_template(self):

        self.assertTemplateUsed(
            self.get_page(),
            'frontend/pages/inventory.html'
        )

    def test_inventory_url(self):

        self.assertEqual(
            reverse('frontend:inventory'),
            '/inventory/'
        )

    def test_inventory_loading(self):

        self.assert_element('pageLoading')

    def test_inventory_protected_content(self):

        self.assertContains(
            self.get_page(),
            'id="protectedContent" hidden'
        )

    def test_inventory_access_denied(self):

        self.assert_element('inventoryAccessDenied')

    def test_inventory_read_only(self):

        self.assert_element('inventoryReadOnly')

    def test_inventory_summary(self):

        self.assert_element('inventorySummary')

    def test_inventory_available_units(self):

        self.assert_element('inventoryAvailableUnits')

    def test_inventory_total_batches(self):

        self.assert_element('inventoryTotalBatches')

    def test_inventory_expiring_batches(self):

        self.assert_element('inventoryExpiringBatches')

    def test_inventory_expired_batches(self):

        self.assert_element('inventoryExpiredBatches')

    def test_inventory_expiry_alert(self):

        self.assert_element('inventoryExpiryAlert')

    def test_inventory_group_chart(self):

        self.assert_element('inventoryGroupChart')

    def test_inventory_component_chart(self):

        self.assert_element('inventoryComponentChart')

    def test_inventory_chart_library(self):

        self.assertContains(
            self.get_page(),
            'chart.js@4.4.7'
        )

    def test_inventory_filter_form(self):

        self.assert_element('inventoryFilterForm')

    def test_inventory_search(self):

        self.assert_element('inventorySearch')

    def test_inventory_group_filter(self):

        self.assert_element('inventoryGroupFilter')

    def test_inventory_component_filter(self):

        self.assert_element('inventoryComponentFilter')

    def test_inventory_status_filter(self):

        self.assert_element('inventoryStatusFilter')

    def test_inventory_table(self):

        self.assert_element('inventoryTableBody')

    def test_inventory_pagination(self):

        self.assert_element('inventoryPagination')

    def test_inventory_empty_state(self):

        self.assert_element('inventoryEmpty')

    def test_inventory_add_button(self):

        self.assert_element('inventoryAddButton')

    def test_inventory_modal(self):

        self.assert_element('inventoryModal')

    def test_inventory_form(self):

        self.assert_element('inventoryForm')

    def test_inventory_batch_number(self):

        self.assert_element('inventoryBatchNumber')

    def test_inventory_units(self):

        self.assert_element('inventoryUnits')

    def test_inventory_expiry_date(self):

        self.assert_element('inventoryExpiryDate')


# ==================================================
# PHASE 16G STOCK SEARCH FRONTEND TESTS
# ==================================================

class FrontendStockSearchTests(SimpleTestCase):

    def get_page(self):

        return self.client.get(
            reverse('frontend:stock_search')
        )

    def test_stock_search_page_loads(self):

        self.assertEqual(
            self.get_page().status_code,
            200
        )

    def test_stock_search_template(self):

        self.assertTemplateUsed(
            self.get_page(),
            'frontend/pages/stock_search.html'
        )

    def test_stock_search_url(self):

        self.assertEqual(
            reverse('frontend:stock_search'),
            '/stock-search/'
        )

    def test_stock_search_form(self):

        self.assertContains(
            self.get_page(),
            'id="stockSearchForm"'
        )

    def test_stock_search_location_filters(self):

        response = self.get_page()

        self.assertContains(
            response,
            'id="stockCity"'
        )

        self.assertContains(
            response,
            'id="stockDistrict"'
        )

    def test_stock_search_minimum_units(self):

        self.assertContains(
            self.get_page(),
            'id="stockMinimumUnits"'
        )

    def test_stock_search_results(self):

        self.assertContains(
            self.get_page(),
            'id="stockSearchResults"'
        )

    def test_stock_confirmation_notice(self):

        self.assertContains(
            self.get_page(),
            'Stock confirmation required'
        )

    def test_inventory_stylesheet(self):

        self.assertIsNotNone(
            finders.find('css/inventory.css')
        )

    def test_inventory_javascript_modules(self):

        for filename in [

            'js/modules/inventory.js',

            'js/modules/inventory_service.js',

            'js/modules/inventory_charts.js',

            'js/modules/stock_search.js'

        ]:

            with self.subTest(filename=filename):

                self.assertIsNotNone(
                    finders.find(filename)
                )

