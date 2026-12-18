
"use strict";

import { apiRequest } from "../api.js";


export const BLOOD_GROUPS = [

    "A+", "A-", "B+", "B-",
    "AB+", "AB-", "O+", "O-"

];


export const BLOOD_COMPONENTS = [

    "Whole Blood",
    "Red Cells",
    "Plasma",
    "Platelets"

];


export const LOW_STOCK_THRESHOLD = 5;

export const EXPIRY_WARNING_DAYS = 7;

const MAX_UNITS = 2147483647;

const INVENTORY_ENDPOINT = "blood/inventory/";


// ==================================================
// VALIDATION
// ==================================================

export function validateUuid(uuid) {

    const value = String(uuid);

    if (!/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(value)) {

        throw new Error("Invalid inventory identifier.");

    }

    return value;

}


export function todayDate() {

    // Match the existing Django Asia/Kolkata timezone.

    const parts = new Intl.DateTimeFormat("en-GB", {

        timeZone: "Asia/Kolkata",

        year: "numeric",

        month: "2-digit",

        day: "2-digit"

    }).formatToParts(new Date());

    const get = type => parts.find(
        part => part.type === type
    ).value;

    return `${get("year")}-${get("month")}-${get("day")}`;

}


export function validateUnits(value, minimum = 0) {

    if (

        value === "" ||

        value === null ||

        value === undefined ||

        !/^\d+$/.test(String(value))

    ) {

        throw new Error("Enter a valid whole number of units.");

    }

    const units = Number(value);

    if (

        !Number.isSafeInteger(units) ||

        units < minimum ||

        units > MAX_UNITS

    ) {

        throw new Error(

            `Units must be between ${minimum} and ${MAX_UNITS}.`

        );

    }

    return units;

}


function validDate(value) {

    if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) {

        return false;

    }

    const parsed = new Date(`${value}T00:00:00Z`);

    return !Number.isNaN(parsed.getTime()) &&

        parsed.toISOString().slice(0, 10) === value;

}


export function validateBatch(data, existing = null) {

    const units = validateUnits(data.units_available);

    if (existing) {

        if (

            isExpired(existing) &&

            units > Number(existing.units_available)

        ) {

            throw new Error(

                "Units cannot be increased for expired stock."

            );

        }

        return {

            units_available: units

        };

    }

    const batchNumber = String(
        data.batch_number ?? ""
    ).trim();

    if (!batchNumber || batchNumber.length > 100) {

        throw new Error(

            "Batch number must contain 1 to 100 characters."

        );

    }

    if (!BLOOD_GROUPS.includes(data.blood_group)) {

        throw new Error("Select a valid blood group.");

    }

    if (!BLOOD_COMPONENTS.includes(data.blood_component)) {

        throw new Error("Select a valid blood component.");

    }

    if (!validDate(data.expiry_date)) {

        throw new Error("Enter a valid expiry date.");

    }

    if (data.expiry_date < todayDate()) {

        throw new Error("Expiry date cannot be in the past.");

    }

    return {

        batch_number: batchNumber,

        blood_group: data.blood_group,

        blood_component: data.blood_component,

        units_available: units,

        expiry_date: data.expiry_date

    };

}


export function validateStockFilters(data) {

    if (!BLOOD_GROUPS.includes(data.blood_group)) {

        throw new Error("Select a valid blood group.");

    }

    if (

        data.blood_component &&

        !BLOOD_COMPONENTS.includes(data.blood_component)

    ) {

        throw new Error("Select a valid blood component.");

    }

    if (

        data.institution_type &&

        !["Hospital", "Blood Bank"].includes(
            data.institution_type
        )

    ) {

        throw new Error("Select a valid institution type.");

    }

    const city = String(data.city ?? "").trim();

    const district = String(data.district ?? "").trim();

    if (city.length > 100 || district.length > 100) {

        throw new Error("Location filters are too long.");

    }

    return {

        blood_group: data.blood_group,

        blood_component: data.blood_component,

        institution_type: data.institution_type,

        city,

        district,

        min_units: validateUnits(data.min_units, 1)

    };

}


// ==================================================
// EXPIRY AND STOCK STATUS
// ==================================================

export function isExpired(item) {

    return item.is_expired === true ||

        (

            validDate(String(item.expiry_date)) &&

            item.expiry_date < todayDate()

        );

}


