import {
    getCurrentUser
} from "../auth.js";

import * as API from "./administration-api.js";

import {

    $,
    element,
    setText,
    show,
    button,
    badge,
    fillSelect,
    formatDate,
    withButton,
    reportStatusBadge

} from "./communications-ui.js";

import {

    renderCharts,
    destroyCharts

} from "./administration-charts.js";

import {

    startNotificationCounter

} from "./notification-counter.js";


const ROLES = [

    "Donor",
    "Requester",
    "Hospital",
    "Blood Bank",
    "ADMIN"

];


const REPORT_STATUSES = [

    "Pending",
    "Under Review",
    "Resolved",
    "Rejected"

];


const SECTIONS = {

    overview: "adminOverview",

    users: "adminUsers",

    reports: "adminReports",

    audit: "adminAudit"

};


let currentUser = null;

let currentSection = "overview";

let currentPage = 1;

let loadVersion = 0;

let detailVersion = 0;

let pendingAction = null;

let detailModal;

let confirmModal;


// Shared interface functions

function notify(text, type = "danger") {

    const node = $("adminMessage");

    node.className = `alert alert-${type}`;

    node.textContent = text;

    node.hidden = false;
}


function clearMessage() {

    show("adminMessage", false);
}


function errorMessage(error) {

    notify(
        error?.message ||
        "Unable to complete administrative operation."
    );
}


function isProtected(user) {

    return (

        user.role === "ADMIN" ||

        user.is_staff === true ||

        user.is_superuser === true ||

        Number(user.id) === Number(currentUser?.id)

    );
}


function denyAccess() {

    loadVersion++;

    detailVersion++;

    destroyCharts();

    show("adminWorkspace", false);

    show("adminAccessDenied");

    show("adminLoading", false);
}


function clearRecords() {

    [

        "adminUserRecords",

        "adminReportRecords",

        "adminAuditRecords",

        "adminPagination"

    ].forEach(id => {

        $(id).replaceChildren();

    });

    show("adminEmpty", false);
}


function pagination(data) {

    const previous = button(

        "Previous",

        "btn btn-outline-secondary btn-sm",

        () => loadSection(currentPage - 1)

    );

    const next = button(

        "Next",

        "btn btn-outline-secondary btn-sm",

        () => loadSection(currentPage + 1)

    );

    previous.disabled = !data.previous;

    next.disabled = !data.next;

    $("adminPagination").replaceChildren(

        previous,

        element("span", `Page ${currentPage}`),

        next

    );
}


function tableCell(row, value) {

    const cell = document.createElement("td");

    if (value instanceof Node) {

        cell.append(value);

    } else {

        cell.textContent = String(value ?? "—");

    }

    row.append(cell);

    return cell;
}


function detailFields(fields) {

    const list = element(
        "dl",
        "",
        "row admin-detail-fields"
    );

    fields.forEach(([label, value]) => {

        list.append(

            element(
                "dt",
                label,
                "col-sm-5"
            ),

            element(
                "dd",
                value ?? "—",
                "col-sm-7"
            )

        );

    });

    return list;
}


function showDetails(title, fields, actions = []) {

    setText("adminDetailTitle", title);

    $("adminDetailBody").replaceChildren(

        detailFields(fields)

    );

    const close = button(

        "Close",

        "btn btn-secondary",

        () => detailModal.hide()

    );

    $("adminDetailActions").replaceChildren(

        ...actions,

        close

    );

    detailModal.show();
}


// Analytics

function analyticsFilters() {

    const start = $("analyticsStart").value;

    const end = $("analyticsEnd").value;

    if (start && end && start > end) {

        throw new Error(

            "Start date must not be after end date."

        );

    }

    return {

        start_date: start,

        end_date: end,

        blood_group: $("analyticsGroup").value,

        role: $("analyticsRole").value,

        city: $("analyticsCity").value.trim(),

        district: $("analyticsDistrict").value.trim(),

        months: $("analyticsMonths").value

    };
}


