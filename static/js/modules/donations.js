import { getCurrentUser } from "../auth.js";

import {
    isUUID,
    listDonations,
    getDonationSummary,
    scheduleDonation,
    completeDonation,
    cancelDonation,
    getAvailableDonors,
    getAcceptedResponses,
    getRequest
} from "./donations-api.js";

import {
    $,
    element,
    setText,
    show,
    message,
    clearMessage,
    displayError,
    localDate,
    formatDate,
    positiveInteger,
    initializeChoices,
    statusBadge,
    renderPagination,
    withButton,
    canManageDonations
} from "./donations-ui.js";


let currentUser = null;
let currentPage = 1;
let donorPage = 1;

let loadedRequest = null;
let selectedRecord = null;
let selectedAction = null;

let donorChoices = new Map();

let listVersion = 0;
let donorVersion = 0;

let scheduleModal;
let actionModal;


function modalError(id, error) {
    setText(id, error.message || "Operation failed.");
    show(id);
}


function getFilters() {
    return {
        search: $("donationSearch").value.trim(),
        blood_group: $("filterGroup").value,
        blood_component: $("filterComponent").value,
        status: $("filterStatus").value,
        page: currentPage
    };
}


async function loadSummary() {
    const data = await getDonationSummary();

    setText("totalDonations", data.total_donations);
    setText("scheduledDonations", data.scheduled_donations);
    setText("completedDonations", data.completed_donations);
    setText("cancelledDonations", data.cancelled_donations);
    setText("verifiedUnits", data.total_verified_units);
}


function actionButton(label, style, callback) {
    const button = element(
        "button",
        label,
        `btn btn-sm ${style}`
    );

    button.type = "button";
    button.addEventListener("click", callback);

    return button;
}


function renderRows(records) {
    const body = $("donationRows");

    body.replaceChildren();

    show("donationEmpty", records.length === 0);

    records.forEach(record => {
        const row = document.createElement("tr");

        [
            record.blood_group,
            record.blood_component,
            record.units_donated,
            formatDate(record.donation_date)
        ].forEach(value => {
            row.append(element("td", value));
        });

        const status = document.createElement("td");

        status.append(statusBadge(record.status));

        row.append(status);

        row.append(
            element(
                "td",
                record.is_verified === true
                    ? "Verified"
                    : "Not verified"
            )
        );

        const actions = document.createElement("td");

        actions.className = "donation-actions";

        if (
            canManageDonations(currentUser) &&
            record.status === "Scheduled"
        ) {
            actions.append(
                actionButton(
                    "Complete",
                    "btn-outline-success",
                    () => openAction(record, "complete")
                ),
                actionButton(
                    "Cancel",
                    "btn-outline-danger",
                    () => openAction(record, "cancel")
                )
            );
        }

        if (isUUID(record.request_uuid)) {
            const link = element(
                "a",
                "Fulfillment",
                "btn btn-outline-primary btn-sm"
            );

            link.href =
                `/requests/${record.request_uuid}/fulfillment/`;

            actions.append(link);
        }

        if (!actions.children.length) {
            actions.textContent = "—";
        }

        row.append(actions);
        body.append(row);
    });
}


async function loadRecords(page = 1) {
    currentPage = page;

    const version = ++listVersion;

    show("donationLoading");
    $("donationRows").replaceChildren();
    show("donationEmpty", false);

    try {
        const data = await listDonations(getFilters());

        if (version !== listVersion) return;

        renderRows(data.results);

        renderPagination(
            data,
            currentPage,
            loadRecords
        );

        show("donationContent");

    } catch (error) {
        if (version === listVersion) {
            displayError(error);
        }
    } finally {
        if (version === listVersion) {
            show("donationLoading", false);
        }
    }
}


function resetDonorSelection() {
    donorVersion++;

    donorChoices.clear();

    $("selectedDonor").replaceChildren(
        new Option("Load donors first", "")
    );

    $("donorPrevious").disabled = true;
    $("donorNext").disabled = true;

    setText("donorSelectionInfo", "");
}


function changeMode() {
    const linked = $("donationMode").value === "linked";

    show("requestFields", linked);
    show("standaloneFields", !linked);

    $("linkedRequest").required = linked;
    $("donationComponent").disabled = false;

    $("donationDate").removeAttribute("max");

    loadedRequest = null;
    donorPage = 1;

    setText("linkedRequestInfo", "");

    resetDonorSelection();
}


function openSchedule(requestId = "") {
    $("scheduleForm").reset();

    $("donationDate").min = localDate();
    $("donationDate").value = localDate();

    $("donationMode").value =
        requestId ? "linked" : "standalone";

    changeMode();

    $("linkedRequest").value = requestId;

    show("scheduleError", false);

    scheduleModal.show();

    if (requestId) {
        loadDonorOptions(1);
    }
}


