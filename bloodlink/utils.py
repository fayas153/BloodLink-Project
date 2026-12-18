from django.core.mail import EmailMultiAlternatives
from django.core.validators import validate_email
from django.template.loader import render_to_string
from django.utils.html import strip_tags

import math

from geopy.distance import geodesic


# Phase 11 - Gemini AI Integration

import json
import logging

from typing import List, Literal

from django.conf import settings

from google import genai
from google.genai import types

from pydantic import BaseModel, Field


logger = logging.getLogger(__name__)


class PrioritizedDonor(BaseModel):

    candidate_id: int = Field(
        description='Temporary candidate identifier'
    )

    reason: Literal[
        'Nearest candidate',
        'Nearby candidate',
        'Backup candidate'
    ]


class DonorPriorityPlan(BaseModel):

    prioritized_donors: List[PrioritizedDonor]

    coordination_steps: List[
        Literal[
            'Confirm donor willingness',
            'Confirm hospital requirements',
            'Arrange hospital coordination',
            'Complete professional screening',
            'Confirm donation appointment',
            'Review backup candidates'
        ]
    ]


# Calculate geographical distance

def calculate_distance(
    source_latitude,
    source_longitude,
    destination_latitude,
    destination_longitude
):

    source = (
        float(source_latitude),
        float(source_longitude)
    )

    destination = (
        float(destination_latitude),
        float(destination_longitude)
    )

    return geodesic(
        source,
        destination
    ).km


# Smart Donor Search

def find_matching_donors(
    blood_group,
    latitude,
    longitude,
    radius=10,
    city=None,
    district=None,
    limit=20
):

    from blood.models import DonorProfile

    queryset = DonorProfile.objects.filter(

        blood_group=blood_group,

        active_status=True,

        is_available=True,

        user__is_active=True,

        user__is_verified=True,

        user__role='Donor',

        latitude__isnull=False,

        longitude__isnull=False,

        latitude__gte=-90,

        latitude__lte=90,

        longitude__gte=-180,

        longitude__lte=180

    ).select_related('user')

    if city:

        queryset = queryset.filter(
            user__city__iexact=city
        )

    if district:

        queryset = queryset.filter(
            user__district__iexact=district
        )

    matching_donors = []

    for donor in queryset.iterator():

        distance = calculate_distance(
            latitude,
            longitude,
            donor.latitude,
            donor.longitude
        )

        if distance <= radius:

            matching_donors.append({

                'donor': donor,

                'distance': distance

            })

    matching_donors.sort(

        key=lambda item: (
            item['distance'],
            str(item['donor'].uuid)
        )

    )

    results = []

    for rank, item in enumerate(
        matching_donors[:limit],
        start=1
    ):

        donor = item['donor']

        distance = item['distance']

        # Approximate distance band for privacy

        lower = math.floor(distance / 2) * 2

        upper = lower + 2

        results.append({

            'rank': rank,

            'uuid': donor.uuid,

            'blood_group': donor.blood_group,

            'city': donor.user.city,

            'district': donor.user.district,

            'distance_band_km': (
                f'{lower}-{upper}'
            ),

            'is_available': donor.is_available,

            'is_verified': donor.user.is_verified

        })

    return results


# Prepare privacy-restricted AI candidates

def prepare_ai_candidates(donors):

    candidates = []

    candidate_mapping = {}

    for candidate_id, donor in enumerate(
        donors,
        start=1
    ):

        candidate_mapping[candidate_id] = donor

        candidates.append({

            'candidate_id': candidate_id,

            'distance_rank': donor['rank'],

            'distance_band_km': (
                donor['distance_band_km']
            )

        })

    return candidates, candidate_mapping


# Deterministic fallback

def generate_fallback_plan(donors):

    prioritized_donors = []

    for rank, donor in enumerate(
        donors,
        start=1
    ):

        candidate = dict(donor)

        candidate['priority_rank'] = rank

        candidate['priority_reason'] = (

            'Nearest candidate'

            if rank == 1

            else 'Nearby candidate'

        )

        prioritized_donors.append(candidate)

    if donors:

        coordination_steps = [

            'Confirm hospital requirements',

            'Confirm donor willingness',

            'Arrange hospital coordination',

            'Complete professional screening',

            'Confirm donation appointment'

        ]

    else:

        coordination_steps = [

            'Confirm hospital requirements',

            'Review backup candidates'

        ]

    return {

        'source': 'fallback',

        'ai_used': False,

        'prioritized_donors': prioritized_donors,

        'coordination_steps': coordination_steps

    }


# Create Gemini client when required

def get_gemini_client():

    if not settings.GEMINI_API_KEY:

        raise ValueError(
            'Gemini API key is not configured'
        )

    return genai.Client(

        api_key=settings.GEMINI_API_KEY,

        http_options=types.HttpOptions(

            timeout=settings.GEMINI_TIMEOUT_MS

        )

    )


# Validate AI candidate selection

