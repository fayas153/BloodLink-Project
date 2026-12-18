
import { apiRequest } from "../api.js";

const ROOT = "blood/";

const METHODS = {
    markAllRead: "PATCH",
    deleteNotification: "DELETE"
};

export const NOTIFICATION_TYPES = [
    "Blood Request",
    "Donor Response",
    "Status Update",
    "Verification",
    "General"
];

export const REPORT_STATUSES = [
    "Pending",
    "Under Review",
    "Resolved",
    "Rejected"
];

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

function query(params = {}) {
    const search = new URLSearchParams();

    Object.entries(params).forEach(([key, value]) => {
        if (
            value !== "" &&
            value !== undefined &&
            value !== null
        ) {
            search.set(key, String(value));
        }
    });

    const result = search.toString();

    return result ? `?${result}` : "";
}

function write(endpoint, method, payload) {
    const options = { method };

    if (payload !== undefined) {

        // api.js performs JSON serialization.
        // Avoid double JSON encoding.

        options.body = payload;
    }

    return apiRequest(
        `${ROOT}${endpoint}`,
        options
    );
}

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

    throw new Error("Unexpected API list response.");
}


// ==================================================
// NOTIFICATIONS
// ==================================================

export async function listNotifications(filters = {}) {
    const data = await apiRequest(
        `${ROOT}notifications/${query(filters)}`
    );

    return normalizePage(data);
}

export async function getUnreadCount() {
    const data = await apiRequest(
        `${ROOT}notifications/unread-count/`
    );

    const count = Number(
        data.unread_count ?? data.count
    );

    if (
        !Number.isSafeInteger(count) ||
        count < 0
    ) {
        throw new Error(
            "Invalid unread notification count."
        );
    }

    return count;
}

export async function getNotification(id) {
    const data = await apiRequest(
        `${ROOT}notifications/${uuid(id)}/`
    );

    return data.notification ?? data;
}

export function updateNotificationRead(id, isRead) {
    return write(
        `notifications/${uuid(id)}/read/`,
        "PATCH",
        {
            is_read: Boolean(isRead)
        }
    );
}

export function markAllNotificationsRead() {
    return write(
        "notifications/mark-all-read/",
        METHODS.markAllRead,
        {}
    );
}

export function deleteNotification(id) {
    return write(
        `notifications/${uuid(id)}/delete/`,
        METHODS.deleteNotification
    );
}


// ==================================================
// REPORTS
// ==================================================

export async function listReports(filters = {}) {
    const data = await apiRequest(
        `${ROOT}reports/${query(filters)}`
    );

    return normalizePage(data);
}

export async function getReport(id) {
    const data = await apiRequest(
        `${ROOT}reports/${uuid(id)}/`
    );

    return data.report ?? data;
}

export function submitReport(payload) {
    return write(
        "reports/",
        "POST",
        payload
    );
}

export async function getBloodRequest(id) {
    const data = await apiRequest(
        `${ROOT}requests/${uuid(id)}/`
    );

    return (
        data.blood_request ??
        data.request ??
        data
    );
}

export async function getReportParticipants(id) {
    const data = await apiRequest(
        `${ROOT}requests/${uuid(id)}/report-participants/`
    );

    if (!Array.isArray(data.participants)) {
        throw new Error(
            "Unable to load authorized participants."
        );
    }

    return data.participants;
}
