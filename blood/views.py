from django.shortcuts import get_object_or_404
from django.db import IntegrityError, transaction

from rest_framework import status

from rest_framework.response import Response

from rest_framework.generics import (
    ListCreateAPIView,
    RetrieveUpdateDestroyAPIView,
    ListAPIView
)

from django.shortcuts import get_object_or_404

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import NotFound

from authentication.models import Profile, RoleChoices

from .models import BloodRequest
from .report_services import get_request_participants

from .models import Report

from .permissions import ReportOwnerPermission

from .serializers import (

    ReportSubmissionSerializer,

    UserReportAPISerializer,

    AdminReportAPISerializer,

    ReportReviewSerializer

)

from .serializers import (
    ReportSubmissionSerializer,
    UserReportAPISerializer,
    AdminReportAPISerializer,
    ReportReviewSerializer
)

from .report_services import (

    submit_report,

    review_report

)

from authentication.permissions import IsAdmin

from .serializers import (
    AdminDashboardFilterSerializer
)

from .dashboard_services import (

    get_dashboard_statistics,

    get_user_statistics,

    get_institution_statistics,

    get_donor_statistics,

    get_request_statistics,

    get_inventory_statistics,

    get_donation_statistics,

    get_report_statistics,

    get_monthly_statistics

)

from rest_framework.views import APIView

from rest_framework.exceptions import ValidationError

from django_filters.rest_framework import (
    DjangoFilterBackend
)

from rest_framework.filters import (
    SearchFilter,
    OrderingFilter
)

from authentication.permissions import (
    IsAdmin,
    IsDonor
)

from .models import (
    DonorProfile,
    Donation
)

from .serializers import (
    DonorProfileSerializer,
    DonorSummarySerializer,
    DonorAvailabilitySerializer,
    DonationSerializer
)

from .permissions import (
    DonorListCreatePermission,
    DonorDetailPermission
)


from django.db.models import Q

from django.utils import timezone

from rest_framework.exceptions import (
    PermissionDenied
)

from authentication.models import RoleChoices

from authentication.permissions import (
    IsVerifiedDonor,
    IsVerifiedHospital,
    CanCreateBloodRequest
)

from .models import (
    BloodRequest,
    DonorResponse,
    RequestTracking,
    RequestStatusChoices,
    ResponseStatusChoices
)

from .serializers import (
    BloodRequestManagementSerializer,
    BloodRequestPublicSerializer,
    BloodRequestStatusSerializer,
    DonorResponseInputSerializer,
    DonorResponseOutputSerializer,
    RequestTrackingOutputSerializer
)

from .permissions import (
    BloodRequestAccessPermission,
    BloodRequestOwnerPermission,
    BloodRequestManagementPermission
)

from rest_framework.permissions import (
    SAFE_METHODS as SAFE_REQUEST_METHODS
)


from bloodlink.utils import (

    generate_donor_priority,

    generate_fallback_plan

)

from .permissions import (

    AIDonorPriorityPermission

)

from .serializers import (

    AIDonorPriorityInputSerializer,

    AIDonorPriorityPlanSerializer

)

from .services import (

    notify_emergency_donors,

    notify_donor_response,

    notify_request_status

)

from django.db import transaction

from .models import Notification

from .permissions import NotificationOwnerPermission

from .serializers import (

    NotificationAPISerializer,

    NotificationReadStatusSerializer

)

from rest_framework.generics import RetrieveAPIView

from datetime import timedelta

from django.db import IntegrityError, transaction

from django.db.models import Q, Sum, Count

from django.shortcuts import get_object_or_404

from django.utils import timezone

from rest_framework import status

from rest_framework.response import Response

from rest_framework.views import APIView

from rest_framework.generics import (

    ListCreateAPIView,

    RetrieveAPIView,

    RetrieveUpdateAPIView,

    RetrieveUpdateDestroyAPIView,

    ListAPIView

)

from rest_framework.exceptions import (

    ValidationError,

    PermissionDenied

)

from authentication.permissions import (

    IsAdmin,

    IsHospital,

    IsBloodBank

)

from .models import (

    Hospital,

    BloodBank,

    BloodInventory

)

from .permissions import (

    HospitalProfilePermission,

    BloodBankProfilePermission,

    InventoryManagementPermission,

    BloodStockSearchPermission

)

from .serializers import (

    HospitalSerializer,

    BloodBankSerializer,

    HospitalDirectorySerializer,

    BloodBankDirectorySerializer,

    BloodInventoryManagementSerializer,

    BloodStockSearchInputSerializer,

    BloodStockResultSerializer

)

from django.db.models import Sum

from django.utils import timezone

from django.shortcuts import get_object_or_404

from rest_framework import status

from rest_framework.response import Response

from rest_framework.views import APIView

from rest_framework.generics import (
    ListCreateAPIView,
    RetrieveAPIView,
    ListAPIView
)

from authentication.permissions import (
    IsAdmin,
    IsDonor
)

from .models import (

    Donation,
    DonorProfile,
    DonationStatusChoices,
    BloodRequestFulfillment

)

from .permissions import (

    DonationManagementPermission,
    FulfillmentVerificationPermission,
    BloodRequestManagementPermission

)

from .serializers import (

    DonationScheduleSerializer,
    DonationCompleteSerializer,
    DonationCancelSerializer,
    DonationAPISerializer,
    FulfillmentCreateSerializer,
    FulfillmentAPISerializer

)

from .donation_services import (

    schedule_donation,
    complete_donation,
    cancel_donation,
    record_request_fulfillment,
    get_fulfilled_units

)

# Donor List and Create View

class DonorListCreateView(ListCreateAPIView):

    permission_classes = [
        DonorListCreatePermission
    ]

    filter_backends = [
        DjangoFilterBackend,
        SearchFilter,
        OrderingFilter
    ]

    filterset_fields = [
        'blood_group',
        'is_available',
        'user__city',
        'user__district',
        'user__state',
        'user__is_verified',
    ]

    search_fields = [
        'blood_group',
        'user__city',
        'user__district',
        'user__state',
    ]

    ordering_fields = [
        'blood_group',
        'created_at',
    ]

    ordering = [
        '-created_at'
    ]

    def get_queryset(self):

        queryset = DonorProfile.objects.filter(
            active_status=True,
            user__is_active=True
        ).select_related('user')

        if IsAdmin().has_permission(
            self.request,
            self
        ):

            return queryset

        return queryset.filter(
            is_available=True,
            user__is_verified=True
        )

    def get_serializer_class(self):

        if self.request.method == 'POST':

            return DonorProfileSerializer

        return DonorSummarySerializer

    def perform_create(self, serializer):

        try:

            with transaction.atomic():

                serializer.save()

        except IntegrityError:

            raise ValidationError(
                'A donor profile could not be created. '
                'Check whether your profile already exists.'
            )


# Donor Retrieve Update Destroy View

class DonorRetrieveUpdateDestroyView(
    RetrieveUpdateDestroyAPIView
):

    lookup_field = 'uuid'

    serializer_class = DonorProfileSerializer

    permission_classes = [
        DonorDetailPermission
    ]

    filter_backends = []

    def get_queryset(self):

        queryset = DonorProfile.objects.filter(
            active_status=True,
            user__is_active=True
        ).select_related('user')

        if IsAdmin().has_permission(
            self.request,
            self
        ):

            return queryset

        return queryset.filter(
            user=self.request.user
        )

    def perform_destroy(self, instance):

        instance.active_status = False

        instance.is_available = False

        instance.save(
            update_fields=[
                'active_status',
                'is_available',
                'updated_at',
            ]
        )


# Retrieve Logged-in Donor Profile

