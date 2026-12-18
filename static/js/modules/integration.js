"use strict";


const TOAST_TYPES = new Set([
    "success",
    "error",
    "warning",
    "info"
]);


export function showToast(message, type = "info") {

    const container = document.getElementById(
        "globalToastContainer"
    );

    if (!container) return;

    const safeType = TOAST_TYPES.has(type)
        ? type
        : "info";

    const toast = document.createElement("div");

    toast.className =
        `bl-toast bl-toast-${safeType}`;

    toast.setAttribute(
        "role",
        safeType === "error" ? "alert" : "status"
    );

    const row = document.createElement("div");

    row.className =
        "d-flex align-items-start gap-3";

    const text = document.createElement("span");

    text.className = "flex-grow-1";

    text.textContent = String(message);

    const close = document.createElement("button");

    close.type = "button";

    close.className = "btn-close";

    close.setAttribute(
        "aria-label",
        "Dismiss notification"
    );

    close.addEventListener("click", () => {

        toast.remove();

    });

    row.append(text, close);

    toast.append(row);

    container.append(toast);

    while (container.children.length > 4) {

        container.firstElementChild.remove();

    }

    if (safeType !== "error") {

        window.setTimeout(() => {

            toast.remove();

        }, 6000);

    }
}


export function getFriendlyError(error) {

    const status = Number(
        error?.status ??
        error?.response?.status ??
        0
    );

    const messages = {

        401: "Your session has expired. Please sign in again.",

        403: "You do not have permission to perform this action.",

        404: "The requested record could not be found.",

        429: "Too many requests. Please try again shortly."

    };

    if (messages[status]) {

        return messages[status];

    }

    if (status >= 500) {

        return "The server could not complete your request.";

    }

    if (error instanceof TypeError) {

        return "Unable to connect. Check your connection and try again.";

    }

    return error?.message ||
        "Something went wrong. Please try again.";

}


export async function withLoading(button, operation) {

    if (!button || button.disabled) return;

    const original = Array.from(
        button.childNodes
    );

    button.disabled = true;

    button.setAttribute("aria-busy", "true");

    const spinner = document.createElement("span");

    spinner.className =
        "spinner-border spinner-border-sm me-2";

    spinner.setAttribute("aria-hidden", "true");

    button.replaceChildren(
        spinner,
        document.createTextNode("Please wait...")
    );

    try {

        return await operation();

    } finally {

        button.replaceChildren(...original);

        button.disabled = false;

        button.removeAttribute("aria-busy");

    }

}


export function renderEmptyState(container, message) {

    const wrapper = document.createElement("div");

    wrapper.className = "bl-empty-state";

    const icon = document.createElement("i");

    icon.className = "bi bi-inbox";

    icon.setAttribute("aria-hidden", "true");

    const text = document.createElement("p");

    text.className = "mt-3 mb-0";

    text.textContent = message;

    wrapper.append(icon, text);

    container.replaceChildren(wrapper);

}


function improveNavigation() {

    const currentPath = window.location.pathname;

    document.querySelectorAll(
        ".sidebar-link[href]"
    ).forEach(link => {

        const url = new URL(
            link.href,
            window.location.origin
        );

        if (
            url.origin === window.location.origin &&
            url.pathname === currentPath &&
            (!url.search || url.search === location.search)
        ) {

            link.setAttribute(
                "aria-current",
                "page"
            );

        }

    });

}


function improveImages() {

    document.querySelectorAll(
        "img[data-lazy]"
    ).forEach(image => {

        image.loading = "lazy";

        image.decoding = "async";

    });

}


function initializeConnectionStatus() {

    window.addEventListener("offline", () => {

        showToast(

            "You are offline. Changes cannot be submitted.",

            "warning"

        );

    });

    window.addEventListener("online", () => {

        showToast(

            "Your internet connection has been restored.",

            "success"

        );

    });

}


function initialize() {

    improveNavigation();

    improveImages();

    initializeConnectionStatus();

}


if (document.readyState === "loading") {

    document.addEventListener(
        "DOMContentLoaded",
        initialize,
        { once: true }
    );

} else {

    initialize();

}