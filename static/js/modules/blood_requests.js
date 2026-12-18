"use strict";

import {
    showMessage,
    clearMessage,
    setLoading
} from "../ui.js";

import {
    extractItems,
    extractRequest,
    listRequests,
    getRequest,
    createRequest,
    updateRequest,
    deleteRequest,
    updateRequestStatus,
    respondToRequest,
    getRequestResponses,
    getRequestTracking,
    getVerifiedHospitals,
    loadAllPages
} from "./request_service.js";


// ==================================================
// CONSTANTS
// ==================================================

const BLOOD_GROUPS = [
    "A+", "A-",
    "B+", "B-",
    "AB+", "AB-",
    "O+", "O-"
];

const COMPONENTS = [
    "Whole Blood",
    "Red Cells",
    "Plasma",
    "Platelets"
];

const URGENCY_LEVELS = [
    "Normal",
    "Urgent",
    "Emergency"
];

const STATUS_TRANSITIONS = {

    "Pending": [
        "Accepted",
        "Cancelled",
        "Expired"
    ],

    "Accepted": [
        "In Progress",
        "Cancelled"
    ],

    "In Progress": [
        "Cancelled"
    ],

    "Completed": [],

    "Cancelled": [],

    "Expired": []

};


// ==================================================
// DOM HELPERS
// ==================================================

function byId(id) {
    return document.getElementById(id);
}


function element(tag, className = "", text = "") {

    const node = document.createElement(tag);

    if (className) {
        node.className = className;
    }

    node.textContent = String(text ?? "");

    return node;
}


function createButton(label, className, handler) {

    const button = element(
        "button",
        className,
        label
    );

    button.type = "button";

    button.addEventListener("click", handler);

    return button;
}


function formatDate(value) {

    if (!value) {
        return "Not available";
    }

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) {
        return "Invalid date";
    }

    return date.toLocaleString("en-IN", {

        day: "numeric",
        month: "short",
        year: "numeric",
        hour: "numeric",
        minute: "2-digit"

    });
}


function localDateTime(value) {

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) {
        return "";
    }

    const pad = number =>
        String(number).padStart(2, "0");

    return [

        date.getFullYear(),
        pad(date.getMonth() + 1),
        pad(date.getDate())

    ].join("-") +

    "T" +

    [

        pad(date.getHours()),
        pad(date.getMinutes())

    ].join(":");
}


function hospitalName(item) {

    return item.hospital_name ??
        item.hospital?.name ??
        "Hospital";
}


function hospitalUuid(item) {

    return typeof item.hospital === "string"

        ? item.hospital

        : item.hospital?.uuid ??
          item.hospital_uuid ??
          "";
}


function createBadge(value) {

    const badge = element(
        "span",
        "request-badge",
        value || "Unknown"
    );

    const allowed = [
        ...URGENCY_LEVELS,
        ...Object.keys(STATUS_TRANSITIONS)
    ];

    if (allowed.includes(value)) {

        badge.classList.add(
            value.toLowerCase().replaceAll(" ", "-")
        );

    }

    return badge;
}


function renderEmpty(container, message) {

    const empty = element(
        "div",
        "request-empty"
    );

    const icon = element(
        "i",
        "bi bi-inbox"
    );

    icon.setAttribute("aria-hidden", "true");

    empty.append(
        icon,
        element("p", "mb-0", message)
    );

    container.replaceChildren(empty);
}


// ==================================================
// ROLE PERMISSIONS
// ==================================================

export function canCreateRequest(user) {

    if (user.role === "Requester") {
        return true;
    }

    return [
        "Hospital",
        "Blood Bank"
    ].includes(user.role) &&

        user.is_verified === true;
}


function isOwner(user, item) {

    const owner = item.requested_by;

    if (typeof owner === "object" && owner !== null) {

        return String(owner.id) === String(user.id) ||

            owner.username === user.username;

    }

    return owner === user.username ||

        String(owner) === String(user.id);
}


function canEditRequest(user, item) {

    return canCreateRequest(user) &&

        isOwner(user, item) &&

        item.status === "Pending" &&

        item.active_status !== false;
}


function canManageStatus(user, item, ownHospitalUuid) {

    if (item.active_status === false) {
        return false;
    }

    if (user.role === "ADMIN") {
        return true;
    }

    if (isOwner(user, item) && canCreateRequest(user)) {
        return true;
    }

    return user.role === "Hospital" &&

        user.is_verified === true &&

        Boolean(ownHospitalUuid) &&

        hospitalUuid(item) === ownHospitalUuid;
}