class DonorMeView(APIView):

    permission_classes = [
        IsDonor
    ]

    def get(self, request):

        donor = get_object_or_404(
            DonorProfile.objects.select_related(
                'user'
            ),
            user=request.user,
            active_status=True
        )

        serializer = DonorProfileSerializer(
            donor,
            context={
                'request': request
            }
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )


# Donor Availability Management

class DonorAvailabilityView(APIView):

    permission_classes = [
        IsDonor
    ]

    def patch(self, request):

        donor = get_object_or_404(
            DonorProfile,
            user=request.user,
            active_status=True
        )

        serializer = DonorAvailabilitySerializer(
            donor,
            data=request.data,
            partial=True,
            context={
                'request': request
            }
        )

        serializer.is_valid(
            raise_exception=True
        )

        serializer.save()

        return Response(
            {
                'message': (
                    'Availability updated successfully'
                ),
                'donor': serializer.data
            },
            status=status.HTTP_200_OK
        )


# Donor Donation History

class DonorDonationHistoryView(ListAPIView):

    permission_classes = [
        IsDonor
    ]

    serializer_class = DonationAPISerializer

    filter_backends = [
        DjangoFilterBackend,
        OrderingFilter
    ]

    filterset_fields = [
        'status',
        'blood_group',
        'blood_component',
    ]

    ordering_fields = [
        'donation_date',
        'created_at',
    ]

    ordering = [
        '-donation_date',
        '-created_at',
    ]

    def get_queryset(self):

        donor = get_object_or_404(
            DonorProfile,
            user=self.request.user
        )

        return Donation.objects.filter(
            donor=donor,
            active_status=True
        ).select_related(
            'donor',
            'donor__user',
            'blood_request',
            'blood_request__hospital',
            'blood_request__hospital__user',
            'hospital',
            'hospital__user',
            'blood_bank',
            'blood_bank__user',
            'verified_by'
        )



# Active Blood Request Queryset

def active_blood_requests():

    return BloodRequest.objects.filter(
        active_status=True
    ).select_related(
        'requested_by',
        'hospital',
        'hospital__user'
    )


# Requests Managed by the Current User

def managed_blood_requests(request, view):

    queryset = BloodRequest.objects.select_related(
        'requested_by',
        'hospital',
        'hospital__user'
    )

    if IsAdmin().has_permission(request, view):

        return queryset

    if IsVerifiedHospital().has_permission(
        request,
        view
    ):

        return queryset.filter(
            Q(requested_by=request.user)
            | Q(hospital__user=request.user)
        )

    return queryset.filter(
        requested_by=request.user
    )


# Requests Visible to the Current User

def visible_blood_requests(request, view):

    if request.user.role == RoleChoices.DONOR:

        donor = DonorProfile.objects.filter(
            user=request.user,
            active_status=True,
            is_available=True
        ).first()

        if donor is None:

            return BloodRequest.objects.none()

        return active_blood_requests().filter(
            blood_group=donor.blood_group,
            status__in=[
                RequestStatusChoices.PENDING,
                RequestStatusChoices.ACCEPTED,
            ],
            required_date__gt=timezone.now(),
            hospital__active_status=True,
            hospital__user__is_verified=True,
            hospital__user__is_active=True
        )

    return managed_blood_requests(
        request,
        view
    ).filter(
        active_status=True
    )


# Create Request Tracking Record

def create_request_tracking(
    blood_request,
    user,
    previous_status,
    new_status,
    remarks=''
):

    return RequestTracking.objects.create(
        blood_request=blood_request,
        updated_by=user,
        previous_status=previous_status,
        new_status=new_status,
        remarks=remarks
    )


# Blood Request List and Create View

class BloodRequestListCreateView(ListCreateAPIView):

    permission_classes = [
        BloodRequestAccessPermission
    ]

    filter_backends = [
        DjangoFilterBackend,
        SearchFilter,
        OrderingFilter
    ]

    filterset_fields = [
        'blood_group',
        'blood_component',
        'urgency',
        'status',
        'hospital__user__city',
        'hospital__user__district',
    ]

    search_fields = [
        'blood_group',
        'hospital__name',
        'hospital__user__city',
        'hospital__user__district',
    ]

    ordering_fields = [
        'required_date',
        'created_at',
        'units_required',
    ]

    ordering = [
        '-created_at'
    ]

    def get_queryset(self):

        return visible_blood_requests(
            self.request,
            self
        )

    def get_serializer_class(self):

        if (
            self.request.user.role
            == RoleChoices.DONOR
        ):

            return BloodRequestPublicSerializer

        return BloodRequestManagementSerializer

    @transaction.atomic
    def perform_create(self, serializer):

        blood_request = serializer.save(

            requested_by=self.request.user,

            status=RequestStatusChoices.PENDING,

            active_status=True

        )

        create_request_tracking(

            blood_request=blood_request,

            user=self.request.user,

            previous_status='',

            new_status=RequestStatusChoices.PENDING,

            remarks='Blood request created'

        )

        if blood_request.urgency == 'Emergency':

            transaction.on_commit(

                lambda: notify_emergency_donors(
                    blood_request
                ),

                robust=True

            )

# Blood Request Retrieve Update Destroy View

class BloodRequestRetrieveUpdateDestroyView(
    RetrieveUpdateDestroyAPIView
):

    lookup_field = 'uuid'

    filter_backends = []

    def get_permissions(self):

        if self.request.method in SAFE_REQUEST_METHODS:

            return [
                BloodRequestAccessPermission()
            ]

        return [
            BloodRequestOwnerPermission()
        ]

    def get_queryset(self):

        if self.request.method in SAFE_REQUEST_METHODS:

            return visible_blood_requests(
                self.request,
                self
            )

        return active_blood_requests().filter(
            requested_by=self.request.user
        )

    def get_serializer_class(self):

        if (
            self.request.user.role
            == RoleChoices.DONOR
        ):

            return BloodRequestPublicSerializer

        return BloodRequestManagementSerializer

    @transaction.atomic
    def update(self, request, *args, **kwargs):

        instance = get_object_or_404(
            self.get_queryset().select_for_update(),
            uuid=self.kwargs['uuid']
        )

        self.check_object_permissions(
            request,
            instance
        )

        serializer = self.get_serializer(
            instance,
            data=request.data,
            partial=kwargs.get('partial', False)
        )

        serializer.is_valid(
            raise_exception=True
        )

        self.perform_update(serializer)

        return Response(serializer.data)

    @transaction.atomic
    def destroy(self, request, *args, **kwargs):

        instance = get_object_or_404(
            self.get_queryset().select_for_update(),
            uuid=self.kwargs['uuid']
        )

        self.check_object_permissions(
            request,
            instance
        )

        self.perform_destroy(instance)

        return Response(
            status=status.HTTP_204_NO_CONTENT
        )
        
    def perform_destroy(self, instance):

        if (
            instance.status
            != RequestStatusChoices.PENDING
        ):

            raise ValidationError(
                'Only pending requests can be deleted'
            )

        previous_status = instance.status

        instance.active_status = False

        instance.status = (
            RequestStatusChoices.CANCELLED
        )

        instance.save(
            update_fields=[
                'active_status',
                'status',
                'updated_at',
            ]
        )

        tracking = create_request_tracking(
            blood_request=instance,
            user=self.request.user,
            previous_status=previous_status,
            new_status=instance.status,
            remarks='Blood request soft deleted'
        )

        transaction.on_commit(
            lambda: notify_request_status(tracking),
            robust=True
        )



# My Blood Requests

class BloodRequestMeView(ListAPIView):

    permission_classes = [
        CanCreateBloodRequest
    ]

    serializer_class = (
        BloodRequestManagementSerializer
    )

    filter_backends = [
        DjangoFilterBackend,
        OrderingFilter
    ]

    filterset_fields = [
        'status',
        'urgency',
        'blood_group',
        'active_status',
    ]

    ordering_fields = [
        'created_at',
        'required_date',
    ]

    ordering = [
        '-created_at'
    ]

    def get_queryset(self):

        return BloodRequest.objects.filter(
            requested_by=self.request.user
        ).select_related(
            'requested_by',
            'hospital',
            'hospital__user'
        )