function renderStatistics(data) {

    const statistics = [

        [
            "Registered users",
            data.users?.total_users,
            "bi-people"
        ],

        [
            "Verified donors",
            data.donors?.verified_donors,
            "bi-person-check"
        ],

        [
            "Available donors",
            data.donors?.available_donors,
            "bi-droplet"
        ],

        [
            "Blood requests",
            data.blood_requests?.total_requests,
            "bi-clipboard-pulse"
        ],

        [
            "Emergency requests",
            data.blood_requests?.emergency_requests,
            "bi-exclamation-triangle"
        ],

        [
            "Completed donations",
            data.donations?.completed_donations,
            "bi-heart-pulse"
        ],

        [
            "Verified fulfilled units",
            data.donations?.verified_fulfilled_units,
            "bi-check-circle"
        ],

        [
            "Pending reports",
            data.reports?.pending_reports,
            "bi-flag"
        ]

    ];

    const container = $("adminStatistics");

    container.replaceChildren();

    statistics.forEach(([label, value, icon]) => {

        const card = element(

            "article",

            "",

            "admin-stat-card"

        );

        const symbol = document.createElement("i");

        symbol.className = `bi ${icon}`;

        symbol.setAttribute("aria-hidden", "true");

        card.append(

            symbol,

            element(
                "p",
                label,
                "text-secondary mb-1"
            ),

            element(
                "strong",
                value ?? "Unavailable",
                "admin-stat-value"
            )

        );

        container.append(card);

    });
}


// User management

function userFilters() {

    return {

        search: $("userSearch").value.trim(),

        role: $("userRole").value,

        is_verified: $("userVerified").value,

        is_active: $("userActive").value,

        page: currentPage

    };
}


function userActions(user) {

    const actions = [];

    if (isProtected(user)) {

        return actions;

    }

    actions.push(

        button(

            user.is_verified

                ? "Revoke verification"

                : "Verify account",

            "btn btn-outline-primary btn-sm",

            () => requestAction({

                kind: "verification",

                id: user.id,

                value: !user.is_verified,

                description:

                    `${user.is_verified
                        ? "Revoke verification for"
                        : "Verify"} ${user.username}?`

            })

        ),

        button(

            user.is_active

                ? "Deactivate"

                : "Activate",

            "btn btn-outline-danger btn-sm",

            () => requestAction({

                kind: "account-status",

                id: user.id,

                value: !user.is_active,

                description:

                    `${user.is_active
                        ? "Deactivate"
                        : "Activate"} ${user.username}?`

            })

        )

    );

    return actions;
}


function renderUsers(records) {

    const container = $("adminUserRecords");

    container.replaceChildren();

    records.forEach(user => {

        const row = document.createElement("tr");

        tableCell(row, user.username);

        tableCell(row, user.role);

        tableCell(

            row,

            badge(

                user.is_verified
                    ? "Verified"
                    : "Unverified",

                user.is_verified
                    ? "success"
                    : "warning"

            )

        );

        tableCell(

            row,

            badge(

                user.is_active
                    ? "Active"
                    : "Inactive",

                user.is_active
                    ? "success"
                    : "secondary"

            )

        );

        const actions = element(
            "div",
            "",
            "admin-actions"
        );

        actions.append(

            button(

                "View",

                "btn btn-outline-secondary btn-sm",

                () => openUser(user.id)

            ),

            ...userActions(user)

        );

        if (isProtected(user)) {

            actions.append(

                badge("Protected", "dark")

            );

        }

        tableCell(row, actions);

        container.append(row);

    });
}


