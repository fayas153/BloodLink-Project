import json

from pathlib import Path

from django.test import (
    SimpleTestCase,
    RequestFactory,
    override_settings
)

from django.urls import reverse

from django.contrib.staticfiles import finders

from frontend.views import (
    bad_request_view,
    permission_denied_view,
    page_not_found_view,
    server_error_view
)


class FinalIntegrationTests(SimpleTestCase):

    def setUp(self):

        self.factory = RequestFactory()

        self.home = reverse('frontend:home')


    def read_static(self, filename):

        path = finders.find(filename)

        self.assertIsNotNone(path)

        return Path(path).read_text(

            encoding='utf-8'

        )


    def test_home_returns_200(self):

        self.assertEqual(

            self.client.get(self.home).status_code,

            200

        )


    def test_skip_navigation(self):

        self.assertContains(

            self.client.get(self.home),

            'class="skip-navigation"'

        )


    def test_main_content_exists(self):

        self.assertContains(

            self.client.get(self.home),

            'id="main-content"',

            count=1

        )


    def test_global_toast_container(self):

        self.assertContains(

            self.client.get(self.home),

            'id="globalToastContainer"',

            count=1

        )


    def test_integration_stylesheet(self):

        self.assertContains(

            self.client.get(self.home),

            'css/integration.css'

        )


    def test_integration_script(self):

        self.assertContains(

            self.client.get(self.home),

            'js/modules/integration.js'

        )


    def test_landing_role_section(self):

        self.assertContains(

            self.client.get(self.home),

            'id="platform-workflow"'

        )


    def test_medical_notice(self):

        self.assertContains(

            self.client.get(self.home),

            'qualified healthcare'

        )


    def test_bad_request_page(self):

        request = self.factory.get('/invalid/')

        response = bad_request_view(

            request,

            Exception()

        )

        self.assertEqual(response.status_code, 400)


    def test_permission_denied_page(self):

        request = self.factory.get('/restricted/')

        response = permission_denied_view(

            request,

            Exception()

        )

        self.assertEqual(response.status_code, 403)


    def test_not_found_page(self):

        request = self.factory.get('/missing/')

        response = page_not_found_view(

            request,

            Exception()

        )

        self.assertEqual(response.status_code, 404)


    def test_server_error_page(self):

        request = self.factory.get('/error/')

        response = server_error_view(request)

        self.assertEqual(response.status_code, 500)


    def test_api_bad_request_json(self):

        request = self.factory.get('/api/invalid/')

        response = bad_request_view(

            request,

            Exception()

        )

        self.assertEqual(response.status_code, 400)

        self.assertIn(

            'detail',

            json.loads(response.content)

        )


    def test_api_permission_denied_json(self):

        request = self.factory.get('/api/restricted/')

        response = permission_denied_view(

            request,

            Exception()

        )

        self.assertEqual(response.status_code, 403)

        self.assertEqual(

            response['Content-Type'],

            'application/json'

        )


    def test_api_not_found_json(self):

        request = self.factory.get('/api/missing/')

        response = page_not_found_view(

            request,

            Exception()

        )

        self.assertEqual(response.status_code, 404)

        self.assertIn(

            'detail',

            json.loads(response.content)

        )


    def test_api_server_error_json(self):

        request = self.factory.get('/api/error/')

        response = server_error_view(request)

        self.assertEqual(response.status_code, 500)

        self.assertEqual(

            response['Content-Type'],

            'application/json'

        )


    @override_settings(DEBUG=False)
    def test_real_unknown_frontend_url(self):

        response = self.client.get(

            '/nonexistent-bloodlink-page/'

        )

        self.assertEqual(response.status_code, 404)

        self.assertTemplateUsed(

            response,

            'frontend/errors/404.html'

        )


    @override_settings(DEBUG=False)
    def test_real_unknown_api_url(self):

        response = self.client.get(

            '/api/nonexistent-bloodlink-endpoint/'

        )

        self.assertEqual(response.status_code, 404)

        self.assertIn('detail', response.json())


    def test_error_does_not_expose_exception(self):

        request = self.factory.get('/missing/')

        response = page_not_found_view(

            request,

            Exception('PRIVATE_INTERNAL_EXCEPTION')

        )

        self.assertNotIn(

            b'PRIVATE_INTERNAL_EXCEPTION',

            response.content

        )


    def test_responsive_css(self):

        source = self.read_static(

            'css/integration.css'

        )

        self.assertIn(

            '@media (max-width: 767px)',

            source

        )


    def test_keyboard_focus_style(self):

        source = self.read_static(

            'css/integration.css'

        )

        self.assertIn(':focus-visible', source)


    def test_reduced_motion_style(self):

        source = self.read_static(

            'css/integration.css'

        )

        self.assertIn(

            'prefers-reduced-motion',

            source

        )


    def test_hidden_elements_protected(self):

        source = self.read_static(

            'css/integration.css'

        )

        self.assertIn('[hidden]', source)


    def test_safe_toast_text(self):

        source = self.read_static(

            'js/modules/integration.js'

        )

        self.assertIn('text.textContent', source)

        self.assertNotIn('.innerHTML', source)


    def test_loading_state(self):

        source = self.read_static(

            'js/modules/integration.js'

        )

        self.assertIn('aria-busy', source)


    def test_loading_cleanup(self):

        source = self.read_static(

            'js/modules/integration.js'

        )

        self.assertIn('finally', source)


    def test_offline_handling(self):

        source = self.read_static(

            'js/modules/integration.js'

        )

        self.assertIn('"offline"', source)


    def test_online_handling(self):

        source = self.read_static(

            'js/modules/integration.js'

        )

        self.assertIn('"online"', source)


    def test_lazy_image_support(self):

        source = self.read_static(

            'js/modules/integration.js'

        )

        self.assertIn('image.loading = "lazy"', source)


    def test_active_navigation_support(self):

        source = self.read_static(

            'js/modules/integration.js'

        )

        self.assertIn('"aria-current"', source)