ALLOWED_REQUEST_TRANSITIONS = {

    RequestStatusChoices.PENDING: [
        RequestStatusChoices.ACCEPTED,
        RequestStatusChoices.CANCELLED,
        RequestStatusChoices.EXPIRED,
    ],

    RequestStatusChoices.ACCEPTED: [
        RequestStatusChoices.IN_PROGRESS,
        RequestStatusChoices.CANCELLED,
    ],

    RequestStatusChoices.IN_PROGRESS: [
        RequestStatusChoices.COMPLETED,
        RequestStatusChoices.CANCELLED,
    ],

    RequestStatusChoices.COMPLETED: [],

    RequestStatusChoices.CANCELLED: [],

    RequestStatusChoices.EXPIRED: [],

}


# Blood Request Status Management

class BloodRequestStatusView(APIView):

    permission_classes = [
        BloodRequestManagementPermission
    ]

    @transaction.atomic
    def patch(self, request, uuid):

        blood_request = get_object_or_404(
            managed_blood_requests(
                request,
                self
            ).filter(
                active_status=True
            ).select_for_update(),
            uuid=uuid
        )

        self.check_object_permissions(
            request,
            blood_request
        )

        serializer = BloodRequestStatusSerializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        new_status = serializer.validated_data[
            'status'
        ]

        remarks = serializer.validated_data.get(
            'remarks',
            ''
        )

        previous_status = blood_request.status

        allowed_statuses = (
            ALLOWED_REQUEST_TRANSITIONS.get(
                previous_status,
                []
            )
        )

        if new_status not in allowed_statuses:

            raise ValidationError({
                'status': (
                    f'Cannot change status from '
                    f'{previous_status} to {new_status}'
                )
            })

        is_admin = IsAdmin().has_permission(
            request,
            self
        )

        is_owner = (
            blood_request.requested_by_id
            == request.user.pk
        )

        is_assigned_hospital = bool(
            IsVerifiedHospital().has_permission(
                request,
                self
            )
            and blood_request.hospital.user_id
            == request.user.pk
            and blood_request.hospital.active_status
        )

        # Clinical workflow status changes

        if new_status in [
            RequestStatusChoices.ACCEPTED,
            RequestStatusChoices.IN_PROGRESS,
            RequestStatusChoices.COMPLETED,
        ]:

            if not is_assigned_hospital:

                raise PermissionDenied(
                    'Only the assigned verified hospital '
                    'can perform this status change'
                )

        # Cancellation permission

        if new_status == RequestStatusChoices.CANCELLED:

            owner_can_cancel = bool(
                is_owner
                and previous_status in [
                    RequestStatusChoices.PENDING,
                    RequestStatusChoices.ACCEPTED,
                ]
            )

            if not (
                owner_can_cancel
                or is_admin
                or is_assigned_hospital
            ):

                raise PermissionDenied(
                    'Cancellation is not permitted'
                )

        # Expiration permission

        if new_status == RequestStatusChoices.EXPIRED:

            if not (
                is_admin
                or is_owner
                or is_assigned_hospital
            ):

                raise PermissionDenied(
                    'Expiration is not permitted'
                )

            if (
                blood_request.required_date
                > timezone.now()
            ):

                raise ValidationError(
                    'Request deadline has not passed'
                )

        # Prevent acceptance of overdue requests

        if (
            new_status == RequestStatusChoices.ACCEPTED
            and blood_request.required_date
            <= timezone.now()
        ):

            raise ValidationError(
                'The blood request deadline has passed'
            )

        # Prevent bypassing verified fulfillment

        if new_status == RequestStatusChoices.COMPLETED:

            raise ValidationError({
                'status': (
                    'Requests must be completed through '
                    'verified blood fulfillment.'
                )
            })

        blood_request.status = new_status

        blood_request.save(
            update_fields=[
                'status',
                'updated_at',
            ]
        )

        tracking = create_request_tracking(
        blood_request=blood_request,
        user=request.user,
        previous_status=previous_status,
        new_status=new_status,
        remarks=remarks

        )
        
        transaction.on_commit(

            lambda: notify_request_status(tracking),

            robust=True

        )

        output = BloodRequestManagementSerializer(
            blood_request,
            context={'request': request}
        )

        return Response(
            {
                'message': 'Request status updated successfully',
                'blood_request': output.data
            },
            status=status.HTTP_200_OK
        )
        
        


# Donor Response Create View

class DonorResponseCreateView(APIView):

    permission_classes = [
        IsVerifiedDonor
    ]

    @transaction.atomic
    def post(self, request, uuid):

        blood_request = get_object_or_404(
            BloodRequest.objects.select_for_update(),
            uuid=uuid,
            active_status=True
        )

        donor = get_object_or_404(
            DonorProfile.objects.select_for_update(),
            user=request.user,
            active_status=True
        )

        if not (
            blood_request.hospital.active_status
            and blood_request.hospital.user.is_verified
            and blood_request.hospital.user.is_active
        ):

            raise ValidationError(
                'The assigned hospital is unavailable'
            )

        if blood_request.status not in [
            RequestStatusChoices.PENDING,
            RequestStatusChoices.ACCEPTED,
        ]:

            raise ValidationError(
                'This request is no longer accepting responses'
            )

        if (
            blood_request.required_date
            <= timezone.now()
        ):

            raise ValidationError(
                'The blood request deadline has passed'
            )

        if donor.blood_group != blood_request.blood_group:

            raise ValidationError(
                'Blood group does not match this request'
            )

        serializer = DonorResponseInputSerializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        response_status = serializer.validated_data[
            'status'
        ]

        if (
            response_status
            == ResponseStatusChoices.ACCEPTED
            and not donor.is_available
        ):

            raise ValidationError(
                'Enable your availability before accepting'
            )
            
        previous_response_status = (
            DonorResponse.objects.filter(
            blood_request=blood_request,
            donor=donor,
            active_status=True)
            .values_list('status', flat=True)
            .first()

        )

        donor_response, created = (
            DonorResponse.objects.update_or_create(
                blood_request=blood_request,
                donor=donor,
                defaults={
                    'status': response_status,
                    'message': serializer.validated_data.get(
                        'message',
                        ''
                    ),
                    'responded_at': timezone.now(),
                    'active_status': True,
                }
            )
        )
        
        if created or previous_response_status != donor_response.status:

            transaction.on_commit(
                lambda: notify_donor_response(
                    donor_response
                ),
                robust=True
            )

        output = DonorResponseOutputSerializer(
            donor_response
        )

        return Response(
            {
                'message': (
                    'Donor response recorded successfully'
                ),
                'response': output.data
            },
            status=(
                status.HTTP_201_CREATED
                if created
                else status.HTTP_200_OK
            )
        )


# Donor Response List View

class DonorResponseListView(ListAPIView):

    permission_classes = [
        BloodRequestManagementPermission
    ]

    serializer_class = (
        DonorResponseOutputSerializer
    )

    filter_backends = [
        DjangoFilterBackend
    ]

    filterset_fields = [
        'status'
    ]

    def get_queryset(self):

        blood_request = get_object_or_404(
            managed_blood_requests(
                self.request,
                self
            ),
            uuid=self.kwargs['uuid']
        )

        self.check_object_permissions(
            self.request,
            blood_request
        )

        return DonorResponse.objects.filter(
            blood_request=blood_request,
            active_status=True
        ).select_related(
            'blood_request',
            'donor',
            'donor__user'
        ).order_by(
            '-responded_at'
        )


# Request Tracking List View

