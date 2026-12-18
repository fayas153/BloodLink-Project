from django.urls import path

from . import views


app_name = 'frontend'


urlpatterns = [

    # Public pages

    path(
        '',
        views.HomeView.as_view(),
        name='home'
    ),

    path(
        'login/',
        views.LoginPageView.as_view(),
        name='login'
    ),

    path(
        'register/',
        views.RegisterPageView.as_view(),
        name='register'
    ),

    # Dashboard gateway

    path(
        'dashboard/',
        views.DashboardPageView.as_view(),
        name='dashboard'
    ),

    # Donor dashboard

    path(
        'dashboard/donor/',
        views.DashboardPageView.as_view(),
        {'role': 'Donor'},
        name='donor_dashboard'
    ),

    # Requester dashboard

    path(
        'dashboard/requester/',
        views.DashboardPageView.as_view(),
        {'role': 'Requester'},
        name='requester_dashboard'
    ),

    # Hospital dashboard

    path(
        'dashboard/hospital/',
        views.DashboardPageView.as_view(),
        {'role': 'Hospital'},
        name='hospital_dashboard'
    ),

    # Blood bank dashboard

    path(
        'dashboard/blood-bank/',
        views.DashboardPageView.as_view(),
        {'role': 'Blood Bank'},
        name='blood_bank_dashboard'
    ),

    # Administrator dashboard

    path(
        'dashboard/admin/',
        views.DashboardPageView.as_view(),
        {'role': 'ADMIN'},
        name='admin_dashboard'
    ),

    # User profile

    path(
        'profile/',
        views.ProfilePageView.as_view(),
        name='profile'
    ),
    
    path(
    'blood-requests/',
    views.blood_requests_page,
    name='blood_requests'
    ),
    
    path(
    'donor-matching/',
    views.donor_matching_page,
    name='donor_matching'
    ),
    
    path(
    'inventory/',
    views.inventory_page,
    name='inventory'
    ),

    path(
        'stock-search/',
        views.stock_search_page,
        name='stock_search'
    ),
    
    path(
    'donations/',
    views.DonationsPageView.as_view(),
    name='donations'
    ),

    path(
        'donation-history/',
        views.DonationHistoryPageView.as_view(),
        name='donation_history'
    ),

    path(
        'requests/<uuid:uuid>/fulfillment/',
        views.FulfillmentPageView.as_view(),
        name='fulfillment'
    ),
    
    path(
    'notifications/',
    views.NotificationsPageView.as_view(),
    name='notifications'
    ),

    path(
        'reports/',
        views.ReportsPageView.as_view(),
        name='reports'
    ),
    
    path(
    'administration/',
    views.AdministrationPageView.as_view(),
    name='administration'
    ),
        

]