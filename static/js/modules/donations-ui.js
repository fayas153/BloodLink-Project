import {
    BLOOD_GROUPS,
    COMPONENTS,
    DONATION_STATUSES
} from "./donations-api.js";


export const $ = id =>
    document.getElementById(id);


export function element(tag, text = "", className = "") {
    const node = document.createElement(tag);

    node.textContent = String(text ?? "");

    if (className) {
        node.className = className;
    }

    return node;
}


export function setText(id, value) {
    const node = $(id);

    if (node) {
        node.textContent = String(value ?? "—");
    }
}


export function show(id, visible = true) {
    const node = $(id);

    if (node) {
        node.hidden = !visible;
    }
}


export function message(text, type = "danger") {
    const node = $("donationMessage");

    if (!node) return;

    node.className = `alert alert-${type}`;
    node.textContent = text;
    node.hidden = false;
}


export function clearMessage() {
    show("donationMessage", false);
}


export function displayError(error) {
    message(
        error?.message ||
        "Unable to complete this operation."
    );
}


export function localDate(value = new Date()) {
    const year = value.getFullYear();

    const month = String(
        value.getMonth() + 1
    ).padStart(2, "0");

    const day = String(
        value.getDate()
    ).padStart(2, "0");

    return `${year}-${month}-${day}`;
}


export function formatDate(value) {
    if (!value) return "—";

    if (/^\d{4}-\d{2}-\d{2}$/.test(value)) {
        return new Date(
            `${value}T00:00:00`
        ).toLocaleDateString();
    }

    const date = new Date(value);

    return Number.isNaN(date.getTime())
        ? "—"
        : date.toLocaleDateString();
}


export function positiveInteger(value) {
    const number = Number(value);

    if (
        !Number.isSafeInteger(number) ||
        number < 1
    ) {
        throw new Error(
            "Units must be a positive whole number."
        );
    }

    return number;
}


export function fillSelect(
    id,
    values,
    placeholder = "Select"
) {
    const select = $(id);

    if (!select) return;

    select.replaceChildren(
        new Option(placeholder, "")
    );

    values.forEach(value => {
        select.add(new Option(value, value));
    });
}


export function initializeChoices() {
    fillSelect(
        "donationGroup",
        BLOOD_GROUPS,
        "All blood groups"
    );

    fillSelect(
        "donationComponent",
        COMPONENTS,
        "Select component"
    );

    fillSelect(
        "filterComponent",
        COMPONENTS,
        "All components"
    );

    fillSelect(
        "filterGroup",
        BLOOD_GROUPS,
        "All blood groups"
    );

    fillSelect(
        "filterStatus",
        DONATION_STATUSES,
        "All statuses"
    );
}


export function statusBadge(status) {
    const colors = {
        Scheduled: "primary",
        Completed: "success",
        Cancelled: "secondary"
    };

    return element(
        "span",
        status,
        `badge text-bg-${colors[status] || "secondary"}`
    );
}


export function renderPagination(
    data,
    page,
    callback
) {
    const container = $("donationPagination");

    if (!container) return;

    const previous = element(
        "button",
        "Previous",
        "btn btn-outline-secondary btn-sm"
    );

    previous.type = "button";
    previous.disabled = !data.previous;

    previous.addEventListener(
        "click",
        () => callback(page - 1)
    );

    const next = element(
        "button",
        "Next",
        "btn btn-outline-secondary btn-sm"
    );

    next.type = "button";
    next.disabled = !data.next;

    next.addEventListener(
        "click",
        () => callback(page + 1)
    );

    container.replaceChildren(
        previous,
        element("span", `Page ${page}`),
        next
    );
}


export async function withButton(button, callback) {
    if (button.disabled) return;

    const original = button.textContent;

    button.disabled = true;
    button.textContent = "Please wait...";

    try {
        return await callback();
    } finally {
        button.disabled = false;
        button.textContent = original;
    }
}


export function canManageDonations(user) {
    return (
        ["Hospital", "Blood Bank"].includes(user?.role) &&
        user?.is_verified === true
    );
}