class RequestTrackingListView(ListAPIView):

    permission_classes = [
        BloodRequestManagementPermission
    ]

    serializer_class = (
        RequestTrackingOutputSerializer
    )

    filter_backends = []

    def get_queryset(self):

        blood_request = get_object_or_404(
            managed_blood_requests(
                self.request,
                self
            ),
            uuid=self.kwargs['uuid']
        )

        self.check_object_permissions(
            self.request,
            blood_request
        )

        return RequestTracking.objects.filter(
            blood_request=blood_request,
            active_status=True
        ).select_related(
            'blood_request',
            'updated_by'
        ).order_by(
            'created_at',
            'id'
        )


from bloodlink.utils import (
    find_matching_donors
)

from .models import (
    Hospital,
    BloodBank
)

from .permissions import (
    SmartDonorSearchPermission,
    BloodRequestDonorMatchPermission
)

from .serializers import (
    SmartDonorSearchSerializer,
    BloodRequestDonorMatchSerializer,
    SmartDonorResultSerializer
)

from rest_framework.throttling import (
    UserRateThrottle
)

from authentication.throttles import (
    AICoordinationRateThrottle,
    ReportSubmissionRateThrottle
)

# Limit repeated donor searches

class SmartDonorSearchThrottle(UserRateThrottle):

    scope = 'smart_donor_search'

    rate = '30/hour'


# Validate Institution Coordinates

def validate_search_location(institution):

    if (
        institution.latitude is None
        or institution.longitude is None
    ):

        raise ValidationError({

            'location': (
                'Institution coordinates are required '
                'for smart donor search'
            )

        })

    if not (
        -90 <= institution.latitude <= 90
        and
        -180 <= institution.longitude <= 180
    ):

        raise ValidationError({

            'location': (
                'Institution coordinates are invalid'
            )

        })

# General Smart Donor Search

class SmartDonorSearchView(ListAPIView):

    permission_classes = [
        SmartDonorSearchPermission
    ]

    throttle_classes = [
        SmartDonorSearchThrottle
    ]

    serializer_class = SmartDonorResultSerializer

    filter_backends = []

    pagination_class = None

    def get_search_location(self, data):

        user = self.request.user

        hospital_uuid = data.get(
            'hospital_uuid'
        )

        if IsAdmin().has_permission(
            self.request,
            self
        ):

            if hospital_uuid is None:

                raise ValidationError({

                    'hospital_uuid': (
                        'Hospital UUID is required'
                    )

                })

            return get_object_or_404(

                Hospital.objects.select_related(
                    'user'
                ),

                uuid=hospital_uuid,

                active_status=True,

                user__is_active=True,

                user__is_verified=True

            )

        if user.role == RoleChoices.HOSPITAL:

            hospital = get_object_or_404(

                Hospital,

                user=user,

                active_status=True

            )

            if (
                hospital_uuid is not None
                and hospital_uuid != hospital.uuid
            ):

                raise PermissionDenied(
                    'You can search only from your hospital'
                )

            return hospital

        if user.role == RoleChoices.BLOOD_BANK:

            if hospital_uuid is not None:

                raise ValidationError({

                    'hospital_uuid': (
                        'Blood bank searches use '
                        'their own location'
                    )

                })

            return get_object_or_404(

                BloodBank,

                user=user,

                active_status=True

            )

        raise PermissionDenied(
            'Search location is not permitted'
        )

    def list(self, request, *args, **kwargs):

        input_serializer = SmartDonorSearchSerializer(

            data=request.query_params

        )

        input_serializer.is_valid(
            raise_exception=True
        )

        data = input_serializer.validated_data

        institution = self.get_search_location(
            data
        )

        validate_search_location(
            institution
        )

        donors = find_matching_donors(

            blood_group=data['blood_group'],

            latitude=institution.latitude,

            longitude=institution.longitude,

            radius=data['radius'],

            city=data.get('city'),

            district=data.get('district'),

            limit=data['limit']

        )

        output_serializer = self.get_serializer(

            donors,

            many=True

        )

        return Response({

            'message': (
                'Smart donor search completed'
            ),

            'institution': institution.name,

            'blood_group': data['blood_group'],

            'radius_km': data['radius'],

            'count': len(donors),

            'results': output_serializer.data

        }, status=status.HTTP_200_OK)


# Smart Matching for a Blood Request

class BloodRequestDonorMatchView(APIView):

    permission_classes = [
        BloodRequestDonorMatchPermission
    ]

    throttle_classes = [
        SmartDonorSearchThrottle
    ]

    def get(self, request, uuid):

        blood_request = get_object_or_404(

            managed_blood_requests(
                request,
                self
            ).filter(
                active_status=True
            ),

            uuid=uuid

        )

        self.check_object_permissions(

            request,

            blood_request

        )

        if blood_request.status not in [

            RequestStatusChoices.PENDING,

            RequestStatusChoices.ACCEPTED,

            RequestStatusChoices.IN_PROGRESS

        ]:

            raise ValidationError(
                'This blood request is closed'
            )

        if (
            blood_request.required_date
            <= timezone.now()
        ):

            raise ValidationError(
                'The blood request deadline has passed'
            )

        hospital = blood_request.hospital

        if not (

            hospital.active_status

            and hospital.user.is_active

            and hospital.user.is_verified

        ):

            raise ValidationError(
                'The assigned hospital is unavailable'
            )

        validate_search_location(
            hospital
        )

        input_serializer = (
            BloodRequestDonorMatchSerializer(

                data=request.query_params

            )
        )

        input_serializer.is_valid(
            raise_exception=True
        )

        data = input_serializer.validated_data

        donors = find_matching_donors(

            blood_group=blood_request.blood_group,

            latitude=hospital.latitude,

            longitude=hospital.longitude,

            radius=data['radius'],

            limit=data['limit']

        )

        output_serializer = SmartDonorResultSerializer(

            donors,

            many=True

        )

        return Response({

            'message': (
                'Matching donors retrieved successfully'
            ),

            'request_uuid': str(
                blood_request.uuid
            ),

            'hospital': hospital.name,

            'blood_group': blood_request.blood_group,

            'blood_component': (
                blood_request.blood_component
            ),

            'urgency': blood_request.urgency,

            'units_required': (
                blood_request.units_required
            ),

            'radius_km': data['radius'],

            'count': len(donors),

            'results': output_serializer.data

        }, status=status.HTTP_200_OK)


# Generate AI Donor Priority Plan

class GenerateDonorPriorityWithAIView(APIView):

    permission_classes = [

        AIDonorPriorityPermission

    ]

    throttle_classes = [

        AICoordinationRateThrottle

    ]

    def post(self, request, uuid):

        blood_request = get_object_or_404(

            managed_blood_requests(

                request,

                self

            ).filter(

                active_status=True

            ),

            uuid=uuid

        )

        self.check_object_permissions(

            request,

            blood_request

        )

        if blood_request.status not in [

            RequestStatusChoices.PENDING,

            RequestStatusChoices.ACCEPTED,

            RequestStatusChoices.IN_PROGRESS

        ]:

            raise ValidationError(
                'This blood request is closed'
            )

        if (
            blood_request.required_date
            <= timezone.now()
        ):

            raise ValidationError(
                'The blood request deadline has passed'
            )

        hospital = blood_request.hospital

        if not (

            hospital.active_status

            and hospital.user.is_active

            and hospital.user.is_verified

        ):

            raise ValidationError(
                'The assigned hospital is unavailable'
            )

        validate_search_location(hospital)

        serializer = AIDonorPriorityInputSerializer(

            data=request.data

        )

        serializer.is_valid(

            raise_exception=True

        )

        data = serializer.validated_data

        donors = find_matching_donors(

            blood_group=blood_request.blood_group,

            latitude=hospital.latitude,

            longitude=hospital.longitude,

            radius=data['radius'],

            limit=data['limit']

        )

        if data['use_ai']:

            plan = generate_donor_priority(

                donors=donors,

                urgency=blood_request.urgency

            )

        else:

            plan = generate_fallback_plan(

                donors

            )

            if not donors:

                plan['source'] = 'no_candidates'

        output = AIDonorPriorityPlanSerializer(

            plan

        )

        return Response({

            'message': (
                'Donor coordination plan generated'
            ),

            'request_uuid': str(
                blood_request.uuid
            ),

            'hospital': hospital.name,

            'blood_group': blood_request.blood_group,

            'urgency': blood_request.urgency,

            'units_required': (
                blood_request.units_required
            ),

            'radius_km': data['radius'],

            'count': len(donors),

            'plan': output.data,

            'medical_verification_required': True

        }, status=status.HTTP_200_OK)