async function loadDonorOptions(page = 1) {
    show("scheduleError", false);

    resetDonorSelection();

    const version = donorVersion;
    const linked = $("donationMode").value === "linked";

    const button = linked
        ? $("loadResponses")
        : $("loadDonors");

    try {
        await withButton(button, async () => {
            let result;

            if (linked) {
                const id = $("linkedRequest").value.trim();

                if (!isUUID(id)) {
                    throw new Error(
                        "Enter a valid blood request UUID."
                    );
                }

                const response = await getRequest(id);

                const request =
                    response.blood_request ??
                    response.request ??
                    response;

                if (version !== donorVersion) return;

                if (
                    !["Accepted", "In Progress"]
                        .includes(request.status)
                ) {
                    throw new Error(
                        "This request is not open for scheduling."
                    );
                }

                const deadline = new Date(
                    request.required_date
                );

                if (
                    Number.isNaN(deadline.getTime()) ||
                    deadline <= new Date()
                ) {
                    throw new Error(
                        "The request deadline is invalid or expired."
                    );
                }

                loadedRequest = request;

                $("donationComponent").value =
                    request.blood_component;

                $("donationComponent").disabled = true;

                $("donationDate").max = localDate(deadline);

                setText(
                    "linkedRequestInfo",
                    `${request.blood_group} · ` +
                    `${request.blood_component} · ` +
                    `${request.status}`
                );

                result = await getAcceptedResponses(
                    id,
                    page
                );

            } else {
                loadedRequest = null;

                result = await getAvailableDonors({
                    blood_group: $("donationGroup").value,
                    is_available: true,
                    page
                });
            }

            if (version !== donorVersion) return;

            donorPage = page;

            result.results.forEach(donor => {
                const id = linked
                    ? donor.donor_uuid
                    : donor.uuid;

                if (!isUUID(id)) return;

                donorChoices.set(id, donor);

                const label = [
                    `Donor ${id.slice(0, 8)}`,
                    donor.blood_group,
                    donor.city
                ].filter(Boolean).join(" · ");

                $("selectedDonor").add(
                    new Option(label, id)
                );
            });

            $("donorPrevious").disabled = !result.previous;
            $("donorNext").disabled = !result.next;

            setText(
                "donorSelectionInfo",
                donorChoices.size
                    ? `${donorChoices.size} donors on this page. ` +
                      "Availability is rechecked when scheduling."
                    : "No authorized donors on this page."
            );
        });

    } catch (error) {
        if (version === donorVersion) {
            modalError("scheduleError", error);
        }
    }
}


function validateSchedule() {
    const donorId = $("selectedDonor").value;
    const date = $("donationDate").value;

    const linked =
        $("donationMode").value === "linked";

    if (!donorChoices.has(donorId)) {
        throw new Error(
            "Select a donor from the authorized results."
        );
    }

    if (!date || date < localDate()) {
        throw new Error(
            "Donation date cannot be in the past."
        );
    }

    const payload = {
        donor_uuid: donorId,
        blood_component: $("donationComponent").value,
        units_donated: positiveInteger(
            $("donationUnits").value
        ),
        donation_date: date,
        remarks: $("donationRemarks").value.trim()
    };

    if (!payload.blood_component) {
        throw new Error("Select a blood component.");
    }

    if (linked) {
        const requestId = $("linkedRequest").value.trim();

        if (
            !loadedRequest ||
            loadedRequest.uuid !== requestId
        ) {
            throw new Error(
                "Load the request and accepted donors again."
            );
        }

        if (
            date > localDate(
                new Date(loadedRequest.required_date)
            )
        ) {
            throw new Error(
                "Donation date exceeds the request deadline."
            );
        }

        payload.blood_request_uuid = requestId;

        payload.blood_component =
            loadedRequest.blood_component;
    }

    return payload;
}


async function submitSchedule(event) {
    event.preventDefault();

    show("scheduleError", false);

    try {
        await withButton(
            $("submitSchedule"),
            async () => {
                if (!canManageDonations(currentUser)) {
                    throw new Error(
                        "Institution verification is required."
                    );
                }

                const payload = validateSchedule();

                await scheduleDonation(payload);

                scheduleModal.hide();

                message(
                    "Donation scheduled successfully.",
                    "success"
                );

                await refreshDashboard();
            }
        );

    } catch (error) {
        modalError("scheduleError", error);
    }
}


