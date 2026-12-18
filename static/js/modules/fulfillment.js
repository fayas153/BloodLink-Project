import { getCurrentUser } from "../auth.js";
import { apiRequest } from "../api.js";

import {
    isUUID,
    getRequest,
    listDonations,
    getFulfillmentSummary,
    recordFulfillment
} from "./donations-api.js";

import {
    $,
    element,
    setText,
    show,
    message,
    displayError,
    formatDate,
    positiveInteger,
    statusBadge,
    withButton
} from "./donations-ui.js";


const requestId =
    $("fulfillmentPage").dataset.requestUuid;

let currentUser;
let currentRequest;
let summary;

let eligibleDonations = new Map();

let canRecord = false;


function normalizeSummary(data) {
    const required = Number(
        data.units_required ??
        data.required_units
    );

    const fulfilled = Number(
        data.units_fulfilled ??
        data.fulfilled_units ??
        data.total_units_fulfilled
    );

    const remaining = Number(
        data.units_remaining ??
        data.remaining_units ??
        required - fulfilled
    );

    if (
        !Number.isSafeInteger(required) ||
        !Number.isSafeInteger(fulfilled) ||
        !Number.isSafeInteger(remaining) ||
        required < 1 ||
        fulfilled < 0 ||
        remaining < 0 ||
        fulfilled + remaining !== required
    ) {
        throw new Error(
            "Invalid fulfillment summary received."
        );
    }

    const records =
        data.fulfillments ??
        data.records ??
        data.fulfillment_records ??
        [];

    return {
        required,
        fulfilled,
        remaining,
        records: Array.isArray(records) ? records : []
    };
}


async function receivingHospital() {
    if (
        currentUser.role !== "Hospital" ||
        currentUser.is_verified !== true
    ) {
        return false;
    }

    const response = await apiRequest(
        "blood/hospitals/me/"
    );

    const hospital = response.hospital ?? response;

    const assignedHospital =
        currentRequest.hospital?.uuid ??
        currentRequest.hospital_uuid ??
        currentRequest.hospital;

    return (
        isUUID(hospital.uuid) &&
        hospital.uuid === assignedHospital
    );
}


function renderSummary() {
    setText(
        "requestBloodGroup",
        `${currentRequest.blood_group} · ` +
        `${currentRequest.blood_component}`
    );

    setText(
        "requestInstitution",
        currentRequest.hospital_name ??
        currentRequest.hospital?.name ??
        "Receiving hospital"
    );

    $("requestStatus").replaceChildren(
        statusBadge(currentRequest.status)
    );

    setText("requiredUnits", summary.required);
    setText("fulfilledUnits", summary.fulfilled);
    setText("remainingUnits", summary.remaining);

    const percentage = Math.min(
        100,
        Math.round(
            summary.fulfilled / summary.required * 100
        )
    );

    setText(
        "fulfillmentPercentage",
        `${percentage}%`
    );

    const progress = $("fulfillmentProgress");

    progress.style.width = `${percentage}%`;

    progress.setAttribute(
        "aria-valuenow",
        String(percentage)
    );

    show(
        "requestCompleted",
        currentRequest.status === "Completed" &&
        summary.remaining === 0
    );
}


function renderFulfillmentRecords() {
    const container = $("fulfillmentRecords");

    container.replaceChildren();

    show(
        "fulfillmentEmpty",
        summary.records.length === 0
    );

    summary.records.forEach(record => {
        const card = element(
            "article",
            "",
            "donation-history-card"
        );

        card.append(
            element(
                "h3",
                `${record.units_fulfilled} verified units`,
                "h6"
            ),
            element(
                "p",
                `Verified on ${formatDate(record.verified_at)}`,
                "small text-secondary mb-0"
            )
        );

        container.append(card);
    });
}