# ==================================================
# NOTIFICATION LIST API
# ==================================================

class NotificationListView(ListAPIView):

    permission_classes = [
        NotificationOwnerPermission
    ]

    serializer_class = NotificationAPISerializer

    filter_backends = [
        DjangoFilterBackend,
        SearchFilter,
        OrderingFilter
    ]

    filterset_fields = [
        'notification_type',
        'is_read'
    ]

    search_fields = [
        'title',
        'message'
    ]

    ordering_fields = [
        'created_at',
        'read_at'
    ]

    ordering = ['-created_at']

    def get_queryset(self):

        return (

            Notification.objects

            .filter(

                user=self.request.user,

                active_status=True

            )

            .select_related('blood_request')

            .order_by('-created_at')

        )
        
        
# ==================================================
# NOTIFICATION DETAIL API
# ==================================================

class NotificationDetailView(RetrieveAPIView):

    permission_classes = [
        NotificationOwnerPermission
    ]

    serializer_class = NotificationAPISerializer

    lookup_field = 'uuid'

    filter_backends = []

    def get_queryset(self):

        return (

            Notification.objects

            .filter(

                user=self.request.user,

                active_status=True

            )

            .select_related('blood_request')

        )
        

# ==================================================
# UPDATE NOTIFICATION READ STATUS
# ==================================================

class NotificationReadStatusView(APIView):

    permission_classes = [
        NotificationOwnerPermission
    ]

    @transaction.atomic
    def patch(self, request, uuid):

        notification = get_object_or_404(

            Notification.objects.select_for_update(),

            uuid=uuid,

            user=request.user,

            active_status=True

        )

        self.check_object_permissions(

            request,

            notification

        )

        serializer = NotificationReadStatusSerializer(

            data=request.data

        )

        serializer.is_valid(
            raise_exception=True
        )

        is_read = serializer.validated_data[
            'is_read'
        ]

        if notification.is_read != is_read:

            notification.is_read = is_read

            notification.read_at = (

                timezone.now()

                if is_read

                else None

            )

            notification.save(

                update_fields=[

                    'is_read',

                    'read_at',

                    'updated_at'

                ]

            )

        return Response({

            'message': (
                'Notification status updated successfully'
            ),

            'notification': (
                NotificationAPISerializer(
                    notification
                ).data
            )

        })
        

# ==================================================
# MARK ALL NOTIFICATIONS AS READ
# ==================================================

class NotificationMarkAllReadView(APIView):

    permission_classes = [
        NotificationOwnerPermission
    ]

    def patch(self, request):

        now = timezone.now()

        updated_count = Notification.objects.filter(

            user=request.user,

            active_status=True,

            is_read=False

        ).update(

            is_read=True,

            read_at=now,

            updated_at=now

        )

        return Response({

            'message': (
                'All notifications marked as read'
            ),

            'updated_count': updated_count

        })
        
# ==================================================
# UNREAD NOTIFICATION COUNT
# ==================================================

class NotificationUnreadCountView(APIView):

    permission_classes = [
        NotificationOwnerPermission
    ]

    def get(self, request):

        unread_count = Notification.objects.filter(

            user=request.user,

            active_status=True,

            is_read=False

        ).count()

        return Response({

            'unread_count': unread_count

        })
        
# ==================================================
# SOFT DELETE NOTIFICATION
# ==================================================

class NotificationDeleteView(APIView):

    permission_classes = [
        NotificationOwnerPermission
    ]

    @transaction.atomic
    def delete(self, request, uuid):

        notification = get_object_or_404(

            Notification.objects.select_for_update(),

            uuid=uuid,

            user=request.user,

            active_status=True

        )

        self.check_object_permissions(

            request,

            notification

        )

        notification.active_status = False

        notification.save(

            update_fields=[

                'active_status',

                'updated_at'

            ]

        )

        return Response(

            status=status.HTTP_204_NO_CONTENT

        )
        
# ==================================================
# HOSPITAL LIST AND REGISTRATION
# ==================================================

class HospitalListCreateView(ListCreateAPIView):

    permission_classes = [
        HospitalProfilePermission
    ]

    filterset_fields = [

        'user__city',

        'user__district',

        'user__state'

    ]

    search_fields = [

        'name',

        'user__city',

        'user__district'

    ]

    ordering_fields = [

        'name',

        'created_at'

    ]

    ordering = ['name']

    def get_queryset(self):

        return Hospital.objects.filter(

            active_status=True,

            user__is_active=True,

            user__is_verified=True,

            user__role=RoleChoices.HOSPITAL

        ).select_related('user')

    def get_serializer_class(self):

        if self.request.method == 'POST':

            return HospitalSerializer

        return HospitalDirectorySerializer

    @transaction.atomic
    def perform_create(self, serializer):

        try:

            serializer.save()

        except IntegrityError:

            raise ValidationError({

                'detail':
                    'Hospital profile or registration number already exists.'

            })
            
# ==================================================
# HOSPITAL PUBLIC DETAIL
# ==================================================

class HospitalDetailView(RetrieveAPIView):

    permission_classes = [
        HospitalProfilePermission
    ]

    serializer_class = HospitalDirectorySerializer

    lookup_field = 'uuid'

    filter_backends = []

    def get_queryset(self):

        return Hospital.objects.filter(

            active_status=True,

            user__is_active=True,

            user__is_verified=True,

            user__role=RoleChoices.HOSPITAL

        ).select_related('user')
        
# ==================================================
# OWN HOSPITAL PROFILE
# ==================================================

class HospitalMeView(RetrieveUpdateAPIView):

    permission_classes = [IsHospital]

    serializer_class = HospitalSerializer

    filter_backends = []

    def get_object(self):

        return get_object_or_404(

            Hospital.objects.select_related('user'),

            user=self.request.user,

            active_status=True

        )

    @transaction.atomic
    def perform_update(self, serializer):

        serializer.save()
        
# ==================================================
# BLOOD BANK LIST AND REGISTRATION
# ==================================================

class BloodBankListCreateView(ListCreateAPIView):

    permission_classes = [
        BloodBankProfilePermission
    ]

    filterset_fields = [

        'user__city',

        'user__district',

        'user__state'

    ]

    search_fields = [

        'name',

        'user__city',

        'user__district'

    ]

    ordering_fields = [

        'name',

        'created_at'

    ]

    ordering = ['name']

    def get_queryset(self):

        return BloodBank.objects.filter(

            active_status=True,

            user__is_active=True,

            user__is_verified=True,

            user__role=RoleChoices.BLOOD_BANK

        ).select_related('user')

    def get_serializer_class(self):

        if self.request.method == 'POST':

            return BloodBankSerializer

        return BloodBankDirectorySerializer

    @transaction.atomic
    def perform_create(self, serializer):

        try:

            serializer.save()

        except IntegrityError:

            raise ValidationError({

                'detail':
                    'Blood bank profile or license number already exists.'

            })
# ==================================================
# BLOOD BANK PUBLIC DETAIL
# ==================================================

