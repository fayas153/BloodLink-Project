from django.urls import path
from . import views
from .views import (

    NotificationListView,

    NotificationDetailView,

    NotificationReadStatusView,

    NotificationMarkAllReadView,

    NotificationUnreadCountView,

    NotificationDeleteView

)

from .views import (

    AdminDashboardView,

    AdminAnalyticsView,

    ReportListCreateView,

    ReportDetailView,

    AdminReportListView,

    AdminReportDetailView,

    AdminReportReviewView

)

from .views import (

    DonationListCreateView,

    DonationDetailView,

    DonationCompleteView,

    DonationCancelView,

    DonationSummaryView,

    DonorEligibilityInformationView,

    BloodRequestFulfillmentCreateView,

    BloodRequestFulfillmentSummaryView

)

from .views import (

    HospitalListCreateView,

    HospitalDetailView,

    HospitalMeView,

    BloodBankListCreateView,

    BloodBankDetailView,

    BloodBankMeView,

    BloodInventoryListCreateView,

    BloodInventoryRetrieveUpdateDestroyView,

    BloodInventorySummaryView,

    BloodStockSearchView

)


urlpatterns = [

    path(
        'donors/',
        views.DonorListCreateView.as_view(),
        name='donor_list_create'
    ),

    path(
        'donors/me/',
        views.DonorMeView.as_view(),
        name='donor_me'
    ),

    path(
        'donors/me/availability/',
        views.DonorAvailabilityView.as_view(),
        name='donor_availability'
    ),

    path(
        'donors/me/donations/',
        views.DonorDonationHistoryView.as_view(),
        name='donor_donation_history'
    ),

    path(
        'donors/<uuid:uuid>/',
        views.DonorRetrieveUpdateDestroyView.as_view(),
        name='donor_detail'
    ),
    
    # ==================================================
    # ADMIN DASHBOARD
    # ==================================================

    path(

        'admin/dashboard/',

        AdminDashboardView.as_view(),

        name='admin_dashboard'

    ),

    path(

        'admin/analytics/<str:section>/',

        AdminAnalyticsView.as_view(),

        name='admin_analytics'

    ),


    # ==================================================
    # USER REPORTS
    # ==================================================

    path(

        'reports/',

        ReportListCreateView.as_view(),

        name='report_list_create'

    ),

    path(

        'reports/<uuid:uuid>/',

        ReportDetailView.as_view(),

        name='report_detail'

    ),


    # ==================================================
    # ADMIN REPORT MANAGEMENT
    # ==================================================

    path(

        'admin/reports/',

        AdminReportListView.as_view(),

        name='admin_report_list'

    ),

    path(

        'admin/reports/<uuid:uuid>/',

        AdminReportDetailView.as_view(),

        name='admin_report_detail'

    ),

    path(

        'admin/reports/<uuid:uuid>/review/',

        AdminReportReviewView.as_view(),

        name='admin_report_review'

    ),

    ]

# Blood Request URLs

urlpatterns += [

    path(
        'requests/',
        views.BloodRequestListCreateView.as_view(),
        name='blood_request_list_create'
    ),

    path(
        'requests/me/',
        views.BloodRequestMeView.as_view(),
        name='blood_request_me'
    ),

    path(
        'requests/<uuid:uuid>/',
        views.BloodRequestRetrieveUpdateDestroyView.as_view(),
        name='blood_request_detail'
    ),

    path(
        'requests/<uuid:uuid>/status/',
        views.BloodRequestStatusView.as_view(),
        name='blood_request_status'
    ),

    path(
        'requests/<uuid:uuid>/respond/',
        views.DonorResponseCreateView.as_view(),
        name='blood_request_respond'
    ),

    path(
        'requests/<uuid:uuid>/responses/',
        views.DonorResponseListView.as_view(),
        name='blood_request_responses'
    ),

    path(
        'requests/<uuid:uuid>/tracking/',
        views.RequestTrackingListView.as_view(),
        name='blood_request_tracking'
    ),

]


# Smart Donor Search URLs

