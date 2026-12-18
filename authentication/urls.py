from django.urls import path

from . import views

from .session_views import (
    browser_csrf,
    BrowserLoginView,
    BrowserRefreshView,
    BrowserLogoutView
)


urlpatterns = [

    # ==================================================
    # AUTHENTICATION URLs
    # ==================================================

    path(
        'register/',
        views.UserRegisterView.as_view(),
        name='register'
    ),

    path(
        'login/',
        views.LoginView.as_view(),
        name='login'
    ),

    path(
        'logout/',
        views.LogoutView.as_view(),
        name='logout'
    ),

    path(
        'token/refresh/',
        views.SecureTokenRefreshView.as_view(),
        name='token_refresh'
    ),

    path(
        'profile/',
        views.ProfileView.as_view(),
        name='profile'
    ),


    # ==================================================
    # BROWSER AUTHENTICATION URLs
    # ==================================================

    path(
        'browser/csrf/',
        browser_csrf,
        name='browser_csrf'
    ),

    path(
        'browser/login/',
        BrowserLoginView.as_view(),
        name='browser_login'
    ),

    path(
        'browser/refresh/',
        BrowserRefreshView.as_view(),
        name='browser_refresh'
    ),

    path(
        'browser/logout/',
        BrowserLogoutView.as_view(),
        name='browser_logout'
    ),


    # ==================================================
    # ADMINISTRATOR URLs
    # ==================================================

    path(
        'admin/users/',
        views.AdminUserListView.as_view(),
        name='admin_user_list'
    ),

    path(
        'admin/users/<int:pk>/',
        views.AdminUserDetailView.as_view(),
        name='admin_user_detail'
    ),

    path(
        'admin/users/<int:pk>/verify/',
        views.AccountVerificationView.as_view(),
        name='account_verification'
    ),

    path(
        'admin/users/<int:pk>/status/',
        views.AccountStatusView.as_view(),
        name='account_status'
    ),


    # ==================================================
    # ADMINISTRATIVE AUDIT URLs
    # ==================================================

    path(
        'admin/audit-logs/',
        views.AdminAuditLogListView.as_view(),
        name='admin_audit_log_list'
    ),

    path(
        'admin/audit-logs/<uuid:uuid>/',
        views.AdminAuditLogDetailView.as_view(),
        name='admin_audit_log_detail'
    ),

]