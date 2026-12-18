"use strict";

import {

    apiRequest,

    clearSession,

    hasSession,

    ensureAccessToken,

    loginBrowser,

    logoutBrowser

} from "./api.js";


import {

    showMessage,

    clearMessage,

    setLoading,

    getFormData

} from "./ui.js";


import {

    stopNotificationCounter

} from "./modules/notification-counter.js";


// ==================================================
// ROLE DASHBOARD ROUTES
// ==================================================

const DASHBOARD_ROUTES = Object.freeze({

    "Donor": "/dashboard/donor/",

    "Requester": "/dashboard/requester/",

    "Hospital": "/dashboard/hospital/",

    "Blood Bank": "/dashboard/blood-bank/",

    "ADMIN": "/dashboard/admin/"

});


const PUBLIC_ROLES = [

    "Donor",

    "Requester",

    "Hospital",

    "Blood Bank"

];


export function dashboardURL(role) {

    return Object.hasOwn(DASHBOARD_ROUTES, role)

        ? DASHBOARD_ROUTES[role]

        : null;

}


// ==================================================
// CURRENT USER
// ==================================================

let currentUser = null;

let logoutPromise = null;


export async function getCurrentUser() {

    const response = await apiRequest(

        "auth/profile/"

    );

    const profile = response?.user ?? response;

    if (
        !profile ||
        typeof profile !== "object" ||
        typeof profile.id !== "number" ||
        !profile.username ||
        !profile.role
    ) {

        throw new Error(

            "Invalid profile response."

        );

    }

    currentUser = profile;

    return currentUser;

}


// ==================================================
// SESSION EXPIRATION HANDLING
// ==================================================

window.addEventListener(

    "bloodlink:session-expired",

    () => {

        currentUser = null;

        stopNotificationCounter();

    }

);


// ==================================================
// DASHBOARD REDIRECTION
// ==================================================

export function redirectToDashboard(user) {

    const route = dashboardURL(user.role);

    if (!route) {

        stopNotificationCounter();

        currentUser = null;

        clearSession();

        throw new Error(

            "Unsupported account role."

        );

    }

    window.location.replace(route);

}


// ==================================================
// LOGIN
// ==================================================

export function initializeLogin() {

    const form = document.getElementById(

        "loginForm"

    );

    if (!form) {

        return;

    }

    // Prevent duplicate initialization.

    if (form.dataset.loginInitialized === "true") {

        return;

    }

    form.dataset.loginInitialized = "true";

    const message = document.getElementById(

        "authMessage"

    );

    const button = form.querySelector(

        'button[type="submit"]'

    );

    let submitting = false;

    form.addEventListener("submit", async event => {

        event.preventDefault();

        if (submitting) {

            return;

        }

        clearMessage(message);

        if (!form.reportValidity()) {

            return;

        }

        const data = getFormData(form);

        data.username = data.username.trim();

        if (!data.username || !data.password) {

            showMessage(

                message,

                "Enter your username and password."

            );

            return;

        }

        submitting = true;

        let navigating = false;

        setLoading(

            button,

            true,

            "Signing in..."

        );

        try {

            // Stop activity from the previous session.

            stopNotificationCounter();

            currentUser = null;

            // Authenticate using the HttpOnly cookie
            // browser login endpoint.

            await loginBrowser({

                username: data.username,

                password: data.password

            });

            // Retrieve the authenticated user.

            const user = await getCurrentUser();

            // Complete any pending refresh operation.

            await ensureAccessToken();

            form.reset();

            redirectToDashboard(user);

            navigating = true;

        } catch (error) {

            stopNotificationCounter();

            currentUser = null;

            showMessage(

                message,

                error.message

            );

        } finally {

            if (!navigating) {

                submitting = false;

                setLoading(button, false);

            }

        }

    });

}


// ==================================================
// REGISTRATION
// ==================================================