urlpatterns += [

    path(

        'donors/search/',

        views.SmartDonorSearchView.as_view(),

        name='smart_donor_search'

    ),

    path(

        'requests/<uuid:uuid>/matching-donors/',

        views.BloodRequestDonorMatchView.as_view(),

        name='blood_request_matching_donors'

    ),

]


# Phase 11 - Gemini AI URLs

urlpatterns += [

    path(

        'requests/<uuid:uuid>/ai-priority/',

        views.GenerateDonorPriorityWithAIView.as_view(),

        name='ai_donor_priority'

    ),
    
        # Notification APIs

    path(

        'notifications/',

        NotificationListView.as_view(),

        name='notification_list'

    ),

    path(

        'notifications/unread-count/',

        NotificationUnreadCountView.as_view(),

        name='notification_unread_count'

    ),

    path(

        'notifications/mark-all-read/',

        NotificationMarkAllReadView.as_view(),

        name='notification_mark_all_read'

    ),

    path(

        'notifications/<uuid:uuid>/',

        NotificationDetailView.as_view(),

        name='notification_detail'

    ),

    path(

        'notifications/<uuid:uuid>/read/',

        NotificationReadStatusView.as_view(),

        name='notification_read_status'

    ),

    path(

        'notifications/<uuid:uuid>/delete/',

        NotificationDeleteView.as_view(),

        name='notification_delete'

    ),
    
        # ==================================================
    # HOSPITAL APIs
    # ==================================================

    path(

        'hospitals/',

        HospitalListCreateView.as_view(),

        name='hospital_list_create'

    ),

    path(

        'hospitals/me/',

        HospitalMeView.as_view(),

        name='hospital_me'

    ),

    path(

        'hospitals/<uuid:uuid>/',

        HospitalDetailView.as_view(),

        name='hospital_detail'

    ),


    # ==================================================
    # BLOOD BANK APIs
    # ==================================================

    path(

        'blood-banks/',

        BloodBankListCreateView.as_view(),

        name='blood_bank_list_create'

    ),

    path(

        'blood-banks/me/',

        BloodBankMeView.as_view(),

        name='blood_bank_me'

    ),

    path(

        'blood-banks/<uuid:uuid>/',

        BloodBankDetailView.as_view(),

        name='blood_bank_detail'

    ),


    # ==================================================
    # INVENTORY APIs
    # ==================================================

    path(

        'inventory/',

        BloodInventoryListCreateView.as_view(),

        name='inventory_list_create'

    ),

    path(

        'inventory/summary/',

        BloodInventorySummaryView.as_view(),

        name='inventory_summary'

    ),

    path(

        'inventory/search/',

        BloodStockSearchView.as_view(),

        name='blood_stock_search'

    ),

    path(

        'inventory/<uuid:uuid>/',

        BloodInventoryRetrieveUpdateDestroyView.as_view(),

        name='inventory_detail'

    ),
    
        # ==================================================
    # DONATION APIs
    # ==================================================

    path(

        'donations/',

        DonationListCreateView.as_view(),

        name='donation_list_create'

    ),

    path(

        'donations/summary/',

        DonationSummaryView.as_view(),

        name='donation_summary'

    ),

    path(

        'donations/<uuid:uuid>/',

        DonationDetailView.as_view(),

        name='donation_detail'

    ),

    path(

        'donations/<uuid:uuid>/complete/',

        DonationCompleteView.as_view(),

        name='donation_complete'

    ),

    path(

        'donations/<uuid:uuid>/cancel/',

        DonationCancelView.as_view(),

        name='donation_cancel'

    ),

    path(

        'donors/me/eligibility/',

        DonorEligibilityInformationView.as_view(),

        name='donor_eligibility'

    ),

    path(

        'requests/<uuid:uuid>/fulfillments/',

        BloodRequestFulfillmentCreateView.as_view(),

        name='request_fulfillment_create'

    ),

    path(

        'requests/<uuid:uuid>/fulfillment-summary/',

        BloodRequestFulfillmentSummaryView.as_view(),

        name='request_fulfillment_summary'

    ),
    
    path(
    'requests/<uuid:uuid>/report-participants/',
    views.ReportParticipantListView.as_view(),
    name='report_participant_list'
    ),

]