class BloodBankDetailView(RetrieveAPIView):

    permission_classes = [
        BloodBankProfilePermission
    ]

    serializer_class = BloodBankDirectorySerializer

    lookup_field = 'uuid'

    filter_backends = []

    def get_queryset(self):

        return BloodBank.objects.filter(

            active_status=True,

            user__is_active=True,

            user__is_verified=True,

            user__role=RoleChoices.BLOOD_BANK

        ).select_related('user')
        
# ==================================================
# OWN BLOOD BANK PROFILE
# ==================================================

class BloodBankMeView(RetrieveUpdateAPIView):

    permission_classes = [IsBloodBank]

    serializer_class = BloodBankSerializer

    filter_backends = []

    def get_object(self):

        return get_object_or_404(

            BloodBank.objects.select_related('user'),

            user=self.request.user,

            active_status=True

        )

    @transaction.atomic
    def perform_update(self, serializer):

        serializer.save()
        
# ==================================================
# INVENTORY QUERYSET
# ==================================================

def managed_inventory(request, view):

    queryset = BloodInventory.objects.filter(

        active_status=True

    ).select_related(

        'hospital',

        'hospital__user',

        'blood_bank',

        'blood_bank__user'

    )

    if IsAdmin().has_permission(request, view):

        return queryset

    if request.user.role == RoleChoices.HOSPITAL:

        return queryset.filter(

            hospital__user=request.user,

            hospital__active_status=True,

            hospital__user__is_active=True,

            hospital__user__is_verified=True

        )

    if request.user.role == RoleChoices.BLOOD_BANK:

        return queryset.filter(

            blood_bank__user=request.user,

            blood_bank__active_status=True,

            blood_bank__user__is_active=True,

            blood_bank__user__is_verified=True

        )

    return queryset.none()

# ==================================================
# BLOOD INVENTORY LIST AND CREATE
# ==================================================

class BloodInventoryListCreateView(ListCreateAPIView):

    permission_classes = [
        InventoryManagementPermission
    ]

    serializer_class = BloodInventoryManagementSerializer

    filterset_fields = [

        'blood_group',

        'blood_component'

    ]

    search_fields = [

        'batch_number',

        'blood_group',

        'blood_component'

    ]

    ordering_fields = [

        'expiry_date',

        'units_available',

        'created_at'

    ]

    ordering = ['expiry_date']

    def get_queryset(self):

        queryset = managed_inventory(
            self.request,
            self
        )

        stock_status = self.request.query_params.get(
            'stock_status'
        )

        today = timezone.localdate()

        if stock_status == 'available':

            queryset = queryset.filter(

                expiry_date__gte=today,

                units_available__gt=0

            )

        elif stock_status == 'expired':

            queryset = queryset.filter(

                expiry_date__lt=today

            )

        elif stock_status == 'expiring':

            queryset = queryset.filter(

                expiry_date__gte=today,

                expiry_date__lte=(
                    today + timedelta(days=7)
                ),

                units_available__gt=0

            )

        elif stock_status == 'out_of_stock':

            queryset = queryset.filter(
                units_available=0
            )

        elif stock_status not in [None, 'all']:

            raise ValidationError({

                'stock_status':
                    'Invalid stock status.'

            })

        return queryset

    @transaction.atomic
    def perform_create(self, serializer):

        try:

            serializer.save()

        except IntegrityError:

            raise ValidationError({

                'batch_number':
                    'This batch number already exists or the inventory data is invalid.'

            })
            
# ==================================================
# BLOOD INVENTORY DETAIL
# ==================================================

class BloodInventoryRetrieveUpdateDestroyView(
    RetrieveUpdateDestroyAPIView
):

    permission_classes = [
        InventoryManagementPermission
    ]

    serializer_class = BloodInventoryManagementSerializer

    lookup_field = 'uuid'

    filter_backends = []

    def get_queryset(self):

        return managed_inventory(
            self.request,
            self
        )

    @transaction.atomic
    def update(self, request, *args, **kwargs):

        partial = kwargs.pop('partial', False)

        inventory = get_object_or_404(

            self.get_queryset().select_for_update(),

            uuid=kwargs['uuid']

        )

        self.check_object_permissions(
            request,
            inventory
        )

        serializer = self.get_serializer(

            inventory,

            data=request.data,

            partial=partial

        )

        serializer.is_valid(
            raise_exception=True
        )

        serializer.save()

        return Response(serializer.data)

    @transaction.atomic
    def destroy(self, request, *args, **kwargs):

        inventory = get_object_or_404(

            self.get_queryset().select_for_update(),

            uuid=kwargs['uuid']

        )

        self.check_object_permissions(
            request,
            inventory
        )

        self.perform_destroy(inventory)

        return Response(

            status=status.HTTP_204_NO_CONTENT

        )

    def perform_destroy(self, instance):

        instance.active_status = False

        instance.save(

            update_fields=[

                'active_status',

                'updated_at'

            ]

        )
        
# ==================================================
# BLOOD INVENTORY SUMMARY
# ==================================================

class BloodInventorySummaryView(APIView):

    permission_classes = [
        InventoryManagementPermission
    ]

    def get(self, request):

        queryset = managed_inventory(
            request,
            self
        )

        today = timezone.localdate()

        available = queryset.filter(

            expiry_date__gte=today,

            units_available__gt=0

        )

        expired = queryset.filter(

            expiry_date__lt=today

        )

        expiring = available.filter(

            expiry_date__lte=(
                today + timedelta(days=7)
            )

        )

        out_of_stock = queryset.filter(
            units_available=0
        )

        available_units = available.aggregate(

            total=Sum('units_available')

        )['total'] or 0

        expired_units = expired.aggregate(

            total=Sum('units_available')

        )['total'] or 0

        expiring_units = expiring.aggregate(

            total=Sum('units_available')

        )['total'] or 0

        group_summary = list(

            available.values(

                'blood_group',

                'blood_component'

            ).annotate(

                total_units=Sum('units_available'),

                batch_count=Count('id')

            ).order_by(

                'blood_group',

                'blood_component'

            )

        )

        return Response({

            'total_batches': queryset.count(),

            'available_batches': available.count(),

            'available_units': available_units,

            'expired_batches': expired.count(),

            'expired_units': expired_units,

            'expiring_batches': expiring.count(),

            'expiring_units': expiring_units,

            'out_of_stock_batches': out_of_stock.count(),

            'blood_group_summary': group_summary

        })
        
# ==================================================
# PUBLIC BLOOD STOCK SEARCH
# ==================================================

