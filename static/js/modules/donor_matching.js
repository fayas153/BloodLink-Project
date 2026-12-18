
"use strict";

import { apiRequest } from "../api.js";

import {

    showMessage,

    clearMessage,

    setLoading

} from "../ui.js";

import {

    getRequest,

    extractRequest,

    getVerifiedHospitals

} from "./request_service.js";

import {

    searchDonors,

    getMatchingDonors,

    prioritizeDonors,

    extractMatchingDonors,

    extractAIPlan

} from "./matching_service.js";

import { createSearchMap } from "./maps.js";


const BLOOD_GROUPS = [

    "A+", "A-",

    "B+", "B-",

    "AB+", "AB-",

    "O+", "O-"

];


function byId(id) {

    return document.getElementById(id);

}


function element(tag, className = "", text = "") {

    const node = document.createElement(tag);

    node.className = className;

    node.textContent = String(text ?? "");

    return node;

}


// ==================================================
// ROLE CHECKS
// ==================================================

export function canUseMatching(user, requestMode) {

    if (user.role === "ADMIN") {

        return true;

    }

    if (user.role === "Requester") {

        return requestMode;

    }

    return [

        "Hospital",

        "Blood Bank"

    ].includes(user.role) &&

    user.is_verified === true;

}


// ==================================================
// VALIDATION
// ==================================================

export function validateMatchingFilters(filters) {

    if (!BLOOD_GROUPS.includes(filters.blood_group)) {

        throw new Error("Select a valid blood group.");

    }

    const radius = Number(filters.radius_km);

    const limit = Number(filters.limit);

    if (

        !Number.isInteger(radius) ||

        radius < 1 ||

        radius > 50

    ) {

        throw new Error("Radius must be between 1 and 50 km.");

    }

    if (

        !Number.isInteger(limit) ||

        limit < 1 ||

        limit > 20

    ) {

        throw new Error("Maximum results must be between 1 and 20.");

    }

    return {

        ...filters,

        radius_km: radius,

        limit

    };

}


// ==================================================
// PRIVACY-SAFE DISTANCE FORMATTING
// ==================================================

function distanceLabel(value) {

    if (Array.isArray(value) && value.length === 2) {

        const lower = Number(value[0]);

        const upper = Number(value[1]);

        if (

            Number.isFinite(lower) &&

            Number.isFinite(upper) &&

            lower >= 0 &&

            upper >= lower

        ) {

            return `${lower}–${upper} km`;

        }

    }

    if (value && typeof value === "object") {

        const lower = value.min ?? value.from ?? value.min_km;

        const upper = value.max ?? value.to ?? value.max_km;

        if (lower != null && upper != null) {

            return distanceLabel([lower, upper]);

        }

    }

    if (

        typeof value === "string" &&

        /^\d+(\.\d+)?\s*[-–]\s*\d+(\.\d+)?\s*(km)?$/i.test(value)

    ) {

        return value.endsWith("km")

            ? value

            : `${value} km`;

    }

    return "Distance band unavailable";

}


// ==================================================
// SAFE DONOR PRESENTATION
// ==================================================

export function publicDonorFields(item, index) {

    return {

        rank: index + 1,

        blood_group: BLOOD_GROUPS.includes(item.blood_group)

            ? item.blood_group

            : "Donor",

        city: typeof item.city === "string"

            ? item.city

            : "",

        district: typeof item.district === "string"

            ? item.district

            : "",

        distance: distanceLabel(item.distance_band_km),

        is_verified: item.is_verified === true,

        is_available: item.is_available === true

    };

}


// ==================================================
// MAIN INITIALIZATION
// ==================================================