async function openUser(id) {

    const version = ++detailVersion;

    try {

        const user = await API.getUser(id);

        if (version !== detailVersion) return;

        showDetails(

            `Account: ${user.username}`,

            [

                ["User ID", user.id],

                ["Username", user.username],

                [

                    "Full name",

                    [
                        user.first_name,
                        user.last_name
                    ].filter(Boolean).join(" ")

                ],

                ["Email", user.email],

                ["Role", user.role],

                ["Phone", user.phone],

                ["City", user.city],

                ["District", user.district],

                [
                    "Verification",
                    user.is_verified
                        ? "Verified"
                        : "Unverified"
                ],

                [
                    "Account status",
                    user.is_active
                        ? "Active"
                        : "Inactive"
                ],

                [
                    "Registered",
                    formatDate(user.created_at)
                ],

                [
                    "Account protection",
                    isProtected(user)
                        ? "Protected account"
                        : "Standard account"
                ]

            ],

            userActions(user)

        );

    } catch (error) {

        errorMessage(error);

    }
}


// Report management

function reportFilters() {

    return {

        search: $("adminReportSearch").value.trim(),

        status: $("adminReportStatus").value,

        page: currentPage

    };
}


function allowedTransitions(status) {

    const transitions = {

        "Pending": ["Under Review"],

        "Under Review": [
            "Resolved",
            "Rejected"
        ],

        "Resolved": [],

        "Rejected": []

    };

    return transitions[status] ?? [];
}


function reportActions(report) {

    return allowedTransitions(report.status).map(

        status => button(

            status,

            status === "Rejected"

                ? "btn btn-outline-danger btn-sm"

                : "btn btn-outline-primary btn-sm",

            () => requestAction({

                kind: "report-review",

                id: report.uuid,

                value: status,

                description:

                    `Change "${report.title}" to ${status}?`

            })

        )

    );
}


function renderReports(records) {

    const container = $("adminReportRecords");

    container.replaceChildren();

    records.forEach(report => {

        const card = element(

            "article",

            "",

            "admin-record"

        );

        const heading = element(
            "div",
            "",
            "admin-record-heading"
        );

        heading.append(

            element(
                "h3",
                report.title,
                "h6 mb-0"
            ),

            reportStatusBadge(report.status)

        );

        const actions = element(
            "div",
            "",
            "admin-actions"
        );

        actions.append(

            button(

                "View details",

                "btn btn-outline-secondary btn-sm",

                () => openReport(report.uuid)

            ),

            ...reportActions(report)

        );

        card.append(

            heading,

            element(

                "p",

                String(
                    report.description || ""
                ).slice(0, 180),

                "mt-3"

            ),

            element(

                "p",

                `Submitted: ${
                    formatDate(report.created_at)
                }`,

                "small text-secondary"

            ),

            actions

        );

        container.append(card);

    });
}


async function openReport(id) {

    const version = ++detailVersion;

    try {

        const report = await API.getAdminReport(id);

        if (version !== detailVersion) return;

        showDetails(

            report.title,

            [

                ["Report UUID", report.uuid],

                ["Description", report.description],

                ["Status", report.status],

                ["Reported by", report.reported_by_id],

                ["Reported user", report.reported_user_id],

                ["Blood request", report.request_uuid],

                ["Reviewed by", report.reviewed_by_id],

                ["Administrative remarks", report.admin_remarks],

                [
                    "Submitted",
                    formatDate(report.created_at)
                ],

                [
                    "Reviewed",
                    formatDate(report.reviewed_at)
                ]

            ],

            reportActions(report)

        );

    } catch (error) {

        errorMessage(error);

    }
}


// Audit logs

function auditFilters() {

    return {

        action: $("auditAction").value,

        page: currentPage

    };
}


function renderAuditLogs(records) {

    const container = $("adminAuditRecords");

    container.replaceChildren();

    records.forEach(record => {

        const row = document.createElement("tr");

        tableCell(row, record.action);

        tableCell(

            row,

            `${record.target_type ?? ""} ${
                record.target_identifier ?? ""
            }`.trim()

        );

        tableCell(

            row,

            formatDate(record.created_at)

        );

        tableCell(

            row,

            button(

                "View audit",

                "btn btn-outline-secondary btn-sm",

                () => openAudit(record.uuid)

            )

        );

        container.append(row);

    });
}