class BloodStockSearchView(APIView):

    permission_classes = [
        BloodStockSearchPermission
    ]

    def get(self, request):

        serializer = BloodStockSearchInputSerializer(

            data=request.query_params

        )

        serializer.is_valid(
            raise_exception=True
        )

        data = serializer.validated_data

        queryset = BloodInventory.objects.filter(

            active_status=True,

            expiry_date__gte=timezone.localdate(),

            units_available__gt=0,

            blood_group=data['blood_group']

        ).filter(

            Q(

                hospital__isnull=False,

                hospital__active_status=True,

                hospital__user__is_active=True,

                hospital__user__is_verified=True,

                hospital__user__role=RoleChoices.HOSPITAL

            )

            |

            Q(

                blood_bank__isnull=False,

                blood_bank__active_status=True,

                blood_bank__user__is_active=True,

                blood_bank__user__is_verified=True,

                blood_bank__user__role=RoleChoices.BLOOD_BANK

            )

        )

        if 'blood_component' in data:

            queryset = queryset.filter(

                blood_component=data['blood_component']

            )

        if data.get('institution_type') == 'Hospital':

            queryset = queryset.filter(
                hospital__isnull=False
            )

        elif data.get('institution_type') == 'Blood Bank':

            queryset = queryset.filter(
                blood_bank__isnull=False
            )

        if 'city' in data:

            queryset = queryset.filter(

                Q(hospital__user__city__iexact=data['city'])

                |

                Q(blood_bank__user__city__iexact=data['city'])

            )

        if 'district' in data:

            queryset = queryset.filter(

                Q(
                    hospital__user__district__iexact=
                    data['district']
                )

                |

                Q(
                    blood_bank__user__district__iexact=
                    data['district']
                )

            )

        queryset = queryset.select_related(

            'hospital',

            'hospital__user',

            'blood_bank',

            'blood_bank__user'

        )

        grouped_results = {}

        for inventory in queryset.iterator():

            institution = (

                inventory.hospital

                or inventory.blood_bank

            )

            institution_type = (

                'Hospital'

                if inventory.hospital_id

                else 'Blood Bank'

            )

            key = (

                institution_type,

                institution.uuid,

                inventory.blood_group,

                inventory.blood_component

            )

            if key not in grouped_results:

                grouped_results[key] = {

                    'institution_uuid': institution.uuid,

                    'institution_name': institution.name,

                    'institution_type': institution_type,

                    'city': institution.user.city,

                    'district': institution.user.district,

                    'emergency_contact': (
                        institution.emergency_contact
                    ),

                    'blood_group': inventory.blood_group,

                    'blood_component': (
                        inventory.blood_component
                    ),

                    'units_available': 0,

                    'medical_verification_required': True

                }

            grouped_results[key]['units_available'] += (
                inventory.units_available
            )

        results = [

            item

            for item in grouped_results.values()

            if item['units_available'] >= data['min_units']

        ]

        results.sort(

            key=lambda item: (

                -item['units_available'],

                item['institution_name'],

                str(item['institution_uuid']),

                item['blood_component']

            )

        )

        output = BloodStockResultSerializer(

            results,

            many=True

        )

        return Response({

            'message': 'Blood stock search completed',

            'blood_group': data['blood_group'],

            'count': len(results),

            'results': output.data,

            'stock_confirmation_required': True

        })
        
# ==================================================
# MANAGED DONATIONS
# ==================================================

def managed_donations(request, view):

    queryset = Donation.objects.filter(

        active_status=True

    ).select_related(

        'donor',

        'donor__user',

        'blood_request',

        'hospital',

        'hospital__user',

        'blood_bank',

        'blood_bank__user',

        'verified_by'

    )

    if IsAdmin().has_permission(request, view):

        return queryset

    if request.user.role == RoleChoices.DONOR:

        return queryset.filter(

            donor__user=request.user

        )

    if request.user.role == RoleChoices.HOSPITAL:

        return queryset.filter(

            hospital__user=request.user,

            hospital__active_status=True

        )

    if request.user.role == RoleChoices.BLOOD_BANK:

        return queryset.filter(

            blood_bank__user=request.user,

            blood_bank__active_status=True

        )

    return queryset.none()

# ==================================================
# DONATION LIST AND SCHEDULE
# ==================================================

class DonationListCreateView(ListCreateAPIView):

    permission_classes = [
        DonationManagementPermission
    ]

    filterset_fields = [

        'status',

        'blood_group',

        'blood_component',

        'donation_date'

    ]

    ordering_fields = [

        'donation_date',

        'created_at',

        'units_donated'

    ]

    ordering = ['-donation_date']

    def get_queryset(self):

        return managed_donations(
            self.request,
            self
        )

    def get_serializer_class(self):

        if self.request.method == 'POST':

            return DonationScheduleSerializer

        return DonationAPISerializer

    def create(self, request, *args, **kwargs):

        serializer = self.get_serializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        donation = schedule_donation(

            request.user,

            serializer.validated_data

        )

        return Response(

            {

                'message': 'Donation scheduled successfully',

                'donation': DonationAPISerializer(
                    donation
                ).data

            },

            status=status.HTTP_201_CREATED

        )
        
        # ==================================================
# DONATION DETAIL
# ==================================================

class DonationDetailView(RetrieveAPIView):

    permission_classes = [
        DonationManagementPermission
    ]

    serializer_class = DonationAPISerializer

    lookup_field = 'uuid'

    filter_backends = []

    def get_queryset(self):

        return managed_donations(
            self.request,
            self
        )
        
        # ==================================================
# DONATION COMPLETION
# ==================================================

class DonationCompleteView(APIView):

    permission_classes = [
        DonationManagementPermission
    ]

    def patch(self, request, uuid):

        serializer = DonationCompleteSerializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        donation = complete_donation(

            request.user,

            uuid,

            serializer.validated_data

        )

        return Response({

            'message': 'Donation completed and verified',

            'donation': DonationAPISerializer(
                donation
            ).data

        })
        
        # ==================================================
# DONATION CANCELLATION
# ==================================================

class DonationCancelView(APIView):

    permission_classes = [
        DonationManagementPermission
    ]

    def patch(self, request, uuid):

        serializer = DonationCancelSerializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        donation = cancel_donation(

            request.user,

            uuid,

            serializer.validated_data

        )

        return Response({

            'message': 'Donation cancelled successfully',

            'donation': DonationAPISerializer(
                donation
            ).data

        })
        
        # ==================================================
# DONATION SUMMARY
# ==================================================

class DonationSummaryView(APIView):

    permission_classes = [
        DonationManagementPermission
    ]

    def get(self, request):

        queryset = managed_donations(
            request,
            self
        )

        completed = queryset.filter(

            status=DonationStatusChoices.COMPLETED,

            verified_by__isnull=False,

            verified_at__isnull=False

        )

        total_units = completed.aggregate(

            total=Sum('units_donated')

        )['total'] or 0

        return Response({

            'total_donations': queryset.count(),

            'scheduled_donations': queryset.filter(

                status=DonationStatusChoices.SCHEDULED

            ).count(),

            'completed_donations': completed.count(),

            'cancelled_donations': queryset.filter(

                status=DonationStatusChoices.CANCELLED

            ).count(),

            'total_verified_units': total_units

        })
        
        # ==================================================
# DONOR ELIGIBILITY INFORMATION
# ==================================================

class DonorEligibilityInformationView(APIView):

    permission_classes = [IsDonor]

    def get(self, request):

        donor = get_object_or_404(

            DonorProfile,

            user=request.user,

            active_status=True

        )

        today = timezone.localdate()

        days_since_last_donation = None

        if donor.last_donation_date:

            days_since_last_donation = (

                today - donor.last_donation_date

            ).days

        has_scheduled_donation = Donation.objects.filter(

            donor=donor,

            active_status=True,

            status=DonationStatusChoices.SCHEDULED

        ).exists()

        return Response({

            'donor_uuid': donor.uuid,

            'blood_group': donor.blood_group,

            'age': donor.age,

            'weight': donor.weight,

            'last_donation_date': donor.last_donation_date,

            'days_since_last_donation': days_since_last_donation,

            'is_available': donor.is_available,

            'is_verified': request.user.is_verified,

            'has_scheduled_donation': has_scheduled_donation,

            'eligibility_status': 'Medical Assessment Required',

            'medical_verification_required': True,

            'guidelines': [

                'Consult a qualified healthcare professional.',

                'Disclose previous donations and medical history.',

                'Complete required health and laboratory screening.',

                'Follow institution-specific donation instructions.',

                'Donation intervals depend on donation type and applicable medical guidelines.'

            ]

        })
        
 # ==================================================
# REQUEST FULFILLMENT VERIFICATION
# ==================================================

