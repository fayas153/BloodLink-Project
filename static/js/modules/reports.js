
import { getCurrentUser } from "../auth.js";

import {
    REPORT_STATUSES,
    isUUID,
    listReports,
    getReport,
    submitReport,
    getBloodRequest,
    getReportParticipants
} from "./communications-api.js";

import {
    $,
    element,
    setText,
    show,
    message,
    clearMessage,
    displayError,
    formatDate,
    button,
    fillSelect,
    renderPagination,
    withButton,
    reportStatusBadge
} from "./communications-ui.js";


const ALLOWED_ROLES = [
    "Donor",
    "Requester",
    "Hospital",
    "Blood Bank"
];


let currentUser = null;
let currentPage = 1;

let listVersion = 0;
let requestVersion = 0;

let loadedRequestId = null;
let participantChoices = new Set();

let formModal;
let detailModal;


function formError(error) {
    setText(
        "reportFormError",
        error.message ||
        "Unable to submit report."
    );

    show("reportFormError");
}


function renderReports(records) {
    const container = $("reportRecords");

    container.replaceChildren();

    show(
        "communicationEmpty",
        records.length === 0
    );

    records.forEach(record => {
        const card = element(
            "article",
            "",
            "report-card"
        );

        const heading = element(
            "div",
            "",
            "notification-heading"
        );

        heading.append(
            element(
                "h2",
                record.title,
                "h6 mb-0"
            ),

            reportStatusBadge(record.status)
        );

        const description = String(
            record.description || ""
        );

        const preview =
            description.length > 180
                ? description.slice(0, 180) + "…"
                : description;

        card.append(
            heading,

            element(
                "p",
                preview,
                "mt-3 mb-2"
            ),

            element(
                "p",
                `Submitted: ${
                    formatDate(record.created_at)
                }`,
                "small text-secondary"
            ),

            button(
                "View details",
                "btn btn-outline-danger btn-sm",
                () => openDetails(record.uuid)
            )
        );

        container.append(card);
    });
}


async function loadReports(page = 1) {
    currentPage = page;

    const version = ++listVersion;

    show("communicationLoading");

    $("reportRecords").replaceChildren();

    show("communicationEmpty", false);

    try {
        const data = await listReports({
            status: $("reportStatusFilter").value,
            page
        });

        if (version !== listVersion) return;

        renderReports(data.results);

        renderPagination(
            data,
            page,
            loadReports
        );

        show("communicationContent");

    } catch (error) {
        if (version === listVersion) {
            displayError(error);
        }

    } finally {
        if (version === listVersion) {
            show("communicationLoading", false);
        }
    }
}


function resetParticipants() {
    requestVersion++;

    loadedRequestId = null;

    participantChoices.clear();

    $("reportedParticipant").replaceChildren(
        new Option(
            "Report request without targeting a participant",
            ""
        )
    );

    $("reportedParticipant").disabled = true;

    setText("reportRequestInfo", "");
}


function changeReportType() {
    const linked =
        $("reportType").value === "request";

    show("reportRequestFields", linked);

    $("reportRequestUuid").required = linked;

    resetParticipants();
}


function openForm(requestId = "") {
    $("reportForm").reset();

    setText(
        "reportCharacterCount",
        "0 / 2000 characters"
    );

    show("reportFormError", false);

    $("reportType").value =
        requestId ? "request" : "general";

    changeReportType();

    $("reportRequestUuid").value = requestId;

    formModal.show();

    if (requestId) {
        loadParticipants();
    }
}


async function loadParticipants() {
    resetParticipants();

    const version = requestVersion;

    show("reportFormError", false);

    try {
        await withButton(
            $("validateReportRequest"),
            async () => {
                const id =
                    $("reportRequestUuid")
                        .value.trim();

                if (!isUUID(id)) {
                    throw new Error(
                        "Enter a valid blood request UUID."
                    );
                }

                const [request, participants] =
                    await Promise.all([
                        getBloodRequest(id),
                        getReportParticipants(id)
                    ]);

                if (version !== requestVersion) {
                    return;
                }

                loadedRequestId = id;

                setText(
                    "reportRequestInfo",
                    [
                        request.blood_group,
                        request.blood_component,
                        request.status
                    ].filter(Boolean).join(" · ")
                );

                participants.forEach(participant => {
                    const id = Number(participant.id);

                    if (
                        !Number.isSafeInteger(id) ||
                        id < 1 ||
                        id === Number(currentUser.id) ||
                        participant.role === "ADMIN"
                    ) {
                        return;
                    }

                    participantChoices.add(id);

                    $("reportedParticipant").add(
                        new Option(
                            participant.label ||
                            `${participant.role} participant`,
                            String(id)
                        )
                    );
                });

                $("reportedParticipant").disabled =
                    participantChoices.size === 0;
            }
        );

    } catch (error) {
        if (version === requestVersion) {
            formError(error);
        }
    }
}