function formatAuditValue(value) {

    if (value === null || value === undefined) {

        return "—";

    }

    if (typeof value === "object") {

        return JSON.stringify(value, null, 2);

    }

    return String(value);
}


async function openAudit(id) {

    const version = ++detailVersion;

    try {

        const record = await API.getAuditLog(id);

        if (version !== detailVersion) return;

        showDetails(

            "Administrative audit details",

            [

                ["Audit UUID", record.uuid],

                ["Action", record.action],

                [

                    "Administrator",

                    record.actor?.username ??

                    record.actor_username ??

                    record.actor_id ??

                    record.actor

                ],

                ["Target type", record.target_type],

                ["Target identifier", record.target_identifier],

                [

                    "Previous value",

                    formatAuditValue(
                        record.previous_value
                    )

                ],

                [

                    "New value",

                    formatAuditValue(
                        record.new_value
                    )

                ],

                [
                    "Recorded",
                    formatDate(record.created_at)
                ]

            ]

        );

    } catch (error) {

        errorMessage(error);

    }
}


// Administrative confirmation

function requestAction(action) {

    pendingAction = action;

    $("adminActionForm").reset();

    show("adminActionError", false);

    setText(

        "adminConfirmDescription",

        action.description

    );

    const reportReview =

        action.kind === "report-review";

    show(

        "adminRemarksFields",

        reportReview

    );

    $("adminRemarks").required = reportReview;

    const detail = $("adminDetailModal");

    if (detail.classList.contains("show")) {

        detail.addEventListener(

            "hidden.bs.modal",

            () => confirmModal.show(),

            { once: true }

        );

        detailModal.hide();

    } else {

        confirmModal.show();

    }
}


async function executeAction(event) {

    event.preventDefault();

    if (!pendingAction) return;

    show("adminActionError", false);

    const action = { ...pendingAction };

    try {

        await withButton(

            $("adminConfirmAction"),

            async () => {

                if (!$("adminActionConfirmation").checked) {

                    throw new Error(

                        "Administrative confirmation is required."

                    );

                }

                if (action.kind === "verification") {

                    await API.verifyUser(

                        action.id,

                        action.value

                    );

                } else if (
                    action.kind === "account-status"
                ) {

                    await API.updateUserStatus(

                        action.id,

                        action.value

                    );

                } else if (
                    action.kind === "report-review"
                ) {

                    const remarks =

                        $("adminRemarks").value.trim();

                    if (

                        remarks.length < 5 ||

                        remarks.length > 1000

                    ) {

                        throw new Error(

                            "Remarks must contain 5 to 1000 characters."

                        );

                    }

                    await API.reviewReport(

                        action.id,

                        action.value,

                        remarks

                    );

                } else {

                    throw new Error(

                        "Unsupported administrative action."

                    );

                }

                pendingAction = null;

                confirmModal.hide();

                notify(

                    "Administrative action completed successfully.",

                    "success"

                );

                await loadSection(currentPage);

            }

        );

    } catch (error) {

        setText(

            "adminActionError",

            error?.message ||

            "Administrative action failed."

        );

        show("adminActionError");

    }
}


// Section navigation and data loading