export async function initializeDonorMatching(user) {

    const form = byId("matchingForm");

    const message = byId("matchingMessage");

    const params = new URLSearchParams(window.location.search);

    const requestUuid = params.get("request");

    const requestMode = Boolean(requestUuid);

    const state = {

        request: null,

        origin: null,

        hospitals: [],

        map: null,

        busy: false

    };

    if (!canUseMatching(user, requestMode)) {

        byId("matchingAccessDenied").hidden = false;

        return;

    }

    const searchButton = byId("matchingSearchButton");

    const resetButton = byId("matchingResetButton");

    const radiusInput = byId("matchingRadius");

    const groupInput = byId("matchingBloodGroup");

    const hospitalInput = byId("matchingHospital");

    const aiInput = byId("matchingUseAI");

    byId("matchingWorkspace").hidden = false;

    searchButton.disabled = true;

    resetButton.disabled = true;


    try {

        state.map = createSearchMap(byId("matchingMap"));

    } catch (error) {

        byId("matchingMapNotice").textContent = error.message;

    }


    function updateMap() {

        if (!state.map) {

            return;

        }

        state.map.clear();

        if (!state.origin) {

            return;

        }

        const shown = state.map.showOrigin(

            state.origin.latitude,

            state.origin.longitude,

            Number(radiusInput.value)

        );

        if (shown) {

            byId("matchingMapNotice").textContent =

                "Reference location and search radius only. Individual donor locations are hidden.";

        }

    }


    function renderEmpty(text) {

        byId("matchingResults").replaceChildren(

            element("div", "matching-empty", text)

        );

    }


    function clearResults() {

        byId("matchingResults").replaceChildren();

        byId("matchingCount").textContent = "0 results";

        byId("matchingSource").hidden = true;

        byId("coordinationSection").hidden = true;

        byId("coordinationSteps").replaceChildren();

    }


    function renderDonors(items) {

        const container = byId("matchingResults");

        container.replaceChildren();

        byId("matchingCount").textContent =

            `${items.length} matching donor(s)`;

        if (!items.length) {

            renderEmpty(

                "No verified and available donors match these preferences."

            );

            return;

        }

        items.forEach((item, index) => {

            const donor = publicDonorFields(item, index);

            const card = element(

                "article",

                "matching-donor-card"

            );

            const group = element(

                "div",

                "matching-group",

                donor.blood_group

            );

            const info = element(

                "div",

                "matching-donor-information"

            );

            info.append(

                element(

                    "strong",

                    "d-block",

                    `Donor ${String(index + 1).padStart(2, "0")}`

                ),

                element(

                    "p",

                    "small text-secondary mb-1",

                    [donor.city, donor.district]

                        .filter(Boolean)

                        .join(", ") || "Location not disclosed"

                ),

                element(

                    "p",

                    "small mb-1",

                    donor.distance

                )

            );

            if (donor.is_verified) {

                info.append(

                    element(

                        "span",

                        "badge text-bg-success me-1",

                        "Verified"

                    )

                );

            }

            if (donor.is_available) {

                info.append(

                    element(

                        "span",

                        "badge text-bg-light",

                        "Available"

                    )

                );

            }

            card.append(

                group,

                info,

                element(

                    "span",

                    "matching-rank",

                    `#${donor.rank}`

                )

            );

            container.append(card);

        });

    }


    function renderSource(source, aiUsed) {

        const container = byId("matchingSource");

        container.className = "matching-source mt-3";

        if (source === "gemini" && aiUsed === true) {

            container.classList.add("gemini");

            container.textContent =

                "Gemini AI-assisted prioritization";

        } else if (source === "no_candidates") {

            container.textContent =

                "No matching candidates available.";

        } else if (source === "fallback") {

            container.classList.add("fallback");

            container.textContent = aiInput.checked

                ? "Deterministic fallback: AI was not used."

                : "Distance-based prioritization: AI disabled.";

        } else {

            container.textContent =

                "Backend donor matching results";

        }

        container.hidden = false;

    }


    function renderPlan(plan) {

        renderSource(plan.source, plan.ai_used);

        renderDonors(plan.prioritized_donors);

        const steps = byId("coordinationSteps");

        steps.replaceChildren();

        for (const step of plan.coordination_steps) {

            if (typeof step === "string") {

                steps.append(

                    element("li", "", step)

                );

            }

        }

        byId("coordinationSection").hidden =

            !steps.children.length;

    }


    function readFilters() {

        const filters = validateMatchingFilters({

            blood_group: groupInput.value,

            radius_km: radiusInput.value,

            limit: byId("matchingLimit").value,

            city: byId("matchingCity").value.trim(),

            district: byId("matchingDistrict").value.trim()

        });

        if (requestMode) {

            // Blood group comes from the existing request.
            // The AI endpoint accepts radius and limit only.

            return {

                radius_km: filters.radius_km,

                limit: filters.limit

            };

        }

        if (user.role === "ADMIN") {

            if (!hospitalInput.value) {

                throw new Error("Select a reference hospital.");

            }

            filters.hospital_uuid = hospitalInput.value;

        }

        return filters;

    }


    // ==============================================
    // REQUEST CONTEXT
    // ==============================================

    async function initializeRequestContext() {

        state.request = extractRequest(

            await getRequest(requestUuid)

        );

        const item = state.request;

        if (

            !["Pending", "Accepted", "In Progress"].includes(item.status) ||

            item.active_status === false ||

            !(new Date(item.required_date).getTime() > Date.now())

        ) {

            throw new Error(

                "Matching is available only for active requests with a future required date."

            );

        }

        groupInput.value = item.blood_group;

        groupInput.disabled = true;

        byId("matchingLocationFilters").hidden = true;

        byId("matchingAISection").hidden = false;

        const context = byId("matchingRequestContext");

        context.replaceChildren(

            element("h2", "fs-5", "Blood Request"),

            element(

                "p",

                "mb-1",

                item.hospital_name ??

                item.hospital?.name ??

                "Receiving hospital"

            ),

            element(

                "p",

                "text-secondary mb-0",

                `${item.blood_group} · ${item.blood_component} · ${item.units_required} unit(s) · ${item.status}`

            )

        );

        context.hidden = false;

        // Only use hospital coordinates when already
        // supplied by an authorized API response.

        if (

            item.hospital &&

            typeof item.hospital === "object"

        ) {

            state.origin = item.hospital;

        }

        // For an authorized hospital, its own location
        // can be used if it matches the receiving hospital.

        if (user.role === "Hospital" && !state.origin) {

            try {

                const response = await apiRequest(

                    "blood/hospitals/me/"

                );

                const hospital = response.hospital ??

                    response.profile ??

                    response;

                const uuid = typeof item.hospital === "string"

                    ? item.hospital

                    : item.hospital?.uuid;

                if (hospital.uuid === uuid) {

                    state.origin = hospital;

                }

            } catch {

                // Matching can still operate without a map origin.

            }

        }

    }


    // ==============================================
    // GENERAL SEARCH CONTEXT
    // ==============================================

    async function initializeGeneralContext() {

        if (user.role === "ADMIN") {

            byId("matchingHospitalSection").hidden = false;

            hospitalInput.required = true;

            state.hospitals = await getVerifiedHospitals();

            for (const hospital of state.hospitals) {

                hospitalInput.append(

                    new Option(hospital.name, hospital.uuid)

                );

            }

            hospitalInput.addEventListener("change", () => {

                state.origin = state.hospitals.find(

                    hospital => hospital.uuid === hospitalInput.value

                ) ?? null;

                updateMap();

            });

            return;

        }

        const endpoint = user.role === "Hospital"

            ? "blood/hospitals/me/"

            : "blood/blood-banks/me/";

        const response = await apiRequest(endpoint);

        state.origin = response.hospital ??

            response.blood_bank ??

            response.profile ??

            response;

    }


    // ==============================================
    // SEARCH EVENTS
    // ==============================================

    radiusInput.addEventListener("input", () => {

        byId("matchingRadiusValue").textContent =

            `${radiusInput.value} km`;

        updateMap();

    });


    form.addEventListener("submit", async event => {

        event.preventDefault();

        if (state.busy || !form.reportValidity()) {

            return;

        }

        clearMessage(message);

        let filters;

        try {

            filters = readFilters();

        } catch (error) {

            showMessage(message, error.message);

            return;

        }

        state.busy = true;

        clearResults();

        resetButton.disabled = true;

        const fields = Array.from(

            form.querySelectorAll("input, select")

        );

        const previousStates = fields.map(

            field => field.disabled

        );

        fields.forEach(field => {

            field.disabled = true;

        });

        setLoading(

            searchButton,

            true,

            "Searching..."

        );

        byId("matchingLoading").hidden = false;

        try {

            if (requestMode) {

                const response = await prioritizeDonors(

                    requestUuid,

                    filters,

                    aiInput.checked

                );

                renderPlan(extractAIPlan(response));

            } else {

                const response = await searchDonors(filters);

                renderSource("matching", false);

                renderDonors(extractMatchingDonors(response));

            }

            updateMap();

        } catch (error) {

            showMessage(message, error.message);

            renderEmpty("Matching could not be completed.");

        } finally {

            state.busy = false;

            byId("matchingLoading").hidden = true;

            resetButton.disabled = false;

            fields.forEach((field, index) => {

                field.disabled = previousStates[index];

            });

            setLoading(searchButton, false);

        }

    });


    resetButton.addEventListener("click", () => {

        if (state.busy) {

            return;

        }

        form.reset();

        if (requestMode) {

            groupInput.value = state.request.blood_group;

        }

        if (user.role === "ADMIN" && !requestMode) {

            state.origin = null;

        }

        byId("matchingRadiusValue").textContent = "10 km";

        clearMessage(message);

        clearResults();

        renderEmpty("Choose your preferences to begin.");

        updateMap();

    });


    // ==============================================
    // INITIALIZATION
    // ==============================================

    try {

        if (requestMode) {

            await initializeRequestContext();

        } else {

            await initializeGeneralContext();

        }

        updateMap();

        searchButton.disabled = false;

        resetButton.disabled = false;

    } catch (error) {

        showMessage(message, error.message);

        renderEmpty("Matching could not be initialized.");

    }

}
