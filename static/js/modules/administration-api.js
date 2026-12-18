import { apiRequest } from "../api.js";

import {
    normalizePage,
    isUUID
} from "./communications-api.js";


// ==================================================
// QUERY PARAMETERS
// ==================================================

function query(filters = {}) {

    const params = new URLSearchParams();

    Object.entries(filters).forEach(([key, value]) => {

        if (
            value !== "" &&
            value !== null &&
            value !== undefined
        ) {
            params.set(key, String(value));
        }

    });

    const result = params.toString();

    return result ? `?${result}` : "";
}


// ==================================================
// USER ID VALIDATION
// ==================================================

function userId(value) {

    const id = Number(value);

    if (
        !Number.isSafeInteger(id) ||
        id < 1
    ) {
        throw new Error("Invalid user identifier.");
    }

    return id;
}


// ==================================================
// UUID VALIDATION
// ==================================================

function uuid(value) {

    if (!isUUID(value)) {
        throw new Error("Invalid record identifier.");
    }

    return value;
}


// ==================================================
// SHARED ADMINISTRATIVE PATCH REQUEST
// ==================================================

function patch(endpoint, payload) {

    // Pass the JavaScript object directly.
    // The shared api.js handles JSON serialization.
    // Do not use JSON.stringify() here.

    return apiRequest(endpoint, {

        method: "PATCH",

        body: payload

    });
}


// ==================================================
// USER MANAGEMENT
// ==================================================

export async function listUsers(filters = {}) {

    const data = await apiRequest(
        `auth/admin/users/${query(filters)}`
    );

    return normalizePage(data);
}


export async function getUser(id) {

    const data = await apiRequest(
        `auth/admin/users/${userId(id)}/`
    );

    return data.user ?? data;
}


export function verifyUser(id, verified) {

    return patch(

        `auth/admin/users/${userId(id)}/verify/`,

        {
            is_verified: Boolean(verified)
        }

    );
}


export function updateUserStatus(id, active) {

    return patch(

        `auth/admin/users/${userId(id)}/status/`,

        {
            is_active: Boolean(active)
        }

    );
}


// ==================================================
// REPORT MANAGEMENT
// ==================================================

export async function listAdminReports(filters = {}) {

    const data = await apiRequest(
        `blood/admin/reports/${query(filters)}`
    );

    return normalizePage(data);
}


export async function getAdminReport(id) {

    const data = await apiRequest(
        `blood/admin/reports/${uuid(id)}/`
    );

    return data.report ?? data;
}


export function reviewReport(id, status, remarks) {

    return patch(

        `blood/admin/reports/${uuid(id)}/review/`,

        {
            status,
            admin_remarks: remarks
        }

    );
}


// ==================================================
// AUDIT LOGS
// ==================================================

export async function listAuditLogs(filters = {}) {

    const data = await apiRequest(
        `auth/admin/audit-logs/${query(filters)}`
    );

    return normalizePage(data);
}


export async function getAuditLog(id) {

    const data = await apiRequest(
        `auth/admin/audit-logs/${uuid(id)}/`
    );

    return data.audit_log ?? data;
}


// ==================================================
// ADMINISTRATIVE ANALYTICS
// ==================================================

export async function getDashboard(filters = {}) {

    const data = await apiRequest(
        `blood/admin/dashboard/${query(filters)}`
    );

    return data.dashboard ?? data;
}


export async function getAnalytics(section, filters = {}) {

    const allowedSections = [

        "users",
        "institutions",
        "donors",
        "requests",
        "inventory",
        "donations",
        "reports",
        "monthly"

    ];

    if (!allowedSections.includes(section)) {

        throw new Error("Invalid analytics section.");

    }

    const data = await apiRequest(

        `blood/admin/analytics/${section}/${query(filters)}`

    );

    return data.statistics ?? data;
}