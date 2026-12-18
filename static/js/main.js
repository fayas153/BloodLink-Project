
"use strict";

import {
    hasSession,
    clearSession
} from "./api.js";

import {
    initializeLogin,
    initializeRegistration,
    getCurrentUser,
    requireAuth,
    redirectToDashboard,
    updateNavigation,
    logout
} from "./auth.js";

import {
    initializePasswordToggles,
    showMessage,
    setLoading
} from "./ui.js";

import {
    initializeProfile
} from "./modules/profile.js";

import {
    initializeDonorMatching
} from "./modules/donor_matching.js";

import {
    initializeInventory
} from "./modules/inventory.js";

import {
    initializeStockSearch
} from "./modules/stock_search.js";

import {
    startNotificationCounter,
    stopNotificationCounter
} from "./modules/notification-counter.js";


// ==================================================
// PROTECTED PAGES
// ==================================================

const PROTECTED_PAGES = [

    "dashboard",

    "profile",

    "blood-requests",

    "donor-matching",

    "inventory",

    "stock-search"

];


// ==================================================
// SESSION-PROTECTED PAGE IDENTIFIERS
// ==================================================

// These pages may use their own JavaScript
// initialization modules.

const SESSION_PROTECTED_PAGES = [

    ...PROTECTED_PAGES,

    "donations",

    "donation-history",

    "fulfillment",

    "request-fulfillment",

    "notifications",

    "reports"

];


// ==================================================
// MOBILE NAVIGATION
// ==================================================

function initializeNavbar() {

    const navbar = document.getElementById(
        "mainNavbar"
    );

    if (!navbar) {

        return;

    }

    navbar.querySelectorAll("a").forEach(link => {

        link.addEventListener("click", () => {

            if (
                navbar.classList.contains("show") &&
                window.bootstrap
            ) {

                const collapse =
                    window.bootstrap.Collapse
                        .getOrCreateInstance(

                            navbar,

                            {
                                toggle: false
                            }

                        );

                collapse.hide();

            }

        });

    });

}


// ==================================================
// SESSION EXPIRATION
// ==================================================

window.addEventListener(

    "bloodlink:session-expired",

    () => {

        // Phase 16I:
        // Stop notification polling permanently.

        stopNotificationCounter();

        updateNavigation(null);

        const page = document.body.dataset.page;

        if (SESSION_PROTECTED_PAGES.includes(page)) {

            window.location.replace(
                "/login/?expired=1"
            );

        } else {

            showMessage(

                document.getElementById(
                    "globalMessage"
                ),

                "Your session expired. Please sign in again.",

                "warning"

            );

        }

    }

);


// ==================================================
// LOGOUT BUTTON
// ==================================================

function initializeLogout() {

    document.querySelectorAll(
        "[data-logout]"
    ).forEach(button => {

        button.addEventListener("click", async () => {

            setLoading(
                button,
                true,
                "Signing out..."
            );

            let confirmed = true;

            try {

                // Existing logout() handles notification
                // cleanup and server token blacklisting.

                await logout();

            } catch {

                confirmed = false;

            } finally {

                clearSession();

                window.location.replace(

                    confirmed

                        ? "/login/?logout=1"

                        : "/login/?logout=local"

                );

            }

        });

    });

}


// ==================================================
// LOGIN PAGE MESSAGES
// ==================================================

function initializeLoginMessages() {

    const params = new URLSearchParams(
        window.location.search
    );

    const message = document.getElementById(
        "authMessage"
    );

    if (params.get("registered") === "1") {

        showMessage(

            message,

            "Account created successfully. Please sign in.",

            "success"

        );

    } else if (params.get("logout") === "1") {

        showMessage(

            message,

            "You have been signed out.",

            "success"

        );

    } else if (params.get("logout") === "local") {

        showMessage(

            message,

            "Local session cleared. Server token revocation could not be confirmed.",

            "warning"

        );

    } else if (params.get("expired") === "1") {

        showMessage(

            message,

            "Your session expired. Please sign in again.",

            "warning"

        );

    }

}


// ==================================================
// APPLICATION INITIALIZATION
// ==================================================

