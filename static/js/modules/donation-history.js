import { getCurrentUser } from "../auth.js";

import {
    getDonationHistory,
    getDonationSummary,
    getEligibility
} from "./donations-api.js";

import {
    $,
    element,
    setText,
    show,
    displayError,
    formatDate,
    statusBadge,
    renderPagination
} from "./donations-ui.js";


let version = 0;


function renderEligibility(data) {
    const eligible =
        data.is_eligible ??
        data.eligible ??
        null;

    setText(
        "eligibilityStatus",
        eligible === true
            ? "Recorded criteria satisfied; medical review required."
            : eligible === false
                ? "Recorded criteria not currently satisfied."
                : "Eligibility information unavailable."
    );

    setText(
        "lastDonationDate",
        formatDate(data.last_donation_date)
    );

    setText(
        "nextEligibleDate",
        formatDate(
            data.next_eligible_date ??
            data.next_eligible_donation_date
        )
    );

    setText(
        "donorAvailability",
        data.is_available === true
            ? "Available"
            : data.is_available === false
                ? "Unavailable"
                : "Not reported"
    );

    const reasons = $("eligibilityReasons");

    reasons.replaceChildren();

    if (Array.isArray(data.reasons)) {
        data.reasons.forEach(reason => {
            if (typeof reason === "string") {
                reasons.append(element("li", reason));
            }
        });
    }
}


async function loadHistory(page = 1) {
    const currentVersion = ++version;

    show("donationLoading");

    try {
        const data = await getDonationHistory({ page });

        if (currentVersion !== version) return;

        const container = $("historyRecords");

        container.replaceChildren();

        show(
            "donationEmpty",
            data.results.length === 0
        );

        data.results.forEach(record => {
            const card = element(
                "article",
                "",
                "donation-history-card"
            );

            const heading = element(
                "div",
                "",
                "d-flex justify-content-between gap-2"
            );

            heading.append(
                element(
                    "h3",
                    `${record.blood_group} · ${record.blood_component}`,
                    "h6"
                ),
                statusBadge(record.status)
            );

            card.append(
                heading,
                element(
                    "p",
                    record.institution_name ??
                    record.hospital?.name ??
                    record.blood_bank?.name ??
                    "Institution",
                    "mb-1"
                ),
                element(
                    "p",
                    `${record.units_donated} units · ` +
                    formatDate(record.donation_date),
                    "text-secondary small mb-1"
                ),
                element(
                    "p",
                    record.is_verified === true ||
                    Boolean(record.verified_at)
                        ? "Institution verified"
                        : "Verification pending",
                    "small mb-0"
                )
            );

            container.append(card);
        });

        renderPagination(data, page, loadHistory);

    } catch (error) {
        if (currentVersion === version) {
            displayError(error);
        }
    } finally {
        if (currentVersion === version) {
            show("donationLoading", false);
        }
    }
}


async function initialize() {
    try {
        const user = await getCurrentUser();

        if (!user) {
            window.location.replace("/login/");
            return;
        }

        if (user.role !== "Donor") {
            throw new Error(
                "Donation history is available to donors only."
            );
        }

        show("donationContent");

        const results = await Promise.allSettled([
            getEligibility(),
            getDonationSummary(),
            loadHistory()
        ]);

        if (results[0].status === "fulfilled") {
            renderEligibility(results[0].value);
        } else {
            setText(
                "eligibilityStatus",
                "Eligibility information could not be loaded."
            );
        }

        if (results[1].status === "fulfilled") {
            const summary = results[1].value;

            setText(
                "totalDonations",
                summary.total_donations
            );

            setText(
                "completedDonations",
                summary.completed_donations
            );

            setText(
                "verifiedUnits",
                summary.total_verified_units
            );
        }

    } catch (error) {
        displayError(error);
    } finally {
        show("donationLoading", false);
    }
}


initialize();