export function initializeRegistration() {

    const form = document.getElementById(

        "registerForm"

    );

    if (!form) {

        return;

    }

    // Prevent duplicate initialization.

    if (form.dataset.registrationInitialized === "true") {

        return;

    }

    form.dataset.registrationInitialized = "true";

    const message = document.getElementById(

        "authMessage"

    );

    const button = form.querySelector(

        'button[type="submit"]'

    );

    const role = new URLSearchParams(

        window.location.search

    ).get("role");

    if (PUBLIC_ROLES.includes(role)) {

        form.elements.role.value = role;

    }

    let submitting = false;

    form.addEventListener("submit", async event => {

        event.preventDefault();

        if (submitting) {

            return;

        }

        clearMessage(message);

        if (!form.reportValidity()) {

            return;

        }

        const data = getFormData(form);

        Object.keys(data).forEach(key => {

            if (
                key !== "password" &&
                key !== "confirm_password"
            ) {

                data[key] = data[key].trim();

            }

        });

        if (!data.username || !data.email) {

            showMessage(

                message,

                "Username and email are required."

            );

            return;

        }

        if (!PUBLIC_ROLES.includes(data.role)) {

            showMessage(

                message,

                "Select a valid account role."

            );

            return;

        }

        // Preserve the existing development password
        // length requirement.
        // Django applies the actual server-side policy.

        if (data.password.length < 8) {

            showMessage(

                message,

                "Use at least eight password characters."

            );

            return;

        }

        if (
            data.password !== data.confirm_password
        ) {

            showMessage(

                message,

                "Passwords do not match."

            );

            return;

        }

        submitting = true;

        let navigating = false;

        setLoading(

            button,

            true,

            "Creating account..."

        );

        try {

            await apiRequest(

                "auth/register/",

                {

                    method: "POST",

                    auth: false,

                    body: data

                }

            );

            form.reset();

            window.location.replace(

                "/login/?registered=1"

            );

            navigating = true;

        } catch (error) {

            showMessage(

                message,

                error.message

            );

        } finally {

            if (!navigating) {

                submitting = false;

                setLoading(button, false);

            }

        }

    });

}


// ==================================================
// LOGOUT
// ==================================================

export async function logout() {

    // Prevent duplicate logout operations.

    if (logoutPromise) {

        return logoutPromise;

    }

    // Stop notification polling immediately.

    stopNotificationCounter();

    const operation = (async () => {

        try {

            // Logout using the HttpOnly refresh cookie.

            await logoutBrowser();

            currentUser = null;

        } catch (error) {

            // Do not claim successful logout when
            // the server could not confirm revocation.

            currentUser = null;

            throw error;

        }

    })();

    logoutPromise = operation;

    try {

        return await operation;

    } finally {

        if (logoutPromise === operation) {

            logoutPromise = null;

        }

    }

}


// ==================================================
// PROTECTED PAGE GUARD
// ==================================================

export async function requireAuth(

    expectedRole = ""

) {

    if (!hasSession()) {

        stopNotificationCounter();

        currentUser = null;

        window.location.replace("/login/");

        return null;

    }

    let user;

    try {

        // Restore the access token through the
        // HttpOnly refresh-cookie endpoint.

        await ensureAccessToken();

        user = await getCurrentUser();

    } catch (error) {

        if (
            error.status === 401 ||
            !hasSession()
        ) {

            stopNotificationCounter();

            currentUser = null;

            clearSession();

            window.location.replace("/login/");

            return null;

        }

        // Preserve network and server errors.

        throw error;

    }

    if (!dashboardURL(user.role)) {

        stopNotificationCounter();

        currentUser = null;

        clearSession();

        window.location.replace("/login/");

        return null;

    }

    if (
        expectedRole &&
        user.role !== expectedRole
    ) {

        redirectToDashboard(user);

        return null;

    }

    return user;

}


// ==================================================
// AUTHENTICATED NAVIGATION
// ==================================================

export function updateNavigation(user = null) {

    document.querySelectorAll(

        "[data-guest-only]"

    ).forEach(element => {

        element.hidden = Boolean(user);

    });

    document.querySelectorAll(

        "[data-auth-only]"

    ).forEach(element => {

        element.hidden = !user;

    });

    document.querySelectorAll(

        "[data-user-name]"

    ).forEach(element => {

        element.textContent = user

            ? user.username

            : "";

    });

    document.querySelectorAll(

        "[data-dashboard-link]"

    ).forEach(element => {

        element.href = user

            ? dashboardURL(user.role) || "/dashboard/"

            : "/login/";

    });

    // ==============================================
    // ADMINISTRATOR NAVIGATION
    //
    // Frontend navigation visibility does not replace
    // backend IsAdmin permission enforcement.
    // ==============================================

    document.querySelectorAll(

        "[data-admin-only]"

    ).forEach(element => {

        element.hidden = !(

            user &&

            user.role === "ADMIN" &&

            user.is_staff !== false &&

            user.is_active !== false

        );

    });

}