document.addEventListener(

    "DOMContentLoaded",

    async () => {

        const page = document.body.dataset.page;

        const expectedRole =
            document.body.dataset.role || "";

        const protectedPage =
            PROTECTED_PAGES.includes(page);

        const guestPage =
            ["login", "register"].includes(page);

        try {

            initializeNavbar();

            initializePasswordToggles();

            initializeLogout();

            let user = null;


            // ======================================
            // PROTECTED PAGES
            // ======================================

            if (protectedPage) {

                user = await requireAuth(expectedRole);

                if (!user) {

                    return;

                }

                updateNavigation(user);


                // ==================================
                // ROLE-BASED DASHBOARD
                // ==================================

                if (page === "dashboard") {

                    if (!expectedRole) {

                        redirectToDashboard(user);

                        return;

                    }

                    const { initializeDashboard } =
                        await import(
                            "./modules/dashboard.js"
                        );

                    document.getElementById(
                        "protectedContent"
                    ).hidden = false;

                    const loading =
                        document.getElementById(
                            "pageLoading"
                        );

                    if (loading) {

                        loading.hidden = true;

                    }

                    await initializeDashboard(user);

                }


                // ==================================
                // ACCOUNT PROFILE
                // ==================================

                if (page === "profile") {

                    initializeProfile(user);

                }


                // ==================================
                // PHASE 16E - BLOOD REQUESTS
                // ==================================

                if (page === "blood-requests") {

                    const { initializeBloodRequests } =
                        await import(
                            "./modules/blood_requests.js"
                        );

                    document.getElementById(
                        "protectedContent"
                    ).hidden = false;

                    const loading =
                        document.getElementById(
                            "pageLoading"
                        );

                    if (loading) {

                        loading.hidden = true;

                    }

                    await initializeBloodRequests(user);

                }


                // ==================================
                // PHASE 16F - SMART DONOR MATCHING
                // ==================================

                if (page === "donor-matching") {

                    document.getElementById(
                        "protectedContent"
                    ).hidden = false;

                    const loading =
                        document.getElementById(
                            "pageLoading"
                        );

                    if (loading) {

                        loading.hidden = true;

                    }

                    await initializeDonorMatching(user);

                }


                // ==================================
                // PHASE 16G - BLOOD INVENTORY
                // ==================================

                if (page === "inventory") {

                    document.getElementById(
                        "protectedContent"
                    ).hidden = false;

                    const loading =
                        document.getElementById(
                            "pageLoading"
                        );

                    if (loading) {

                        loading.hidden = true;

                    }

                    await initializeInventory(user);

                }


                // ==================================
                // PHASE 16G - BLOOD STOCK SEARCH
                // ==================================

                if (page === "stock-search") {

                    document.getElementById(
                        "protectedContent"
                    ).hidden = false;

                    const loading =
                        document.getElementById(
                            "pageLoading"
                        );

                    if (loading) {

                        loading.hidden = true;

                    }

                    await initializeStockSearch(user);

                }


                // ==================================
                // DISPLAY AUTHENTICATED CONTENT
                // ==================================

                document.getElementById(
                    "protectedContent"
                ).hidden = false;


                // ==================================
                // PHASE 16I - NOTIFICATION COUNTER
                // ==================================

                // Start after the role-based navigation
                // and notification badges are rendered.

                if (user && hasSession()) {

                    startNotificationCounter();

                }

            }


            // ======================================
            // PUBLIC AND GUEST PAGES
            // ======================================

            else {

                if (hasSession()) {

                    try {

                        user = await getCurrentUser();

                    } catch (error) {

                        if (
                            [400, 401, 403].includes(
                                error.status
                            )
                        ) {

                            stopNotificationCounter();

                            clearSession();

                        } else {

                            throw error;

                        }

                    }

                }

                updateNavigation(user);


                // ==================================
                // REDIRECT AUTHENTICATED GUESTS
                // ==================================

                if (guestPage && user) {

                    redirectToDashboard(user);

                    return;

                }


                // ==================================
                // PHASE 16I - AUTHENTICATED NAVIGATION
                // ==================================

                if (user && hasSession()) {

                    startNotificationCounter();

                }


                // ==================================
                // LOGIN PAGE
                // ==================================

                if (page === "login") {

                    initializeLoginMessages();

                    initializeLogin();

                }


                // ==================================
                // REGISTRATION PAGE
                // ==================================

                if (page === "register") {

                    initializeRegistration();

                }

            }

        } catch (error) {

            // ======================================
            // CENTRALIZED ERROR HANDLING
            // ======================================

            if (!hasSession()) {

                stopNotificationCounter();

            }

            showMessage(

                document.getElementById(
                    "globalMessage"
                ),

                error.message,

                "danger"

            );

        } finally {

            // ======================================
            // PAGE LOADING CLEANUP
            // ======================================

            const loading =
                document.getElementById(
                    "pageLoading"
                );

            if (loading) {

                loading.hidden = true;

            }

        }

    }

);