function validateReport() {
    const title =
        $("reportTitle").value.trim();

    const description =
        $("reportDescription").value.trim();

    if (
        title.length < 5 ||
        title.length > 200
    ) {
        throw new Error(
            "Title must contain 5 to 200 characters."
        );
    }

    if (
        description.length < 10 ||
        description.length > 2000
    ) {
        throw new Error(
            "Description must contain 10 to 2000 characters."
        );
    }

    if (!$("reportConfirmation").checked) {
        throw new Error(
            "Report confirmation is required."
        );
    }

    const payload = {
        title,
        description
    };

    if ($("reportType").value === "request") {
        const requestId =
            $("reportRequestUuid").value.trim();

        if (
            !isUUID(requestId) ||
            loadedRequestId !== requestId
        ) {
            throw new Error(
                "Load and validate the associated request."
            );
        }

        payload.blood_request_uuid = requestId;

        const selected =
            $("reportedParticipant").value;

        if (selected) {
            const id = Number(selected);

            if (!participantChoices.has(id)) {
                throw new Error(
                    "Invalid reported participant."
                );
            }

            payload.reported_user_id = id;
        }
    }

    return payload;
}


async function submit(event) {
    event.preventDefault();

    show("reportFormError", false);

    try {
        await withButton(
            $("submitReport"),
            async () => {
                if (
                    !ALLOWED_ROLES.includes(
                        currentUser.role
                    )
                ) {
                    throw new Error(
                        "Report submission is not authorized."
                    );
                }

                const payload = validateReport();

                await submitReport(payload);

                formModal.hide();

                message(
                    "Report submitted successfully.",
                    "success"
                );

                $("reportStatusFilter").value = "";

                await loadReports(1);
            }
        );

    } catch (error) {
        formError(error);
    }
}


function renderTimeline(record) {
    const container = $("reportTimeline");

    container.replaceChildren();

    const reviewed = [
        "Under Review",
        "Resolved",
        "Rejected"
    ].includes(record.status);

    const terminal = [
        "Resolved",
        "Rejected"
    ].includes(record.status);

    const stages = [
        {
            label: "Report submitted",
            completed: true,
            current: record.status === "Pending"
        },
        {
            label: "Administrative review",
            completed: reviewed,
            current: record.status === "Under Review"
        },
        {
            label: terminal
                ? record.status
                : "Final decision",
            completed: terminal,
            current: terminal
        }
    ];

    stages.forEach(stage => {
        const row = element(
            "div",
            "",
            "report-timeline-step"
        );

        if (stage.completed) {
            row.classList.add("timeline-complete");
        }

        if (stage.current) {
            row.classList.add("timeline-current");
        }

        const marker = element(
            "span",
            stage.completed ? "✓" : "",
            "timeline-marker"
        );

        row.append(
            marker,
            element("span", stage.label)
        );

        container.append(row);
    });
}


async function openDetails(id) {
    clearMessage();

    try {
        const record = await getReport(id);

        setText(
            "reportDetailTitle",
            record.title
        );

        setText(
            "reportDetailDescription",
            record.description
        );

        setText(
            "reportSubmittedDate",
            formatDate(record.created_at)
        );

        setText(
            "reportReviewedDate",
            record.reviewed_at
                ? formatDate(record.reviewed_at)
                : "Not reviewed yet"
        );

        $("reportDetailStatus").replaceChildren(
            reportStatusBadge(record.status)
        );

        renderTimeline(record);

        const requestId =
            record.request_uuid ??
            record.blood_request_uuid;

        const link = $("reportLinkedRequest");

        link.removeAttribute("href");

        if (isUUID(requestId)) {

            // PHASE 16I - LINKED REQUEST NAVIGATION

            link.href =
                `/blood-requests/?request=${encodeURIComponent(requestId)}`;

            show("reportLinkedRequest");

        } else {
            show("reportLinkedRequest", false);
        }

        detailModal.show();

    } catch (error) {
        displayError(error);
    }
}


function bindEvents() {
    $("openReportForm").addEventListener(
        "click",
        () => openForm()
    );

    $("reportType").addEventListener(
        "change",
        changeReportType
    );

    $("reportRequestUuid").addEventListener(
        "input",
        resetParticipants
    );

    $("validateReportRequest").addEventListener(
        "click",
        loadParticipants
    );

    $("reportDescription").addEventListener(
        "input",
        event => {
            setText(
                "reportCharacterCount",
                `${event.target.value.length} / 2000 characters`
            );
        }
    );

    $("reportForm").addEventListener(
        "submit",
        submit
    );

    $("reportFilters").addEventListener(
        "submit",
        event => {
            event.preventDefault();

            clearMessage();

            loadReports(1);
        }
    );
}


async function initialize() {
    try {
        currentUser = await getCurrentUser();

        if (!currentUser) {
            window.location.replace("/login/");
            return;
        }

        if (
            !ALLOWED_ROLES.includes(
                currentUser.role
            )
        ) {
            throw new Error(
                "User report submission is not available for this role."
            );
        }

        fillSelect(
            "reportStatusFilter",
            REPORT_STATUSES,
            "All statuses"
        );

        formModal =
            bootstrap.Modal.getOrCreateInstance(
                $("reportFormModal")
            );

        detailModal =
            bootstrap.Modal.getOrCreateInstance(
                $("reportDetailModal")
            );

        bindEvents();

        show("openReportForm");

        await loadReports();

        const requestId = new URLSearchParams(
            window.location.search
        ).get("request");

        if (isUUID(requestId)) {
            openForm(requestId);
        }

    } catch (error) {
        displayError(error);

    } finally {
        show("communicationLoading", false);
    }
}


initialize();
