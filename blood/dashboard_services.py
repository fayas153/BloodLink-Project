from datetime import timedelta

from django.db.models import Count, Sum, Q

from django.db.models.functions import TruncMonth

from django.utils import timezone

from authentication.models import (
    Profile,
    RoleChoices
)

from .models import (

    DonorProfile,
    Hospital,
    BloodBank,
    BloodRequest,
    BloodInventory,
    Donation,
    BloodRequestFulfillment,
    Report,
    BloodGroupChoices,
    BloodComponentChoices,
    RequestStatusChoices,
    DonationStatusChoices,
    UrgencyChoices,
    ReportStatusChoices

)

# ==================================================
# ANALYTICS HELPERS
# ==================================================

def sum_field(queryset, field):

    return queryset.aggregate(

        total=Sum(field)

    )['total'] or 0


def choice_counts(queryset, field, choices):

    rows = queryset.values(

        field

    ).annotate(

        total=Count('pk')

    )

    counts = {

        row[field]: row['total']

        for row in rows

    }

    return {

        value: counts.get(value, 0)

        for value, label in choices

    }


def chart_data(label, values):

    return {

        'labels': list(values.keys()),

        'datasets': [

            {

                'label': label,

                'data': list(values.values())

            }

        ]

    }


def filter_dates(queryset, field, filters):

    start_date = filters.get('start_date')

    end_date = filters.get('end_date')

    if start_date:

        queryset = queryset.filter(

            **{
                f'{field}__gte': start_date
            }

        )

    if end_date:

        queryset = queryset.filter(

            **{
                f'{field}__lte': end_date
            }

        )

    return queryset

# ==================================================
# USER ANALYTICS
# ==================================================

def get_user_statistics(filters):

    users = Profile.objects.all()

    if filters.get('role'):

        users = users.filter(
            role=filters['role']
        )

    if filters.get('city'):

        users = users.filter(
            city__iexact=filters['city']
        )

    if filters.get('district'):

        users = users.filter(
            district__iexact=filters['district']
        )

    role_counts = choice_counts(

        users,

        'role',

        RoleChoices.choices

    )

    return {

        'total_users': users.count(),

        'active_users': users.filter(
            is_active=True
        ).count(),

        'inactive_users': users.filter(
            is_active=False
        ).count(),

        'verified_users': users.filter(
            is_verified=True
        ).count(),

        'unverified_users': users.filter(
            is_verified=False
        ).count(),

        'users_by_role': role_counts,

        'chart': chart_data(
            'Users by role',
            role_counts
        )

    }
    
# ==================================================
# DONOR ANALYTICS
# ==================================================

def get_donor_statistics(filters):

    donors = DonorProfile.objects.filter(

        active_status=True,

        user__is_active=True,

        user__role=RoleChoices.DONOR

    )

    if filters.get('blood_group'):

        donors = donors.filter(

            blood_group=filters['blood_group']

        )

    if filters.get('city'):

        donors = donors.filter(

            user__city__iexact=filters['city']

        )

    if filters.get('district'):

        donors = donors.filter(

            user__district__iexact=filters['district']

        )

    available = donors.filter(

        is_available=True,

        user__is_verified=True

    )

    group_counts = choice_counts(

        donors,

        'blood_group',

        BloodGroupChoices.choices

    )

    available_counts = choice_counts(

        available,

        'blood_group',

        BloodGroupChoices.choices

    )

    return {

        'total_donors': donors.count(),

        'verified_donors': donors.filter(

            user__is_verified=True

        ).count(),

        'unverified_donors': donors.filter(

            user__is_verified=False

        ).count(),

        'available_donors': available.count(),

        'unavailable_donors': donors.filter(

            is_available=False

        ).count(),

        'donors_with_donation_history': donors.filter(

            last_donation_date__isnull=False

        ).count(),

        'emergency_email_subscribers': donors.filter(

            receive_emergency_emails=True

        ).count(),

        'donors_by_blood_group': group_counts,

        'available_by_blood_group': available_counts,

        'chart': {

            'labels': list(group_counts.keys()),

            'datasets': [

                {

                    'label': 'Total donors',

                    'data': list(group_counts.values())

                },

                {

                    'label': 'Verified available donors',

                    'data': list(available_counts.values())

                }

            ]

        }

    }
    
# ==================================================
# BLOOD REQUEST ANALYTICS
# ==================================================