def validate_ai_priority_plan(
    plan,
    candidates
):

    expected_ids = [

        candidate['candidate_id']

        for candidate in candidates

    ]

    returned_ids = [

        candidate.candidate_id

        for candidate in plan.prioritized_donors

    ]

    if len(returned_ids) != len(expected_ids):

        raise ValueError(
            'AI returned an incorrect candidate count'
        )

    if len(set(returned_ids)) != len(returned_ids):

        raise ValueError(
            'AI returned duplicate candidate IDs'
        )

    if set(returned_ids) != set(expected_ids):

        raise ValueError(
            'AI returned unknown or missing candidate IDs'
        )

    candidate_lookup = {

        candidate['candidate_id']: candidate

        for candidate in candidates

    }

    # AI must preserve geographical distance bands

    original_bands = [

        candidate['distance_band_km']

        for candidate in candidates

    ]

    returned_bands = [

        candidate_lookup[candidate_id][
            'distance_band_km'
        ]

        for candidate_id in returned_ids

    ]

    if returned_bands != original_bands:

        raise ValueError(
            'AI changed the distance-band priority'
        )

    if not 1 <= len(plan.coordination_steps) <= 6:

        raise ValueError(
            'Invalid coordination step count'
        )

    if len(set(plan.coordination_steps)) != len(
        plan.coordination_steps
    ):

        raise ValueError(
            'Duplicate coordination steps'
        )

    required_steps = {

        'Confirm donor willingness',

        'Confirm hospital requirements',

        'Complete professional screening'

    }

    if not required_steps.issubset(
        plan.coordination_steps
    ):

        raise ValueError(
            'Required coordination steps are missing'
        )

    return plan



# Generate AI-assisted donor coordination plan

def generate_donor_priority(
    donors,
    urgency
):

    fallback = generate_fallback_plan(donors)

    # No candidates means no AI request is needed

    if not donors:

        fallback['source'] = 'no_candidates'

        return fallback

    # Missing configuration must not break the API

    if not settings.GEMINI_API_KEY:

        return fallback

    candidates, candidate_mapping = (
        prepare_ai_candidates(donors)
    )

    prompt = f"""
You are assisting with non-clinical blood donation
coordination.

REQUEST URGENCY:
{urgency}

AVAILABLE CANDIDATES:
{json.dumps(candidates)}

RULES:

1. Use only the supplied temporary candidate IDs.

2. Include every candidate exactly once.

3. Never invent or omit candidates.

4. Preserve the original geographical distance bands.

5. Candidates within the same distance band may be
   reordered for administrative coordination.

6. Do not determine medical eligibility, blood
   compatibility, treatment priority or clinical suitability.

7. Do not claim that a candidate has agreed to donate.

8. Do not request personal information.

9. Select only the allowed coordination steps.

10. Include confirmation of hospital requirements,
    donor willingness and professional screening.

11. Return only the requested structured output.
"""

    client = None

    try:

        client = get_gemini_client()

        response = client.models.generate_content(

            model=settings.GEMINI_MODEL,

            contents=prompt,

            config=types.GenerateContentConfig(

                response_mime_type='application/json',

                response_schema=DonorPriorityPlan,

                temperature=0.1

            )

        )

        if response.parsed is None:

            raise ValueError(
                'Gemini returned no structured response'
            )

        plan = DonorPriorityPlan.model_validate(
            response.parsed
        )

        plan = validate_ai_priority_plan(

            plan,

            candidates

        )

        prioritized_donors = []

        for rank, item in enumerate(

            plan.prioritized_donors,

            start=1

        ):

            donor = dict(
                candidate_mapping[item.candidate_id]
            )

            donor['priority_rank'] = rank

            # Derive the displayed reason locally
            # rather than trusting the AI's claim.

            donor['priority_reason'] = (

                'Nearest candidate'

                if donor['rank'] == 1

                else 'Nearby candidate'

            )

            prioritized_donors.append(donor)

        return {

            'source': 'gemini',

            'ai_used': True,

            'prioritized_donors': prioritized_donors,

            'coordination_steps': (
                plan.coordination_steps
            )

        }

    except Exception as error:

        # Avoid logging API keys, prompts or
        # personal information.

        logger.warning(

            'Gemini coordination fallback: %s',

            type(error).__name__

        )

        return fallback

    finally:

        if client is not None:

            try:

                client.close()

            except Exception:

                logger.warning(
                    'Gemini client cleanup failed'
                )

def send_html_email(
    recipient,
    subject,
    context,
    template
):

    try:

        if not recipient:
            return False

        validate_email(recipient)

        html_content = render_to_string(
            template,
            context
        )

        plain_content = strip_tags(
            html_content
        )

        email = EmailMultiAlternatives(

            subject=subject,

            body=plain_content,

            from_email=settings.DEFAULT_FROM_EMAIL,

            to=[recipient]

        )

        email.attach_alternative(

            html_content,

            'text/html'

        )

        sent_count = email.send(
            fail_silently=False
        )

        return sent_count == 1

    except Exception as exc:

        logging.getLogger(__name__).warning(

            'BloodLink email delivery failed: %s',

            type(exc).__name__

        )

        return False