function canRespond(user, item) {

    return user.role === "Donor" &&

        user.is_verified === true &&

        ["Pending", "Accepted"].includes(item.status) &&

        new Date(item.required_date).getTime() > Date.now();
}


// ==================================================
// FORM VALIDATION
// ==================================================

export function validateRequestPayload(payload) {

    if (!payload.hospital) {
        throw new Error("Select a verified hospital.");
    }

    if (!payload.patient_name?.trim()) {
        throw new Error("Patient name is required.");
    }

    if (payload.patient_name.length > 150) {
        throw new Error("Patient name is too long.");
    }

    if (!BLOOD_GROUPS.includes(payload.blood_group)) {
        throw new Error("Select a valid blood group.");
    }

    if (!COMPONENTS.includes(payload.blood_component)) {
        throw new Error("Select a valid blood component.");
    }

    if (!URGENCY_LEVELS.includes(payload.urgency)) {
        throw new Error("Select a valid urgency level.");
    }

    if (
        !Number.isSafeInteger(payload.units_required) ||
        payload.units_required < 1
    ) {
        throw new Error("Units must be a positive whole number.");
    }

    if (
        !/^\+?[0-9]{7,14}$/.test(payload.contact_number) ||
        payload.contact_number.length > 15
    ) {
        throw new Error("Enter a valid contact number.");
    }

    const requiredDate = new Date(payload.required_date);

    if (
        Number.isNaN(requiredDate.getTime()) ||
        requiredDate.getTime() <= Date.now()
    ) {
        throw new Error("Required date must be in the future.");
    }

    return payload;
}


function readFormPayload(form) {

    const data = new FormData(form);

    const date = new Date(data.get("required_date"));

    if (Number.isNaN(date.getTime())) {
        throw new Error("Enter a valid required date.");
    }

    return validateRequestPayload({

        hospital: byId("requestHospital").value,

        patient_name: String(
            data.get("patient_name")
        ).trim(),

        contact_number: String(
            data.get("contact_number")
        ).trim(),

        blood_group: data.get("blood_group"),

        blood_component: data.get("blood_component"),

        units_required: Number(
            data.get("units_required")
        ),

        urgency: data.get("urgency"),

        required_date: date.toISOString(),

        description: String(
            data.get("description") || ""
        ).trim()

    });
}


// ==================================================
// PHASE 16H - DONATION AND FULFILLMENT NAVIGATION
// ==================================================

function appendDonationLinks(container, request, user) {

    const validUUID =
        /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

    if (!validUUID.test(request.uuid || "")) {
        return;
    }

    const institution =

        ["Hospital", "Blood Bank"].includes(user.role) &&

        user.is_verified === true;

    const schedulable =

        ["Accepted", "In Progress"].includes(request.status) &&

        request.active_status !== false;

    if (institution && schedulable) {

        const schedule = document.createElement("a");

        schedule.className =
            "btn btn-outline-danger btn-sm";

        schedule.textContent = "Schedule Donation";

        schedule.href =
            `/donations/?request=${encodeURIComponent(request.uuid)}`;

        container.append(schedule);

    }

    const fulfillment = document.createElement("a");

    fulfillment.className =
        "btn btn-outline-primary btn-sm";

    fulfillment.textContent = "View Fulfillment";

    fulfillment.href =
        `/requests/${request.uuid}/fulfillment/`;

    container.append(fulfillment);
}


// ==================================================
// PHASE 16I - REPORT BLOOD REQUEST ISSUE
// ==================================================

function appendReportLink(container, request, user) {

    const allowedRoles = [
        "Donor",
        "Requester",
        "Hospital",
        "Blood Bank"
    ];

    const uuidPattern =
        /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

    if (
        !allowedRoles.includes(user?.role) ||
        !uuidPattern.test(request?.uuid || "")
    ) {
        return;
    }

    const link = document.createElement("a");

    link.className =
        "btn btn-outline-secondary btn-sm";

    link.textContent = "Report an issue";

    link.href =
        `/reports/?request=${
            encodeURIComponent(request.uuid)
        }`;

    container.append(link);
}


// ==================================================
// MAIN INITIALIZATION
// ==================================================

