
"use strict";

import { apiRequest } from "../api.js";


function validateUuid(uuid) {

    const value = String(uuid);

    if (!/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(value)) {

        throw new Error("Invalid blood request identifier.");

    }

    return value;

}


function buildQuery(filters) {

    const params = new URLSearchParams();

    const allowed = [

        "blood_group",

        "radius_km",

        "limit",

        "city",

        "district",

        "hospital_uuid"

    ];

    for (const key of allowed) {

        const value = filters[key];

        if (

            value !== undefined &&

            value !== null &&

            value !== ""

        ) {

            params.set(key, String(value));

        }

    }

    return params.toString();

}


// ==================================================
// GENERAL DONOR SEARCH
// ==================================================

export function searchDonors(filters) {

    return apiRequest(

        `blood/donors/search/?${buildQuery(filters)}`

    );

}


// ==================================================
// REQUEST-SPECIFIC MATCHING
// ==================================================

export function getMatchingDonors(uuid, filters) {

    return apiRequest(

        `blood/requests/${validateUuid(uuid)}/matching-donors/?${buildQuery(filters)}`

    );

}


// ==================================================
// AI PRIORITIZATION
// ==================================================

export function prioritizeDonors(uuid, filters, useAI = true) {

    return apiRequest(

        `blood/requests/${validateUuid(uuid)}/ai-priority/`,

        {

            method: "POST",

            body: {

                radius_km: Number(filters.radius_km),

                limit: Number(filters.limit),

                use_ai: Boolean(useAI)

            }

        }

    );

}


// ==================================================
// RESPONSE NORMALIZATION
// ==================================================

export function extractMatchingDonors(response) {

    if (Array.isArray(response)) {

        return response;

    }

    for (const key of [

        "matching_donors",

        "matched_donors",

        "donors",

        "results",

        "candidates"

    ]) {

        if (Array.isArray(response?.[key])) {

            return response[key];

        }

    }

    throw new Error("Unexpected donor matching response.");

}


export function extractAIPlan(response) {

    const plan = response?.plan;

    if (

        !plan ||

        !Array.isArray(plan.prioritized_donors) ||

        !Array.isArray(plan.coordination_steps)

    ) {

        throw new Error("Unexpected coordination plan response.");

    }

    return plan;

}
