
"use strict";

import { apiRequest } from "../api.js";


const REQUESTS = "blood/requests/";

const HOSPITALS = "blood/hospitals/";


function requestPath(uuid) {

    const value = String(uuid);

    if (!/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(value)) {

        throw new Error("Invalid request identifier.");

    }

    return `${REQUESTS}${value}/`;

}


export function extractItems(response) {

    if (Array.isArray(response)) {

        return response;

    }

    for (const key of [
        "results",
        "requests",
        "hospitals",
        "responses",
        "tracking",
        "tracking_history"
    ]) {

        if (Array.isArray(response?.[key])) {

            return response[key];

        }

    }

    throw new Error("Unexpected list response.");

}


export function extractRequest(response) {

    const item =

        response?.blood_request ??

        response?.request ??

        response;

    if (!item?.uuid) {

        throw new Error("Unexpected blood request response.");

    }

    return item;

}


// ==================================================
// LIST AND FILTER
// ==================================================

export function listRequests(filters = {}, page = 1, own = false) {

    const params = new URLSearchParams();

    const allowedFilters = [
        "search",
        "blood_group",
        "blood_component",
        "urgency",
        "status"
    ];

    for (const key of allowedFilters) {

        if (filters[key]) {

            params.set(key, filters[key]);

        }

    }

    params.set("page", String(page));

    params.set("ordering", "-created_at");

    const endpoint = own

        ? `${REQUESTS}me/`

        : REQUESTS;

    return apiRequest(`${endpoint}?${params.toString()}`);

}


// ==================================================
// REQUEST CRUD
// ==================================================

export function getRequest(uuid) {

    return apiRequest(requestPath(uuid));

}


export function createRequest(payload) {

    return apiRequest(REQUESTS, {

        method: "POST",

        body: payload

    });

}


export function updateRequest(uuid, payload) {

    return apiRequest(requestPath(uuid), {

        method: "PATCH",

        body: payload

    });

}


export function deleteRequest(uuid) {

    return apiRequest(requestPath(uuid), {

        method: "DELETE"

    });

}


// ==================================================
// STATUS AND RESPONSES
// ==================================================

export function updateRequestStatus(uuid, payload) {

    return apiRequest(`${requestPath(uuid)}status/`, {

        method: "PATCH",

        body: payload

    });

}


export function respondToRequest(uuid, payload) {

    return apiRequest(`${requestPath(uuid)}respond/`, {

        method: "POST",

        body: payload

    });

}


export function getRequestResponses(uuid, page = 1) {

    return apiRequest(

        `${requestPath(uuid)}responses/?page=${page}`

    );

}


export function getRequestTracking(uuid, page = 1) {

    return apiRequest(

        `${requestPath(uuid)}tracking/?page=${page}`

    );

}


// ==================================================
// VERIFIED HOSPITAL DIRECTORY
// ==================================================

export async function getVerifiedHospitals() {

    const hospitals = new Map();

    let page = 1;

    while (true) {

        const response = await apiRequest(

            `${HOSPITALS}?page=${page}&ordering=name`

        );

        for (const hospital of extractItems(response)) {

            const verified =

                hospital.user?.is_verified ??

                hospital.is_verified;

            if (

                hospital.uuid &&

                verified !== false &&

                hospital.active_status !== false

            ) {

                hospitals.set(hospital.uuid, hospital);

            }

        }

        if (!response?.next) {

            break;

        }

        page += 1;

        if (page > 1000) {

            throw new Error(

                "Hospital directory pagination limit reached."

            );

        }

    }

    return [...hospitals.values()];

}


// ==================================================
// LOAD COMPLETE PAGINATED COLLECTION
// ==================================================

export async function loadAllPages(loader) {

    const items = [];

    let page = 1;

    while (true) {

        const response = await loader(page);

        items.push(...extractItems(response));

        if (!response?.next) {

            return items;

        }

        page += 1;

        if (page > 1000) {

            throw new Error("Pagination limit reached.");

        }

    }

}