function openAction(record, action) {
    selectedRecord = record;
    selectedAction = action;

    $("actionForm").reset();

    const completing = action === "complete";

    show("completionFields", completing);
    show("actionError", false);

    $("actualDonationDate").required = completing;
    $("actualDonationUnits").required = completing;
    $("medicalScreening").required = completing;

    $("actionRemarks").required = !completing;

    $("actualDonationDate").max = localDate();
    $("actualDonationDate").value = localDate();

    $("actualDonationUnits").value =
        record.units_donated;

    setText(
        "actionTitle",
        completing
            ? "Complete donation"
            : "Cancel donation"
    );

    setText(
        "actionDonationInfo",
        `${record.blood_group} · ` +
        `${record.blood_component} · ` +
        `${record.units_donated} units`
    );

    setText(
        "submitAction",
        completing
            ? "Confirm completion"
            : "Confirm cancellation"
    );

    actionModal.show();
}


async function submitAction(event) {
    event.preventDefault();

    show("actionError", false);

    try {
        await withButton(
            $("submitAction"),
            async () => {
                if (
                    !canManageDonations(currentUser) ||
                    !selectedRecord ||
                    selectedRecord.status !== "Scheduled"
                ) {
                    throw new Error(
                        "This donation cannot be modified."
                    );
                }

                const remarks =
                    $("actionRemarks").value.trim();

                if (selectedAction === "complete") {
                    const date =
                        $("actualDonationDate").value;

                    if (!date || date > localDate()) {
                        throw new Error(
                            "Actual donation date cannot be future."
                        );
                    }

                    if (!$("medicalScreening").checked) {
                        throw new Error(
                            "Medical screening confirmation is required."
                        );
                    }

                    await completeDonation(
                        selectedRecord.uuid,
                        {
                            donation_date: date,
                            units_donated: positiveInteger(
                                $("actualDonationUnits").value
                            ),
                            medical_screening_confirmed: true,
                            remarks
                        }
                    );

                } else {
                    if (!remarks) {
                        throw new Error(
                            "Enter a cancellation reason."
                        );
                    }

                    await cancelDonation(
                        selectedRecord.uuid,
                        remarks
                    );
                }

                actionModal.hide();

                message(
                    "Donation updated successfully.",
                    "success"
                );

                await refreshDashboard();
            }
        );

    } catch (error) {
        modalError("actionError", error);
    }
}


async function refreshDashboard() {
    const results = await Promise.allSettled([
        loadSummary(),
        loadRecords(1)
    ]);

    if (results[0].status === "rejected") {
        displayError(results[0].reason);
    }
}


function bindEvents() {
    $("openSchedule").addEventListener(
        "click",
        () => openSchedule()
    );

    $("donationMode").addEventListener(
        "change",
        changeMode
    );

    $("linkedRequest").addEventListener(
        "input",
        () => {
            loadedRequest = null;
            resetDonorSelection();
        }
    );

    $("donationGroup").addEventListener(
        "change",
        resetDonorSelection
    );

    $("loadDonors").addEventListener(
        "click",
        () => loadDonorOptions(1)
    );

    $("loadResponses").addEventListener(
        "click",
        () => loadDonorOptions(1)
    );

    $("donorPrevious").addEventListener(
        "click",
        () => loadDonorOptions(donorPage - 1)
    );

    $("donorNext").addEventListener(
        "click",
        () => loadDonorOptions(donorPage + 1)
    );

    $("scheduleForm").addEventListener(
        "submit",
        submitSchedule
    );

    $("actionForm").addEventListener(
        "submit",
        submitAction
    );

    $("donationFilters").addEventListener(
        "submit",
        event => {
            event.preventDefault();
            clearMessage();
            loadRecords(1);
        }
    );

    $("resetFilters").addEventListener(
        "click",
        () => {
            $("donationFilters").reset();
            clearMessage();
            loadRecords(1);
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
            !canManageDonations(currentUser) &&
            currentUser.role !== "ADMIN"
        ) {
            throw new Error(
                "You are not authorized to manage donations."
            );
        }

        initializeChoices();

        scheduleModal = bootstrap.Modal.getOrCreateInstance(
            $("scheduleModal")
        );

        actionModal = bootstrap.Modal.getOrCreateInstance(
            $("actionModal")
        );

        show(
            "openSchedule",
            canManageDonations(currentUser)
        );

        bindEvents();

        await refreshDashboard();

        const requestId = new URLSearchParams(
            window.location.search
        ).get("request");

        if (
            isUUID(requestId) &&
            canManageDonations(currentUser)
        ) {
            openSchedule(requestId);
        }

    } catch (error) {
        displayError(error);
    } finally {
        show("donationLoading", false);
    }
}


initialize();