def get_request_statistics(filters):

    requests = BloodRequest.objects.filter(

        active_status=True

    )

    requests = filter_dates(

        requests,

        'created_at__date',

        filters

    )

    if filters.get('blood_group'):

        requests = requests.filter(

            blood_group=filters['blood_group']

        )

    if filters.get('city'):

        requests = requests.filter(

            hospital__user__city__iexact=filters['city']

        )

    if filters.get('district'):

        requests = requests.filter(

            hospital__user__district__iexact=filters['district']

        )

    open_requests = requests.filter(

        status__in=[

            RequestStatusChoices.PENDING,

            RequestStatusChoices.ACCEPTED,

            RequestStatusChoices.IN_PROGRESS

        ]

    )

    current_requests = open_requests.filter(

        required_date__gt=timezone.now()

    )

    status_counts = choice_counts(

        requests,

        'status',

        RequestStatusChoices.choices

    )

    urgency_counts = choice_counts(

        requests,

        'urgency',

        UrgencyChoices.choices

    )

    completed = requests.filter(

        status=RequestStatusChoices.COMPLETED

    ).count()

    total = requests.count()

    return {

        'total_requests': total,

        'active_requests': current_requests.count(),

        'overdue_open_requests': open_requests.filter(

            required_date__lte=timezone.now()

        ).count(),

        'emergency_requests': current_requests.filter(

            urgency=UrgencyChoices.EMERGENCY

        ).count(),

        'completed_requests': completed,

        'total_units_requested': sum_field(

            requests,

            'units_required'

        ),

        'completion_percentage': round(

            completed / total * 100,

            2

        ) if total else 0,

        'requests_by_status': status_counts,

        'requests_by_urgency': urgency_counts,

        'status_chart': chart_data(

            'Blood request status',

            status_counts

        ),

        'urgency_chart': chart_data(

            'Blood request urgency',

            urgency_counts

        )

    }
    
# ==================================================
# DONATION AND FULFILLMENT ANALYTICS
# ==================================================

def get_donation_statistics(filters):

    donations = Donation.objects.filter(

        active_status=True

    )

    donations = filter_dates(

        donations,

        'donation_date',

        filters

    )

    if filters.get('blood_group'):

        donations = donations.filter(

            blood_group=filters['blood_group']

        )

    if filters.get('city'):

        donations = donations.filter(

            Q(

                hospital__user__city__iexact=filters['city']

            )

            |

            Q(

                blood_bank__user__city__iexact=filters['city']

            )

        )

    if filters.get('district'):

        donations = donations.filter(

            Q(

                hospital__user__district__iexact=filters['district']

            )

            |

            Q(

                blood_bank__user__district__iexact=filters['district']

            )

        )

    completed = donations.filter(

        status=DonationStatusChoices.COMPLETED,

        verified_by__isnull=False,

        verified_at__isnull=False

    )

    fulfillments = BloodRequestFulfillment.objects.filter(

        active_status=True,

        donation__in=completed

    )

    status_counts = choice_counts(

        donations,

        'status',

        DonationStatusChoices.choices

    )

    return {

        'total_donations': donations.count(),

        'scheduled_donations': donations.filter(

            status=DonationStatusChoices.SCHEDULED

        ).count(),

        'completed_donations': completed.count(),

        'cancelled_donations': donations.filter(

            status=DonationStatusChoices.CANCELLED

        ).count(),

        'verified_donated_units': sum_field(

            completed,

            'units_donated'

        ),

        'fulfillment_records': fulfillments.count(),

        'verified_fulfilled_units': sum_field(

            fulfillments,

            'units_fulfilled'

        ),

        'hospital_completed_donations': completed.filter(

            hospital__isnull=False

        ).count(),

        'blood_bank_completed_donations': completed.filter(

            blood_bank__isnull=False

        ).count(),

        'donations_by_status': status_counts,

        'chart': chart_data(

            'Donation status',

            status_counts

        )

    }
    
# ==================================================
# REPORT ANALYTICS
# ==================================================

def get_report_statistics(filters):

    reports = Report.objects.filter(

        active_status=True

    )

    reports = filter_dates(

        reports,

        'created_at__date',

        filters

    )

    status_counts = choice_counts(

        reports,

        'status',

        ReportStatusChoices.choices

    )

    return {

        'total_reports': reports.count(),

        'pending_reports': status_counts.get(

            ReportStatusChoices.PENDING,

            0

        ),

        'under_review_reports': status_counts.get(

            ReportStatusChoices.UNDER_REVIEW,

            0

        ),

        'resolved_reports': status_counts.get(

            ReportStatusChoices.RESOLVED,

            0

        ),

        'rejected_reports': status_counts.get(

            ReportStatusChoices.REJECTED,

            0

        ),

        'reports_by_status': status_counts,

        'chart': chart_data(

            'Report status',

            status_counts

        )

    }
    
# ==================================================
# MONTHLY ANALYTICS
# ==================================================

def previous_month(value):

    return (

        value.replace(day=1)

        - timedelta(days=1)

    ).replace(day=1)