export async function initializeBloodRequests(user) {

    const form = byId("bloodRequestForm");

    const filterForm = byId("requestFilterForm");

    const message = byId("requestMessage");

    const formMessage = byId("requestFormMessage");

    const detailMessage = byId("detailMessage");

    const formModalElement = byId("requestFormModal");

    const detailModalElement = byId("requestDetailModal");

    const formModal = bootstrap.Modal.getOrCreateInstance(
        formModalElement
    );

    const detailModal = bootstrap.Modal.getOrCreateInstance(
        detailModalElement
    );

    const state = {

        page: 1,

        filters: {},

        own: false,

        selected: null,

        editing: null,

        listSequence: 0,

        detailSequence: 0,

        ownHospitalUuid: null,

        hospitalCache: null,

        mutating: false

    };

    const createAllowed = canCreateRequest(user);

    byId("newRequestButton").hidden = !createAllowed;

    byId("myRequestsButton").hidden = ![
        "Requester",
        "Hospital",
        "Blood Bank"
    ].includes(user.role);

    byId("requestVerificationNotice").hidden =

        user.is_verified ||

        !["Donor", "Hospital", "Blood Bank"].includes(user.role);


    // ==============================================
    // REQUEST CARDS
    // ==============================================

    function renderCard(item) {

        const card = element(
            "article",
            "blood-request-card"
        );

        card.dataset.requestUuid = item.uuid;

        const header = element(
            "div",
            "request-card-header"
        );

        const group = element(
            "div",
            "request-group",
            item.blood_group
        );

        const information = element(
            "div",
            "flex-grow-1"
        );

        information.append(

            element(
                "h3",
                "request-hospital",
                hospitalName(item)
            ),

            element(
                "p",
                "request-meta mb-2",
                `${item.blood_component} · ${item.units_required} unit(s)`
            ),

            createBadge(item.urgency)

        );

        header.append(group, information);

        const body = element(
            "div",
            "request-card-body"
        );

        body.append(

            element(
                "div",
                "",
                `Required: ${formatDate(item.required_date)}`
            )

        );

        const location = [

            item.city,

            item.district

        ].filter(Boolean).join(", ");

        if (location) {

            body.append(

                element(
                    "div",
                    "request-meta",
                    location
                )

            );

        }

        const footer = element(
            "div",
            "request-card-footer"
        );

        footer.append(

            createBadge(item.status),

            createButton(

                "View Details",

                "btn btn-sm btn-outline-danger",

                () => openDetails(item.uuid)

            )

        );

        card.append(header, body, footer);

        return card;
    }


    // ==============================================
    // LIST LOADING AND PAGINATION
    // ==============================================

    async function loadRequests() {

        const sequence = ++state.listSequence;

        const container = byId("requestList");

        clearMessage(message);

        byId("requestListLoading").hidden = false;

        byId("requestPagination").hidden = true;

        byId("requestCount").textContent = "";

        container.replaceChildren();

        try {

            const response = await listRequests(

                state.filters,

                state.page,

                state.own

            );

            if (sequence !== state.listSequence) {
                return;
            }

            const items = extractItems(response);

            const count = response.count ?? items.length;

            byId("requestCount").textContent =
                `${count} request record(s)`;

            if (!items.length) {

                renderEmpty(
                    container,
                    "No blood requests match your selection."
                );

            } else {

                container.append(
                    ...items.map(renderCard)
                );

            }

            byId("previousPage").disabled =
                !response.previous;

            byId("nextPage").disabled =
                !response.next;

            byId("pageInformation").textContent =
                `Page ${state.page}`;

            byId("requestPagination").hidden =
                !response.next && !response.previous;

        } catch (error) {

            if (sequence !== state.listSequence) {
                return;
            }

            if (error.status === 404 && state.page > 1) {

                state.page = 1;

                return loadRequests();

            }

            showMessage(message, error.message);

            renderEmpty(
                container,
                "Blood requests could not be loaded."
            );

        } finally {

            if (sequence === state.listSequence) {

                byId("requestListLoading").hidden = true;

            }

        }

    }


    // ==============================================
    // FILTERS
    // ==============================================

    filterForm.addEventListener("submit", event => {

        event.preventDefault();

        state.filters = Object.fromEntries(
            new FormData(filterForm)
        );

        state.page = 1;

        loadRequests();

    });


    byId("resetFilters").addEventListener("click", () => {

        filterForm.reset();

        state.filters = {};

        state.page = 1;

        loadRequests();

    });


    // ==============================================
    // MY REQUESTS
    // ==============================================

    byId("myRequestsButton").addEventListener("click", () => {

        state.own = !state.own;

        state.page = 1;

        // Own-request endpoint may not support all list filters.

        filterForm.reset();

        state.filters = {};

        for (const field of filterForm.querySelectorAll(
            "input, select"
        )) {

            field.disabled = state.own;

        }

        byId("applyFilters").disabled = state.own;

        byId("resetFilters").disabled = state.own;

        byId("myRequestsButton").textContent = state.own

            ? "Show Accessible Requests"

            : "My Requests";

        byId("myRequestsButton").setAttribute(

            "aria-pressed",

            String(state.own)

        );

        loadRequests();

    });


    // ==============================================
    // PAGINATION EVENTS
    // ==============================================

    byId("previousPage").addEventListener("click", () => {

        if (state.page > 1) {

            state.page -= 1;

            loadRequests();

        }

    });


    byId("nextPage").addEventListener("click", () => {

        state.page += 1;

        loadRequests();

    });


    // ==============================================
    // CREATE AND EDIT FORMS
    // ==============================================

    async function populateHospitals(item = null) {

        const select = byId("requestHospital");

        select.replaceChildren();

        select.append(
            new Option("Select a hospital", "")
        );

        if (!state.hospitalCache) {

            state.hospitalCache = await getVerifiedHospitals();

        }

        for (const hospital of state.hospitalCache) {

            const city = hospital.user?.city ??
                hospital.city ??
                "";

            const label = city

                ? `${hospital.name} — ${city}`

                : hospital.name;

            select.append(
                new Option(label, hospital.uuid)
            );

        }

        if (item) {

            const uuid = hospitalUuid(item);

            if (
                uuid &&
                !Array.from(select.options).some(
                    option => option.value === uuid
                )
            ) {

                select.append(
                    new Option(hospitalName(item), uuid)
                );

            }

            select.value = uuid;

        }

        select.disabled = Boolean(item);
    }


    async function openForm(item = null) {

        if (!createAllowed || state.mutating) {
            return;
        }

        if (item && !canEditRequest(user, item)) {
            return;
        }

        state.editing = item;

        form.reset();

        clearMessage(formMessage);

        byId("requestFormTitle").textContent = item

            ? "Edit Blood Request"

            : "Create Blood Request";

        const saveButton = byId("saveRequestButton");

        saveButton.textContent = item

            ? "Save Changes"

            : "Create Request";

        byId("requestRequiredDate").min = localDateTime(
            Date.now() + 60000
        );

        saveButton.disabled = true;

        formModal.show();

        try {

            await populateHospitals(item);

            if (item) {

                for (const name of [

                    "patient_name",

                    "contact_number",

                    "blood_group",

                    "blood_component",

                    "units_required",

                    "urgency",

                    "description"

                ]) {

                    form.elements[name].value =
                        item[name] ?? "";

                }

                form.elements.required_date.value =
                    localDateTime(item.required_date);

            }

            saveButton.disabled = false;

        } catch (error) {

            showMessage(formMessage, error.message);

        }

    }


    byId("newRequestButton").addEventListener("click", () => {

        openForm();

    });


    // ==============================================
    // CREATE AND UPDATE REQUEST SUBMISSION
    // ==============================================

    form.addEventListener("submit", async event => {

        event.preventDefault();

        if (state.mutating || !form.reportValidity()) {
            return;
        }

        clearMessage(formMessage);

        const button = byId("saveRequestButton");

        let payload;

        try {

            payload = readFormPayload(form);

        } catch (error) {

            showMessage(formMessage, error.message);

            return;

        }

        const editing = state.editing;

        if (editing) {

            // The existing hospital cannot be changed.

            delete payload.hospital;

        }

        state.mutating = true;

        setLoading(button, true, "Saving...");

        try {

            if (editing) {

                await updateRequest(editing.uuid, payload);

            } else {

                await createRequest(payload);

            }

            formModal.hide();

            state.page = 1;

            await loadRequests();

            showMessage(

                message,

                editing

                    ? "Blood request updated successfully."

                    : "Blood request created successfully.",

                "success"

            );

        } catch (error) {

            showMessage(formMessage, error.message);

        } finally {

            state.mutating = false;

            setLoading(button, false);

        }

    });


    // ==============================================
    // REQUEST DETAIL RENDERING
    // ==============================================

    function renderDetails(item) {

        const grid = element(
            "div",
            "request-detail-grid"
        );

        const fields = [

            ["Hospital", hospitalName(item)],

            ["Blood Group", item.blood_group],

            ["Component", item.blood_component],

            ["Units Required", item.units_required],

            ["Urgency", item.urgency],

            ["Status", item.status],

            ["Required Date", formatDate(item.required_date)]

        ];

        // Never render private patient information for donors.

        if (user.role !== "Donor") {

            for (const [label, key] of [

                ["Patient Name", "patient_name"],

                ["Contact Number", "contact_number"],

                ["Description", "description"]

            ]) {

                if (item[key] !== undefined && item[key] !== null) {

                    fields.push([label, item[key]]);

                }

            }

        }

        for (const [label, value] of fields) {

            const field = element(
                "div",
                "request-detail-field"
            );

            field.append(

                element("small", "", label),

                element("strong", "", value ?? "Not available")

            );

            grid.append(field);

        }

        byId("requestDetailContent").replaceChildren(grid);

    }


    // ==============================================
    // DONOR RESPONSE LIST
    // ==============================================

    function renderResponses(items) {

        const container = byId("requestResponses");

        container.replaceChildren();

        if (!items.length) {

            renderEmpty(container, "No donor responses yet.");

            return;

        }

        for (const item of items) {

            const row = element(
                "article",
                "request-response-item"
            );

            row.append(

                element(

                    "strong",

                    "d-block mb-1",

                    `${item.blood_group || "Donor"} · ${item.city || "Location unavailable"}`

                ),

                createBadge(item.status),

                element(

                    "p",

                    "small mt-2 mb-1",

                    item.message || ""

                ),

                element(

                    "small",

                    "text-secondary",

                    formatDate(item.responded_at ?? item.created_at)

                )

            );

            container.append(row);

        }

    }


    // ==============================================
    // TRACKING TIMELINE
    // ==============================================

    function renderTimeline(items) {

        const container = byId("requestTimeline");

        container.replaceChildren();

        if (!items.length) {

            renderEmpty(container, "No tracking records yet.");

            return;

        }

        const ordered = [...items].sort(

            (a, b) => new Date(a.created_at) - new Date(b.created_at)

        );

        for (const item of ordered) {

            const row = element(
                "article",
                "timeline-item"
            );

            const transition = item.previous_status

                ? `${item.previous_status} → ${item.new_status}`

                : item.new_status;

            row.append(

                element("strong", "d-block", transition),

                element(

                    "small",

                    "d-block mt-1",

                    formatDate(item.created_at)

                )

            );

            if (item.updated_by_role) {

                row.append(

                    element(

                        "small",

                        "d-block",

                        `Updated by: ${item.updated_by_role}`

                    )

                );

            }

            if (item.remarks && user.role !== "Donor") {

                row.append(

                    element(

                        "p",

                        "small mt-2 mb-0",

                        item.remarks

                    )

                );

            }

            container.append(row);

        }

    }


    // ==============================================
    // DETAILS AND AUTHORIZED ACTIONS
    // ==============================================

    async function openDetails(uuid) {

        const sequence = ++state.detailSequence;

        state.selected = null;

        clearMessage(detailMessage);

        byId("requestDetailContent").textContent =
            "Loading request details...";

        byId("requestDetailActions").replaceChildren();

        byId("requestTimeline").replaceChildren();

        byId("requestResponses").replaceChildren();

        byId("requestStatusSection").hidden = true;

        byId("donorResponseSection").hidden = true;

        byId("requestResponsesSection").hidden = true;

        byId("requestStatusForm").reset();

        byId("donorResponseForm").reset();

        detailModal.show();

        try {

            const item = extractRequest(
                await getRequest(uuid)
            );

            if (sequence !== state.detailSequence) {
                return;
            }

            state.selected = item;

            renderDetails(item);

            const actions = byId("requestDetailActions");

            if (canEditRequest(user, item)) {

                actions.append(

                    createButton(

                        "Edit Request",

                        "btn btn-outline-danger",

                        () => {

                            detailModalElement.addEventListener(

                                "hidden.bs.modal",

                                () => openForm(item),

                                { once: true }

                            );

                            detailModal.hide();

                        }

                    ),

                    createButton(

                        "Delete Pending Request",

                        "btn btn-outline-secondary",

                        event => removeRequest(
                            item,
                            event.currentTarget
                        )

                    )

                );

            }

            const manageable = canManageStatus(

                user,

                item,

                state.ownHospitalUuid

            );


            // ==========================================
            // PHASE 16F - SMART DONOR MATCHING
            // ==========================================

            const matchingAllowed =

                manageable &&

                user.role !== "Donor" &&

                item.active_status !== false &&

                ["Pending", "Accepted", "In Progress"].includes(
                    item.status
                ) &&

                new Date(item.required_date).getTime() > Date.now();

            if (matchingAllowed) {

                actions.append(

                    createButton(

                        "Find Matching Donors",

                        "btn btn-danger",

                        () => {

                            const params = new URLSearchParams({

                                request: item.uuid

                            });

                            window.location.assign(

                                `/donor-matching/?${params.toString()}`

                            );

                        }

                    )

                );

            }


            // ==========================================
            // PHASE 16G - BLOOD STOCK DISCOVERY
            // ==========================================

            if (

                user.role !== "Donor" &&

                item.active_status !== false &&

                ["Pending", "Accepted", "In Progress"].includes(
                    item.status
                )

            ) {

                actions.append(

                    createButton(

                        "Find Available Blood Stock",

                        "btn btn-outline-danger",

                        () => {

                            const params = new URLSearchParams({

                                blood_group: item.blood_group,

                                blood_component: item.blood_component,

                                min_units: String(item.units_required)

                            });

                            window.location.assign(

                                `/stock-search/?${params.toString()}`

                            );

                        }

                    )

                );

            }


            // ==========================================
            // PHASE 16H - DONATION AND FULFILLMENT
            // ==========================================

            appendDonationLinks(
                actions,
                item,
                user
            );


            // ==========================================
            // PHASE 16I - REPORT REQUEST ISSUE
            // ==========================================

            appendReportLink(
                actions,
                item,
                user
            );


            // ==========================================
            // REQUEST STATUS MANAGEMENT
            // ==========================================

            const transitions =
                STATUS_TRANSITIONS[item.status] || [];

            if (manageable && transitions.length) {

                const select = byId("newRequestStatus");

                select.replaceChildren(

                    new Option("Select status", "")

                );

                for (const status of transitions) {

                    select.append(
                        new Option(status, status)
                    );

                }

                byId("requestStatusSection").hidden = false;

            }

            byId("donorResponseSection").hidden =
                !canRespond(user, item);

            const jobs = [

                loadAllPages(

                    page => getRequestTracking(uuid, page)

                ).then(items => {

                    if (sequence === state.detailSequence) {

                        renderTimeline(items);

                    }

                }).catch(error => {

                    if (sequence === state.detailSequence) {

                        renderEmpty(

                            byId("requestTimeline"),

                            error.status === 403 || error.status === 404

                                ? "Tracking is not available for this account."

                                : "Tracking could not be loaded."

                        );

                    }

                })

            ];

            if (manageable) {

                byId("requestResponsesSection").hidden = false;

                jobs.push(

                    loadAllPages(

                        page => getRequestResponses(uuid, page)

                    ).then(items => {

                        if (sequence === state.detailSequence) {

                            renderResponses(items);

                        }

                    }).catch(() => {

                        if (sequence === state.detailSequence) {

                            renderEmpty(

                                byId("requestResponses"),

                                "Donor responses could not be loaded."

                            );

                        }

                    })

                );

            }

            await Promise.all(jobs);

        } catch (error) {

            if (sequence !== state.detailSequence) {
                return;
            }

            showMessage(detailMessage, error.message);

            byId("requestDetailContent").replaceChildren();

        }

    }


    // ==============================================
    // DETAIL MODAL CLEANUP
    // ==============================================

    detailModalElement.addEventListener(

        "hidden.bs.modal",

        () => {

            state.detailSequence += 1;

            state.selected = null;

            byId("requestDetailContent").replaceChildren();

            byId("requestResponses").replaceChildren();

            byId("requestTimeline").replaceChildren();

        }

    );


    // ==============================================
    // SHARED MUTATION HANDLER
    // ==============================================

    async function mutateDetails(button, operation, success) {

        if (state.mutating || !state.selected) {
            return;
        }

        const uuid = state.selected.uuid;

        const sequence = state.detailSequence;

        state.mutating = true;

        clearMessage(detailMessage);

        setLoading(button, true, "Processing...");

        try {

            await operation(uuid);

            await loadRequests();

            if (

                sequence === state.detailSequence &&

                detailModalElement.classList.contains("show")

            ) {

                await openDetails(uuid);

                showMessage(detailMessage, success, "success");

            } else {

                showMessage(message, success, "success");

            }

        } catch (error) {

            if (sequence === state.detailSequence) {

                showMessage(detailMessage, error.message);

            } else {

                showMessage(message, error.message);

            }

        } finally {

            state.mutating = false;

            setLoading(button, false);

        }

    }


    // ==============================================
    // STATUS UPDATE
    // ==============================================

    byId("requestStatusForm").addEventListener(

        "submit",

        async event => {

            event.preventDefault();

            const item = state.selected;

            if (!item || !canManageStatus(

                user,

                item,

                state.ownHospitalUuid

            )) {

                return;

            }

            const status = byId("newRequestStatus").value;

            const allowed =
                STATUS_TRANSITIONS[item.status] || [];

            if (!allowed.includes(status)) {

                showMessage(

                    detailMessage,

                    "Invalid status transition."

                );

                return;

            }

            if (

                status === "Cancelled" &&

                !window.confirm("Cancel this blood request?")

            ) {

                return;

            }

            const button = event.currentTarget.querySelector(

                'button[type="submit"]'

            );

            const remarks = byId("statusRemarks").value.trim();

            await mutateDetails(

                button,

                uuid => updateRequestStatus(uuid, {

                    status,

                    remarks

                }),

                "Request status updated successfully."

            );

        }

    );


    // ==============================================
    // DONOR ACCEPTANCE AND REJECTION
    // ==============================================

    byId("donorResponseForm").addEventListener(

        "submit",

        async event => {

            event.preventDefault();

            if (

                !state.selected ||

                !canRespond(user, state.selected)

            ) {

                return;

            }

            const status = byId("donorResponseStatus").value;

            if (!["Accepted", "Rejected"].includes(status)) {

                showMessage(

                    detailMessage,

                    "Select a valid response."

                );

                return;

            }

            const button = event.currentTarget.querySelector(

                'button[type="submit"]'

            );

            const responseMessage = byId(

                "donorResponseMessage"

            ).value.trim();

            await mutateDetails(

                button,

                uuid => respondToRequest(uuid, {

                    status,

                    message: responseMessage

                }),

                "Your response has been submitted."

            );

        }

    );


    // ==============================================
    // SOFT DELETE
    // ==============================================

    async function removeRequest(item, button) {

        if (

            state.mutating ||

            !canEditRequest(user, item)

        ) {

            return;

        }

        if (!window.confirm(

            "Remove this pending blood request?"

        )) {

            return;

        }

        state.mutating = true;

        setLoading(button, true, "Removing...");

        try {

            await deleteRequest(item.uuid);

            detailModal.hide();

            state.page = 1;

            await loadRequests();

            showMessage(

                message,

                "Blood request removed successfully.",

                "success"

            );

        } catch (error) {

            showMessage(detailMessage, error.message);

        } finally {

            state.mutating = false;

            setLoading(button, false);

        }

    }


    // ==============================================
    // HOSPITAL OWNERSHIP
    // ==============================================

    if (user.role === "Hospital" && user.is_verified) {

        try {

            const { apiRequest } = await import("../api.js");

            const response = await apiRequest(

                "blood/hospitals/me/"

            );

            const hospital = response.hospital ??

                response.profile ??

                response;

            state.ownHospitalUuid = hospital.uuid ?? null;

        } catch {

            // Fail closed for hospital-specific management controls.

            state.ownHospitalUuid = null;

        }

    }


    // ==============================================
    // INITIAL PAGE LOAD
    // ==============================================

    await loadRequests();


    // ==============================================
    // PHASE 16I - REQUEST DETAIL DEEP LINKING
    // ==============================================

    const params = new URLSearchParams(
        window.location.search
    );

    const requestedUuid = params.get("request");

    const uuidPattern =
        /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;


    // Open a linked request from a notification
    // or report detail page.

    if (requestedUuid !== null) {

        if (uuidPattern.test(requestedUuid)) {

            await openDetails(requestedUuid);

        } else {

            showMessage(

                message,

                "Invalid blood request identifier.",

                "warning"

            );

        }

    }


    // Preserve the existing request creation shortcut.

    else if (

        createAllowed &&

        params.get("action") === "create"

    ) {

        await openForm();

    }

}