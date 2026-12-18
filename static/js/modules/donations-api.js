
import { apiRequest } from "../api.js";


const ROOT = "blood/";

const ACTION_METHOD = {
    complete: "PATCH",
    cancel: "PATCH"
};


export const BLOOD_GROUPS = [
    "A+", "A-", "B+", "B-",
    "AB+", "AB-", "O+", "O-"
];


export const COMPONENTS = [
    "Whole Blood",
    "Red Cells",
    "Plasma",
    "Platelets"
];


export const DONATION_STATUSES = [
    "Scheduled",
    "Completed",
    "Cancelled"
];


// ==================================================
// UUID VALIDATION
// ==================================================

export function isUUID(value) {
    return /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i
        .test(String(value || ""));
}


function uuid(value) {
    if (!isUUID(value)) {
        throw new Error("Invalid record identifier.");
    }

    return value;
}


// ==================================================
// QUERY PARAMETERS
// ==================================================

function query(params = {}) {
    const result = new URLSearchParams();

    Object.entries(params).forEach(([key, value]) => {
        if (
            value !== "" &&
            value !== null &&
            value !== undefined
        ) {
            result.set(key, String(value));
        }
    });

    const output = result.toString();

    return output ? `?${output}` : "";
}


// ==================================================
// API WRITE HELPER
// ==================================================

function write(endpoint, method, payload) {

    // Pass the original JavaScript object.
    // The shared apiRequest() helper handles JSON
    // serialization and request headers.
    //
    // Do not use JSON.stringify(payload) here,
    // because that would double-encode the body.

    return apiRequest(
        `${ROOT}${endpoint}`,
        {
            method,
            body: payload
        }
    );
}


// ==================================================
// PAGINATION NORMALIZATION
// ==================================================

export function normalizePage(data) {
    if (Array.isArray(data)) {
        return {
            results: data,
            count: data.length,
            next: null,
            previous: null
        };
    }

    if (Array.isArray(data?.results)) {
        return {
            results: data.results,
            count: data.count ?? data.results.length,
            next: data.next ?? null,
            previous: data.previous ?? null
        };
    }

    throw new Error("Unexpected list response.");
}


// ==================================================
// DONATION LIST
// ==================================================

export async function listDonations(filters = {}) {
    const data = await apiRequest(
        `${ROOT}donations/${query(filters)}`
    );

    return normalizePage(data);
}


// ==================================================
// DONATION SUMMARY
// ==================================================

export async function getDonationSummary() {
    const data = await apiRequest(
        `${ROOT}donations/summary/`
    );

    return data.summary ?? data;
}


// ==================================================
// DONATION DETAILS
// ==================================================

export function getDonation(id) {
    return apiRequest(
        `${ROOT}donations/${uuid(id)}/`
    );
}


// ==================================================
// DONATION SCHEDULING
// ==================================================

export function scheduleDonation(payload) {
    return write(
        "donations/",
        "POST",
        payload
    );
}


// ==================================================
// DONATION COMPLETION
// ==================================================

export function completeDonation(id, payload) {
    return write(
        `donations/${uuid(id)}/complete/`,
        ACTION_METHOD.complete,
        payload
    );
}


// ==================================================
// DONATION CANCELLATION
// ==================================================

export function cancelDonation(id, remarks) {
    return write(
        `donations/${uuid(id)}/cancel/`,
        ACTION_METHOD.cancel,
        { remarks }
    );
}


// ==================================================
// DONOR DONATION HISTORY
// ==================================================

export async function getDonationHistory(filters = {}) {
    const data = await apiRequest(
        `${ROOT}donors/me/donations/${query(filters)}`
    );

    return normalizePage(data);
}


// ==================================================
// DONOR ELIGIBILITY
// ==================================================

export async function getEligibility() {
    const data = await apiRequest(
        `${ROOT}donors/me/eligibility/`
    );

    return data.eligibility ?? data;
}


// ==================================================
// BLOOD REQUEST DETAILS
// ==================================================

export function getRequest(id) {
    return apiRequest(
        `${ROOT}requests/${uuid(id)}/`
    );
}


// ==================================================
// ACCEPTED DONOR RESPONSES
// ==================================================

export async function getAcceptedResponses(
    id,
    page = 1
) {
    const data = await apiRequest(
        `${ROOT}requests/${uuid(id)}/responses/${query({
            page
        })}`
    );

    const result = normalizePage(data);

    return {
        ...result,
        results: result.results.filter(
            item => item.status === "Accepted"
        )
    };
}


// ==================================================
// AVAILABLE AND VERIFIED DONORS
// ==================================================

export async function getAvailableDonors(
    filters = {}
) {
    const data = await apiRequest(
        `${ROOT}donors/${query(filters)}`
    );

    const result = normalizePage(data);

    return {
        ...result,
        results: result.results.filter(
            donor =>
                donor.is_available === true &&
                donor.is_verified === true
        )
    };
}


// ==================================================
// REQUEST FULFILLMENT SUMMARY
// ==================================================

export async function getFulfillmentSummary(id) {
    const data = await apiRequest(
        `${ROOT}requests/${uuid(id)}/fulfillment-summary/`
    );

    return data.summary ?? data.fulfillment_summary ?? data;
}


// ==================================================
// RECORD VERIFIED BLOOD FULFILLMENT
// ==================================================

export function recordFulfillment(id, payload) {
    return write(
        `requests/${uuid(id)}/fulfillments/`,
        "POST",
        payload
    );
}