def get_monthly_statistics(months=6):

    today = timezone.localdate()

    current_month = today.replace(day=1)

    month_list = [current_month]

    for index in range(months - 1):

        month_list.append(

            previous_month(month_list[-1])

        )

    month_list.reverse()

    start_date = month_list[0]

    month_keys = [

        value.strftime('%Y-%m')

        for value in month_list

    ]

    requests = BloodRequest.objects.filter(

        active_status=True,

        created_at__date__gte=start_date,

        created_at__date__lte=today

    ).annotate(

        month=TruncMonth('created_at')

    ).values(

        'month'

    ).annotate(

        total=Count('pk')

    )

    donations = Donation.objects.filter(

        active_status=True,

        status=DonationStatusChoices.COMPLETED,

        verified_by__isnull=False,

        verified_at__isnull=False,

        donation_date__gte=start_date,

        donation_date__lte=today

    ).annotate(

        month=TruncMonth('donation_date')

    ).values(

        'month'

    ).annotate(

        total=Count('pk')

    )

    request_counts = {

        row['month'].strftime('%Y-%m'): row['total']

        for row in requests

    }

    donation_counts = {

        row['month'].strftime('%Y-%m'): row['total']

        for row in donations

    }

    return {

        'labels': month_keys,

        'datasets': [

            {

                'label': 'Blood requests',

                'data': [

                    request_counts.get(month, 0)

                    for month in month_keys

                ]

            },

            {

                'label': 'Completed donations',

                'data': [

                    donation_counts.get(month, 0)

                    for month in month_keys

                ]

            }

        ]

    }
    
# ==================================================
# INSTITUTION ANALYTICS
# ==================================================

def get_institution_statistics(filters):
    hospitals = Hospital.objects.filter(active_status=True)
    banks = BloodBank.objects.filter(active_status=True)

    for field in ('city', 'district'):
        if filters.get(field):
            lookup = {f'user__{field}__iexact': filters[field]}
            hospitals = hospitals.filter(**lookup)
            banks = banks.filter(**lookup)

    verified_hospitals = hospitals.filter(user__is_active=True, user__is_verified=True)
    verified_banks = banks.filter(user__is_active=True, user__is_verified=True)
    counts = {'Hospital': hospitals.count(), 'Blood Bank': banks.count()}

    return {
        'hospitals': {
            'total_institutions': counts['Hospital'],
            'verified_institutions': verified_hospitals.count(),
            'unverified_institutions': hospitals.filter(user__is_verified=False).count(),
        },
        'blood_banks': {
            'total_institutions': counts['Blood Bank'],
            'verified_institutions': verified_banks.count(),
            'unverified_institutions': banks.filter(user__is_verified=False).count(),
        },
        'total_hospitals': counts['Hospital'],
        'total_blood_banks': counts['Blood Bank'],
        'total_institutions': sum(counts.values()),
        'verified_hospitals': verified_hospitals.count(),
        'verified_blood_banks': verified_banks.count(),
        'unverified_hospitals': hospitals.filter(user__is_verified=False).count(),
        'unverified_blood_banks': banks.filter(user__is_verified=False).count(),
        'chart': chart_data('Institutions by type', counts)
    }


# ==================================================
# INVENTORY ANALYTICS
# ==================================================

def get_inventory_statistics(filters):
    today = timezone.localdate()
    inventory = BloodInventory.objects.filter(active_status=True)

    if filters.get('blood_group'):
        inventory = inventory.filter(blood_group=filters['blood_group'])
    if filters.get('blood_component'):
        inventory = inventory.filter(blood_component=filters['blood_component'])
    for field in ('city', 'district'):
        if filters.get(field):
            inventory = inventory.filter(
                Q(**{f'hospital__user__{field}__iexact': filters[field]})
                | Q(**{f'blood_bank__user__{field}__iexact': filters[field]})
            )

    available = inventory.filter(expiry_date__gte=today, units_available__gt=0)
    expired = inventory.filter(expiry_date__lt=today)
    expiring = available.filter(expiry_date__lte=today + timedelta(days=7))
    rows = available.values('blood_group').annotate(total=Sum('units_available'))
    totals = {row['blood_group']: row['total'] for row in rows}
    group_units = {value: totals.get(value, 0) for value, label in BloodGroupChoices.choices}

    available_units = sum_field(available, 'units_available')

    return {
        'total_batches': inventory.count(),
        'available_batches': available.count(),
        'expired_batches': expired.count(),
        'expiring_batches': expiring.count(),
        'out_of_stock_batches': inventory.filter(units_available=0).count(),
        'available_units': available_units,
        'total_available_units': available_units,
        'expired_units': sum_field(expired, 'units_available'),
        'expiring_units': sum_field(expiring, 'units_available'),
        'units_by_blood_group': group_units,
        'chart': chart_data('Available units by blood group', group_units)
    }


# ==================================================
# COMPLETE ADMIN DASHBOARD
# ==================================================

def get_dashboard_statistics(filters):

    return {

        'generated_at': timezone.now(),

        'users': get_user_statistics(filters),

        'institutions': get_institution_statistics(filters),

        'donors': get_donor_statistics(filters),

        'blood_requests': get_request_statistics(filters),

        'inventory': get_inventory_statistics(filters),

        'donations': get_donation_statistics(filters),

        'reports': get_report_statistics(filters),

        'monthly_activity': get_monthly_statistics(

            filters.get('months', 6)

        )

    }
    
    