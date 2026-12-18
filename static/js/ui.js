
"use strict";


// ==================================================
// DISPLAY MESSAGE
// ==================================================

export function showMessage(
    element,
    message,
    type = "danger"
) {

    if (!element) {

        return;

    }

    const allowedTypes = [
        "danger",
        "success",
        "warning",
        "info"
    ];

    const alertType = allowedTypes.includes(type)
        ? type
        : "info";

    element.className = `alert alert-${alertType}`;

    element.textContent = message;

    element.hidden = false;

}


export function clearMessage(element) {

    if (!element) {

        return;

    }

    element.textContent = "";

    element.hidden = true;

}


// ==================================================
// BUTTON LOADING STATE
// ==================================================

const originalButtons = new WeakMap();


export function setLoading(
    button,
    loading,
    message = "Please wait..."
) {

    if (!button) {

        return;

    }

    if (loading) {

        if (originalButtons.has(button)) {

            return;

        }

        originalButtons.set(button, {

            nodes: Array.from(button.childNodes),

            disabled: button.disabled

        });

        button.disabled = true;

        button.setAttribute("aria-busy", "true");

        const spinner = document.createElement("span");

        spinner.className =
            "spinner-border spinner-border-sm me-2";

        spinner.setAttribute("aria-hidden", "true");

        button.replaceChildren(
            spinner,
            document.createTextNode(message)
        );

    } else {

        const original = originalButtons.get(button);

        if (original) {

            button.replaceChildren(...original.nodes);

            button.disabled = original.disabled;

            originalButtons.delete(button);

        }

        button.removeAttribute("aria-busy");

    }

}


// ==================================================
// PASSWORD VISIBILITY
// ==================================================

export function initializePasswordToggles() {

    document.querySelectorAll(
        "[data-password-toggle]"
    ).forEach(button => {

        button.addEventListener("click", () => {

            const input = document.getElementById(
                button.dataset.passwordToggle
            );

            if (!input) {

                return;

            }

            const visible = input.type === "password";

            input.type = visible
                ? "text"
                : "password";

            button.setAttribute(
                "aria-pressed",
                String(visible)
            );

            button.setAttribute(

                "aria-label",

                visible
                    ? "Hide password"
                    : "Show password"

            );

            const icon = button.querySelector("i");

            if (icon) {

                icon.className = visible
                    ? "bi bi-eye-slash"
                    : "bi bi-eye";

            }

        });

    });

}


// ==================================================
// FORM DATA
// ==================================================

export function getFormData(form) {

    return Object.fromEntries(
        new FormData(form).entries()
    );

}
