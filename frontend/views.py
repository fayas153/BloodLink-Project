from django.views.generic import TemplateView

from django.shortcuts import render

from django.http import JsonResponse


# ==================================================
# PUBLIC FRONTEND PAGES
# ==================================================

class HomeView(TemplateView):

    template_name = 'frontend/index.html'


class LoginPageView(TemplateView):

    template_name = 'frontend/auth/login.html'


class RegisterPageView(TemplateView):

    template_name = 'frontend/auth/register.html'


# ==================================================
# DASHBOARD PAGE
# ==================================================

class DashboardPageView(TemplateView):

    template_name = 'frontend/dashboards/gateway.html'

    def get_context_data(self, **kwargs):

        context = super().get_context_data(**kwargs)

        context['expected_role'] = self.kwargs.get(
            'role',
            ''
        )

        return context


# ==================================================
# PROFILE PAGE
# ==================================================

class ProfilePageView(TemplateView):

    template_name = 'frontend/pages/profile.html'


# ==================================================
# BLOOD REQUEST MANAGEMENT PAGE
# ==================================================

def blood_requests_page(request):

    return render(
        request,
        'frontend/pages/blood_requests.html'
    )


# ==================================================
# PHASE 16F - SMART DONOR MATCHING
# ==================================================

def donor_matching_page(request):

    return render(
        request,
        'frontend/pages/donor_matching.html'
    )


# ==================================================
# PHASE 16G - INVENTORY AND STOCK SEARCH
# ==================================================

def inventory_page(request):

    return render(
        request,
        'frontend/pages/inventory.html'
    )


def stock_search_page(request):

    return render(
        request,
        'frontend/pages/stock_search.html'
    )


# ==================================================
# PHASE 16H - DONATION MANAGEMENT
# ==================================================

class DonationsPageView(TemplateView):

    template_name = 'frontend/pages/donations.html'


# ==================================================
# PHASE 16H - DONATION HISTORY
# ==================================================

class DonationHistoryPageView(TemplateView):

    template_name = 'frontend/pages/donation_history.html'


# ==================================================
# PHASE 16H - BLOOD REQUEST FULFILLMENT
# ==================================================

class FulfillmentPageView(TemplateView):

    template_name = 'frontend/pages/fulfillment.html'

    def get_context_data(self, **kwargs):

        context = super().get_context_data(**kwargs)

        context['request_uuid'] = str(
            self.kwargs['uuid']
        )

        return context


# ==================================================
# PHASE 16I - NOTIFICATION MANAGEMENT
# ==================================================

class NotificationsPageView(TemplateView):

    template_name = 'frontend/pages/notifications.html'


# ==================================================
# PHASE 16I - USER REPORT MANAGEMENT
# ==================================================

class ReportsPageView(TemplateView):

    template_name = 'frontend/pages/reports.html'


# ==================================================
# PHASE 16J - ADMINISTRATION CENTER
# ==================================================

class AdministrationPageView(TemplateView):

    template_name = (
        'frontend/pages/administration.html'
    )


# ==================================================
# GLOBAL ERROR RESPONSE HANDLER
# ==================================================

def error_response(request, code, message):

    # Return JSON responses for API requests.

    if request.path.startswith('/api/'):

        return JsonResponse(
            {'detail': message},
            status=code
        )

    # Return custom HTML error pages for frontend requests.

    return render(
        request,
        f'frontend/errors/{code}.html',
        status=code
    )


# ==================================================
# HTTP 400 - BAD REQUEST
# ==================================================

def bad_request_view(request, exception):

    return error_response(
        request,
        400,
        'Invalid request.'
    )


# ==================================================
# HTTP 403 - PERMISSION DENIED
# ==================================================

def permission_denied_view(request, exception):

    return error_response(
        request,
        403,
        'Permission denied.'
    )


# ==================================================
# HTTP 404 - PAGE NOT FOUND
# ==================================================

def page_not_found_view(request, exception):

    return error_response(
        request,
        404,
        'Resource not found.'
    )


# ==================================================
# HTTP 500 - INTERNAL SERVER ERROR
# ==================================================

def server_error_view(request):

    return error_response(
        request,
        500,
        'Internal server error.'
    )