async function loadEligibleDonations() {
    eligibleDonations.clear();

    const select = $("fulfillmentDonation");

    select.replaceChildren(
        new Option("Select verified donation", "")
    );

    const used = new Set(
        summary.records.map(
            record => record.donation_uuid
        )
    );

    let page = 1;

    while (true) {
        const data = await listDonations({
            status: "Completed",
            blood_request: requestId,
            page
        });

        data.results.forEach(record => {
            if (
                record.request_uuid === requestId &&
                record.status === "Completed" &&
                record.is_verified === true &&
                record.blood_group === currentRequest.blood_group &&
                record.blood_component === currentRequest.blood_component &&
                !used.has(record.uuid) &&
                isUUID(record.uuid)
            ) {
                eligibleDonations.set(
                    record.uuid,
                    record
                );
            }
        });

        if (!data.next) break;

        page++;
    }

    eligibleDonations.forEach((record, id) => {
        select.add(
            new Option(
                `${id.slice(0, 8)} · ` +
                `${record.units_donated} units · ` +
                formatDate(record.donation_date),
                id
            )
        );
    });

    show(
        "noEligibleDonations",
        eligibleDonations.size === 0
    );

    $("submitFulfillment").disabled =
        eligibleDonations.size === 0;
}


function updateUnitLimit() {
    const record = eligibleDonations.get(
        $("fulfillmentDonation").value
    );

    const input = $("fulfillmentUnits");

    if (!record) {
        input.value = "";
        input.removeAttribute("max");

        setText("fulfillmentDonationInfo", "");

        return;
    }

    const max = Math.min(
        Number(record.units_donated),
        summary.remaining
    );

    input.max = max;
    input.value = max;

    setText(
        "fulfillmentDonationInfo",
        `Maximum units for this release: ${max}`
    );
}


async function refresh() {
    const [requestResponse, fulfillmentResponse] =
        await Promise.all([
            getRequest(requestId),
            getFulfillmentSummary(requestId)
        ]);

    currentRequest =
        requestResponse.blood_request ??
        requestResponse.request ??
        requestResponse;

    summary = normalizeSummary(fulfillmentResponse);

    renderSummary();
    renderFulfillmentRecords();

    show("donationContent");

    canRecord =
        await receivingHospital() &&
        currentRequest.status === "In Progress" &&
        summary.remaining > 0;

    show("fulfillmentManagement", canRecord);

    if (canRecord) {
        await loadEligibleDonations();
    }
}


async function submit(event) {
    event.preventDefault();

    try {
        await withButton(
            $("submitFulfillment"),
            async () => {
                if (!canRecord) {
                    throw new Error(
                        "Fulfillment is not authorized."
                    );
                }

                const donationId =
                    $("fulfillmentDonation").value;

                const donation =
                    eligibleDonations.get(donationId);

                if (!donation) {
                    throw new Error(
                        "Select a verified donation."
                    );
                }

                const units = positiveInteger(
                    $("fulfillmentUnits").value
                );

                if (
                    units > summary.remaining ||
                    units > Number(donation.units_donated)
                ) {
                    throw new Error(
                        "Units exceed the permitted release quantity."
                    );
                }

                if (!$("bloodReleaseConfirmed").checked) {
                    throw new Error(
                        "Verified blood release confirmation is required."
                    );
                }

                await recordFulfillment(
                    requestId,
                    {
                        donation_uuid: donationId,
                        units_fulfilled: units,
                        blood_release_confirmed: true,
                        remarks: $("fulfillmentRemarks")
                            .value.trim()
                    }
                );

                $("fulfillmentForm").reset();

                message(
                    "Verified fulfillment recorded.",
                    "success"
                );

                await refresh();
            }
        );

        $("submitFulfillment").disabled =
            !canRecord ||
            eligibleDonations.size === 0;

    } catch (error) {
        displayError(error);
    }
}


async function initialize() {
    try {
        if (!isUUID(requestId)) {
            throw new Error(
                "Invalid blood request identifier."
            );
        }

        currentUser = await getCurrentUser();

        if (!currentUser) {
            window.location.replace("/login/");
            return;
        }

        $("fulfillmentDonation").addEventListener(
            "change",
            updateUnitLimit
        );

        $("fulfillmentForm").addEventListener(
            "submit",
            submit
        );

        await refresh();

    } catch (error) {
        displayError(error);
    } finally {
        show("donationLoading", false);
    }
}


initialize();