export function daysUntilExpiry(item) {

    if (item.days_until_expiry != null) {

        const value = Number(item.days_until_expiry);

        if (Number.isFinite(value)) {

            return value;

        }

    }

    if (!validDate(String(item.expiry_date))) {

        return null;

    }

    const expiry = Date.parse(
        `${item.expiry_date}T00:00:00Z`
    );

    const today = Date.parse(
        `${todayDate()}T00:00:00Z`
    );

    return Math.round(
        (expiry - today) / 86400000
    );

}


export function isLowStock(item) {

    const units = Number(item.units_available);

    return !isExpired(item) &&

        units > 0 &&

        units <= LOW_STOCK_THRESHOLD;

}


export function isExpiringSoon(item) {

    const days = daysUntilExpiry(item);

    return !isExpired(item) &&

        Number(item.units_available) > 0 &&

        days !== null &&

        days >= 0 &&

        days <= EXPIRY_WARNING_DAYS;

}


export function isUsable(item) {

    return item.active_status !== false &&

        !isExpired(item) &&

        validDate(String(item.expiry_date)) &&

        Number(item.units_available) > 0;

}


// ==================================================
// API HELPERS
// ==================================================

function queryString(filters = {}) {

    const params = new URLSearchParams();

    for (const [key, value] of Object.entries(filters)) {

        if (

            value !== undefined &&

            value !== null &&

            value !== ""

        ) {

            params.set(key, String(value));

        }

    }

    const query = params.toString();

    return query ? `?${query}` : "";

}


export function listInventory(filters = {}) {

    return apiRequest(

        `${INVENTORY_ENDPOINT}${queryString(filters)}`

    );

}


export function getInventory(uuid) {

    return apiRequest(

        `${INVENTORY_ENDPOINT}${validateUuid(uuid)}/`

    );

}


export function createInventory(payload) {

    return apiRequest(

        INVENTORY_ENDPOINT,

        {

            method: "POST",

            body: payload

        }

    );

}


export function updateInventory(uuid, payload) {

    return apiRequest(

        `${INVENTORY_ENDPOINT}${validateUuid(uuid)}/`,

        {

            method: "PATCH",

            body: payload

        }

    );

}


export function deleteInventory(uuid) {

    return apiRequest(

        `${INVENTORY_ENDPOINT}${validateUuid(uuid)}/`,

        {

            method: "DELETE"

        }

    );

}


export function getInventorySummary() {

    return apiRequest(

        `${INVENTORY_ENDPOINT}summary/`

    );

}


export function searchBloodStock(filters) {

    return apiRequest(

        `${INVENTORY_ENDPOINT}search/${queryString(filters)}`

    );

}


// ==================================================
// RESPONSE NORMALIZATION
// ==================================================

export function extractInventory(response) {

    const item = response?.inventory ??

        response?.batch ??

        response?.data ??

        response;

    if (!item || typeof item !== "object" || !item.uuid) {

        throw new Error("Unexpected inventory response.");

    }

    return item;

}


export function extractSummary(response) {

    const summary = response?.summary ??

        response?.statistics ??

        response;

    if (!summary || typeof summary !== "object") {

        throw new Error("Unexpected inventory summary.");

    }

    return summary;

}


export function extractList(response) {

    if (Array.isArray(response)) {

        return {

            results: response,

            count: response.length,

            next: null,

            previous: null

        };

    }

    const keys = [

        "results",

        "inventory",

        "stock",

        "available_stock",

        "matches",

        "institutions"

    ];

    for (const key of keys) {

        if (Array.isArray(response?.[key])) {

            return {

                results: response[key],

                count: response.count ?? response[key].length,

                next: response.next ?? null,

                previous: response.previous ?? null

            };

        }

    }

    throw new Error("Unexpected inventory list response.");

}


// ==================================================
// COMPLETE INVENTORY COLLECTION
// ==================================================

export async function collectInventory() {

    const records = [];

    const visited = new Set();

    let page = 1;

    const maxPages = 100;

    while (page <= maxPages) {

        const response = extractList(

            await listInventory({ page })

        );

        for (const item of response.results) {

            if (!item.uuid || visited.has(item.uuid)) {

                throw new Error(

                    "Inventory pagination returned duplicate or invalid records."

                );

            }

            visited.add(item.uuid);

            records.push(item);

        }

        if (!response.next) {

            return records;

        }

        page += 1;

    }

    throw new Error(

        "Inventory is too large for complete client-side analytics."

    );

}
