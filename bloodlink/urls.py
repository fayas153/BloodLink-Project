from django.contrib import admin

from django.urls import path, include

from django.conf import settings

from django.conf.urls.static import static

from .health import (
    health_check,
    readiness_check
)


# ==================================================
# MAIN URL CONFIGURATION
# ==================================================

urlpatterns = [

    # Django Administration

    path(
        'admin/',
        admin.site.urls
    ),


    # Authentication API

    path(
        'api/auth/',
        include('authentication.urls')
    ),


    # Blood Management API

    path(
        'api/blood/',
        include('blood.urls')
    ),


    # BloodLink Frontend

    path(
        '',
        include('frontend.urls')
    ),
    
    path(
    'health/',
    health_check,
    name='health'
    ),

    path(
        'ready/',
        readiness_check,
        name='readiness'
    ),

]


# ==================================================
# DEVELOPMENT MEDIA FILES
# ==================================================

if settings.DEBUG:

    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )


# ==================================================
# GLOBAL ERROR HANDLERS
# ==================================================

handler400 = 'frontend.views.bad_request_view'

handler403 = 'frontend.views.permission_denied_view'

handler404 = 'frontend.views.page_not_found_view'

handler500 = 'frontend.views.server_error_view'