async function loadSection(page = 1) {

    currentPage = Math.max(1, page);

    const version = ++loadVersion;

    const section = currentSection;

    clearRecords();

    show("adminSectionLoading");

    if (section === "overview") {

        destroyCharts();

        $("adminStatistics").replaceChildren();

        $("adminCharts").replaceChildren();

        setText("analyticsGeneratedAt", "");

    }

    try {

        if (section === "overview") {

            const data = await API.getDashboard(

                analyticsFilters()

            );

            if (version !== loadVersion) return;

            renderStatistics(data);

            renderCharts(

                $("adminCharts"),

                data

            );

            setText(

                "analyticsGeneratedAt",

                data.generated_at

                    ? `Generated: ${
                        formatDate(data.generated_at)
                    }`

                    : ""

            );

            return;

        }

        let data;

        if (section === "users") {

            data = await API.listUsers(userFilters());

        } else if (section === "reports") {

            data = await API.listAdminReports(

                reportFilters()

            );

        } else {

            data = await API.listAuditLogs(

                auditFilters()

            );

        }

        if (version !== loadVersion) return;

        if (section === "users") {

            renderUsers(data.results);

        } else if (section === "reports") {

            renderReports(data.results);

        } else {

            renderAuditLogs(data.results);

        }

        show(

            "adminEmpty",

            data.results.length === 0

        );

        pagination(data);

    } catch (error) {

        if (version === loadVersion) {

            errorMessage(error);

        }

    } finally {

        if (version === loadVersion) {

            show("adminSectionLoading", false);

        }

    }
}


function navigate(section, updateURL = true) {

    if (!Object.hasOwn(SECTIONS, section)) {

        section = "overview";

    }

    currentSection = section;

    detailVersion++;

    clearMessage();

    destroyCharts();

    Object.entries(SECTIONS).forEach(

        ([key, id]) => show(id, key === section)

    );

    document.querySelectorAll(

        "[data-admin-section]"

    ).forEach(node => {

        const selected =

            node.dataset.adminSection === section;

        node.classList.toggle("active", selected);

        if (selected) {

            node.setAttribute("aria-current", "page");

        } else {

            node.removeAttribute("aria-current");

        }

    });

    if (updateURL) {

        const url = new URL(window.location.href);

        url.searchParams.set("section", section);

        window.history.replaceState({}, "", url);

    }

    loadSection(1);
}


function bindEvents() {

    document.querySelectorAll(

        "[data-admin-section]"

    ).forEach(node => {

        node.addEventListener(

            "click",

            () => navigate(node.dataset.adminSection)

        );

    });

    [

        "analyticsFilters",

        "userFilters",

        "adminReportFilters",

        "auditFilters"

    ].forEach(id => {

        $(id).addEventListener(

            "submit",

            event => {

                event.preventDefault();

                clearMessage();

                loadSection(1);

            }

        );

    });

    $("analyticsFilters").addEventListener(

        "reset",

        () => {

            window.setTimeout(

                () => loadSection(1),

                0

            );

        }

    );

    $("adminActionForm").addEventListener(

        "submit",

        executeAction

    );

    window.addEventListener(

        "pagehide",

        destroyCharts

    );
}


// Initialization

async function initialize() {

    try {

        currentUser = await getCurrentUser();

        if (!currentUser) {

            window.location.replace("/login/");

            return;

        }

        if (

            currentUser.role !== "ADMIN" ||

            currentUser.is_active === false ||

            currentUser.is_staff === false

        ) {

            denyAccess();

            return;

        }

        // Server-side authorization probe.
        // The normal profile serializer may omit is_staff.

        await API.listUsers({ page: 1 });

        detailModal =

            bootstrap.Modal.getOrCreateInstance(

                $("adminDetailModal")

            );

        confirmModal =

            bootstrap.Modal.getOrCreateInstance(

                $("adminConfirmModal")

            );

        fillSelect(

            "analyticsRole",

            ROLES,

            "All roles"

        );

        fillSelect(

            "userRole",

            ROLES,

            "All roles"

        );

        fillSelect(

            "adminReportStatus",

            REPORT_STATUSES,

            "All statuses"

        );

        bindEvents();

        show("adminWorkspace");

        startNotificationCounter();

        const section = new URLSearchParams(

            window.location.search

        ).get("section");

        navigate(section || "overview", false);

    } catch (error) {

        denyAccess();

        errorMessage(error);

    } finally {

        show("adminLoading", false);

    }
}


initialize();