class BloodRequestFulfillmentCreateView(APIView):

    permission_classes = [
        FulfillmentVerificationPermission
    ]

    def post(self, request, uuid):

        serializer = FulfillmentCreateSerializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        fulfillment = record_request_fulfillment(

            request.user,

            uuid,

            serializer.validated_data

        )

        blood_request = fulfillment.blood_request

        fulfilled_units = get_fulfilled_units(
            blood_request
        )

        return Response(

            {

                'message': 'Blood fulfillment verified',

                'fulfillment': FulfillmentAPISerializer(
                    fulfillment
                ).data,

                'units_required': blood_request.units_required,

                'units_fulfilled': fulfilled_units,

                'units_remaining': max(

                    blood_request.units_required - fulfilled_units,

                    0

                ),

                'request_status': blood_request.status

            },

            status=status.HTTP_201_CREATED

        )
        
        # ==================================================
# REQUEST FULFILLMENT SUMMARY
# ==================================================

class BloodRequestFulfillmentSummaryView(APIView):

    permission_classes = [
        BloodRequestManagementPermission
    ]

    def get(self, request, uuid):

        blood_request = get_object_or_404(

            managed_blood_requests(
                request,
                self
            ),

            uuid=uuid

        )

        self.check_object_permissions(
            request,
            blood_request
        )

        fulfilled_units = get_fulfilled_units(
            blood_request
        )

        remaining_units = max(

            blood_request.units_required - fulfilled_units,

            0

        )

        progress = round(

            fulfilled_units / blood_request.units_required * 100,

            2

        )

        return Response({

            'request_uuid': blood_request.uuid,

            'blood_group': blood_request.blood_group,

            'blood_component': blood_request.blood_component,

            'units_required': blood_request.units_required,

            'units_fulfilled': fulfilled_units,

            'units_remaining': remaining_units,

            'fulfillment_percentage': min(progress, 100),

            'status': blood_request.status,

            'fully_fulfilled': remaining_units == 0

        })       
        
        # ==================================================
# ADMIN DASHBOARD
# ==================================================

class AdminDashboardView(APIView):

    permission_classes = [IsAdmin]

    def get(self, request):

        serializer = AdminDashboardFilterSerializer(

            data=request.query_params

        )

        serializer.is_valid(
            raise_exception=True
        )

        filters = serializer.validated_data

        return Response({

            'message': 'Dashboard statistics retrieved',

            'filters': filters,

            'dashboard': get_dashboard_statistics(
                filters
            )

        })
        
        # ==================================================
# ADMIN ANALYTICS SECTIONS
# ==================================================

class AdminAnalyticsView(APIView):

    permission_classes = [IsAdmin]

    def get(self, request, section):

        handlers = {

            'users': get_user_statistics,

            'institutions': get_institution_statistics,

            'donors': get_donor_statistics,

            'requests': get_request_statistics,

            'inventory': get_inventory_statistics,

            'donations': get_donation_statistics,

            'reports': get_report_statistics

        }

        serializer = AdminDashboardFilterSerializer(

            data=request.query_params

        )

        serializer.is_valid(
            raise_exception=True
        )

        filters = serializer.validated_data

        if section == 'monthly':

            result = get_monthly_statistics(

                filters.get('months', 6)

            )

        elif section in handlers:

            result = handlers[section](filters)

        else:

            return Response(

                {

                    'detail': 'Analytics section not found.'

                },

                status=status.HTTP_404_NOT_FOUND

            )

        return Response({

            'section': section,

            'filters': filters,

            'statistics': result

        })

# ==================================================
# USER REPORT LIST AND CREATE
# ==================================================

class ReportListCreateView(ListCreateAPIView):

    permission_classes = [
        ReportOwnerPermission
    ]

    filter_backends = [
        DjangoFilterBackend,
        SearchFilter,
        OrderingFilter
    ]

    filterset_fields = [
        'status'
    ]

    search_fields = [
        'title'
    ]

    ordering_fields = [
        'created_at',
        'updated_at',
        'status'
    ]

    ordering = ['-created_at']


    def get_throttles(self):

        throttles = super().get_throttles()

        if self.request.method == 'POST':

            throttles.append(
                ReportSubmissionRateThrottle()
            )

        return throttles


    def get_queryset(self):

        return Report.objects.filter(

            reported_by=self.request.user,

            active_status=True

        ).select_related(

            'blood_request'

        )


    def get_serializer_class(self):

        if self.request.method == 'POST':

            return ReportSubmissionSerializer

        return UserReportAPISerializer


    def create(self, request, *args, **kwargs):

        serializer = self.get_serializer(

            data=request.data

        )

        serializer.is_valid(

            raise_exception=True

        )

        report = submit_report(

            request.user,

            serializer.validated_data

        )

        return Response(

            {

                'message': 'Report submitted successfully',

                'report': UserReportAPISerializer(

                    report

                ).data

            },

            status=status.HTTP_201_CREATED

        )

        
        # ==================================================
# USER REPORT DETAIL
# ==================================================

class ReportDetailView(RetrieveAPIView):

    permission_classes = [

        ReportOwnerPermission

    ]

    serializer_class = UserReportAPISerializer

    lookup_field = 'uuid'

    filter_backends = []

    def get_queryset(self):

        return Report.objects.filter(

            reported_by=self.request.user,

            active_status=True

        ).select_related(

            'blood_request'

        )
        
        # ==================================================
# ADMIN REPORT LIST
# ==================================================

class AdminReportListView(ListAPIView):

    permission_classes = [IsAdmin]

    serializer_class = AdminReportAPISerializer

    queryset = Report.objects.filter(

        active_status=True

    ).select_related(

        'reported_by',

        'reported_user',

        'blood_request',

        'reviewed_by'

    )

    filterset_fields = [

        'status',

        'reported_by__role',

        'reported_by',

        'reported_user',

        'reviewed_by'

    ]

    search_fields = [

        'title',

        'description'

    ]

    ordering_fields = [

        'created_at',

        'updated_at',

        'reviewed_at',

        'status'

    ]

    ordering = ['-created_at']
    
    # ==================================================
# ADMIN REPORT DETAIL
# ==================================================

class AdminReportDetailView(RetrieveAPIView):

    permission_classes = [IsAdmin]

    serializer_class = AdminReportAPISerializer

    queryset = Report.objects.filter(

        active_status=True

    ).select_related(

        'blood_request'

    )

    lookup_field = 'uuid'

    filter_backends = []
    
    # ==================================================
# ADMIN REPORT REVIEW
# ==================================================

class AdminReportReviewView(APIView):

    permission_classes = [IsAdmin]

    def patch(self, request, uuid):

        serializer = ReportReviewSerializer(

            data=request.data

        )

        serializer.is_valid(

            raise_exception=True

        )

        report = review_report(

            request.user,

            uuid,

            serializer.validated_data

        )

        return Response({

            'message': 'Report reviewed successfully',

            'report': AdminReportAPISerializer(

                report

            ).data

        })
        
class ReportParticipantListView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request, uuid):

        if (
            not request.user.is_active
            or request.user.role == RoleChoices.ADMIN
            or request.user.is_staff
            or request.user.is_superuser
        ):
            raise NotFound(
                'Blood request not found.'
            )

        blood_request = get_object_or_404(
            BloodRequest.objects.filter(
                active_status=True
            ),
            uuid=uuid
        )

        participant_ids = get_request_participants(
            blood_request
        )

        if request.user.pk not in participant_ids:
            raise NotFound(
                'Blood request not found.'
            )

        participants = (
            Profile.objects.filter(
                pk__in=participant_ids,
                is_active=True,
                is_staff=False,
                is_superuser=False
            )
            .exclude(pk=request.user.pk)
            .exclude(role=RoleChoices.ADMIN)
            .order_by('role', 'pk')
        )

        results = [
            {
                'id': participant.pk,
                'role': participant.role,
                'label': (
                    f'{participant.role} participant '
                    f'#{participant.pk}'
                )
            }
            for participant in participants
        ]

        return Response({
            'request_uuid': str(
                blood_request.uuid
            ),
            'participants': results
        })               