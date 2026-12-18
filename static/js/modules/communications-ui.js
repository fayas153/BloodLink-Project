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
    const node = $("communicationMessage");

    if (!node) return;

    node.className = `alert alert-${type}`;
    node.textContent = text;
    node.hidden = false;
}


export function clearMessage() {
    show("communicationMessage", false);
}


export function displayError(error) {
    message(
        error?.message ||
        "Unable to complete this operation."
    );
}


export function formatDate(value) {
    if (!value) return "—";

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) {
        return "—";
    }

    return date.toLocaleString();
}


export function button(label, className, callback) {
    const node = element(
        "button",
        label,
        className
    );

    node.type = "button";

    node.addEventListener(
        "click",
        callback
    );

    return node;
}


export function badge(text, color = "secondary") {
    return element(
        "span",
        text,
        `badge text-bg-${color}`
    );
}


export function fillSelect(id, values, placeholder) {
    const select = $(id);

    if (!select) return;

    select.replaceChildren(
        new Option(placeholder, "")
    );

    values.forEach(value => {
        select.add(new Option(value, value));
    });
}


export function renderPagination(data, page, callback) {
    const container = $("communicationPagination");

    if (!container) return;

    const previous = button(
        "Previous",
        "btn btn-outline-secondary btn-sm",
        () => callback(page - 1)
    );

    const next = button(
        "Next",
        "btn btn-outline-secondary btn-sm",
        () => callback(page + 1)
    );

    previous.disabled = !data.previous;
    next.disabled = !data.next;

    container.replaceChildren(
        previous,
        element("span", `Page ${page}`),
        next
    );
}


export async function withButton(node, callback) {
    if (node.disabled) return;

    const original = node.textContent;

    node.disabled = true;
    node.textContent = "Please wait...";

    try {
        return await callback();
    } finally {
        node.disabled = false;
        node.textContent = original;
    }
}


export function reportStatusBadge(status) {
    const colors = {
        "Pending": "warning",
        "Under Review": "primary",
        "Resolved": "success",
        "Rejected": "secondary"
    };

    return badge(
        status,
        colors[status] || "secondary"
    );
}