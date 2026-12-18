"use strict";

import { apiRequest } from "../api.js";

import {
    showMessage,
    clearMessage,
    setLoading
} from "../ui.js";

import {
    DASHBOARD_CONFIG
} from "./dashboard_config.js";

import {
    initializeRoleProfile
} from "./role_profile.js";


// ==================================================
// HELPERS
// ==================================================

function byId(id) {

    return document.getElementById(id);

}


function unwrap(response, ...keys) {

    for (const key of keys) {

        if (response?.[key] != null) {

            return response[key];

        }

    }

    return response;

}


function getItems(response) {

    if (Array.isArray(response)) {

        return response;

    }

    if (Array.isArray(response?.results)) {

        return response.results;

    }

    if (Array.isArray(response?.notifications)) {

        return response.notifications;

    }

    if (Array.isArray(response?.donations)) {

        return response.donations;

    }

    return null;

}


function getCount(response) {

    if (Number.isInteger(response?.count)) {

        return response.count;

    }

    return getItems(response)?.length ?? null;

}


function formatValue(value) {

    if (value === null || value === undefined) {

        return "Unavailable";

    }

    if (typeof value === "number") {

        return value.toLocaleString("en-IN");

    }

    return String(value);

}


function formatDate(value) {

    if (!value) {

        return "";

    }

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) {

        return "";

    }

    return date.toLocaleDateString("en-IN", {

        day: "numeric",

        month: "short",

        year: "numeric"

    });

}


// ==================================================
// STATISTICS CARDS
// ==================================================

function renderStats(stats) {

    const container = byId("dashboardStats");

    container.replaceChildren();

    stats.forEach(stat => {

        const card = document.createElement("article");

        card.className = "dashboard-stat";

        const iconBox = document.createElement("div");

        iconBox.className = "stat-icon";

        const icon = document.createElement("i");

        icon.className = `bi bi-${stat.icon}`;

        icon.setAttribute("aria-hidden", "true");

        iconBox.append(icon);

        const value = document.createElement("div");

        value.className = "stat-value";

        value.textContent = formatValue(stat.value);

        const label = document.createElement("div");

        label.className = "stat-label";

        label.textContent = stat.label;


        // ==========================================
        // PHASE 16I - LIVE NOTIFICATION STATISTIC
        // ==========================================

        if (stat.label === "Unread Notifications") {

            value.setAttribute(
                "data-dashboard-notification-count",
                ""
            );

        }

        card.append(iconBox, value, label);

        container.append(card);

    });

}


// ==================================================
// EMPTY STATES
// ==================================================

function renderEmpty(container, message) {

    const empty = document.createElement("div");

    empty.className = "dashboard-empty";

    const icon = document.createElement("i");

    icon.className = "bi bi-inbox";

    const text = document.createElement("p");

    text.textContent = message;

    empty.append(icon, text);

    container.replaceChildren(empty);

}


// ==================================================
// RECENT ACTIVITY
// ==================================================

function renderActivity(container, items, mapper) {

    if (!items) {

        renderEmpty(
            container,
            "Activity could not be loaded."
        );

        return;

    }

    if (!items.length) {

        renderEmpty(
            container,
            "No recent activity."
        );

        return;

    }

    container.replaceChildren();

    items.slice(0, 5).forEach(item => {

        const data = mapper(item);

        const row = document.createElement("article");

        row.className = "activity-item";

        const title = document.createElement("strong");

        title.textContent = data.title || "Activity";

        const description = document.createElement("p");

        description.textContent = data.description || "";

        const date = document.createElement("small");

        date.textContent = formatDate(data.date);

        row.append(title, description, date);

        container.append(row);

    });

}


// ==================================================
// NAVIGATION
// ==================================================

function createAction(item, sidebar = false) {

    const element = document.createElement(

        item.upcoming ? "button" : "a"

    );

    element.className = sidebar

        ? "sidebar-link"

        : "quick-action";

    const icon = document.createElement("i");

    icon.className = `bi bi-${item.icon}`;

    icon.setAttribute("aria-hidden", "true");

    element.append(

        icon,

        document.createTextNode(item.label)

    );


    // ==============================================
    // PHASE 16I - UNREAD NOTIFICATION BADGE
    // ==============================================

    if (

        sidebar &&

        !item.upcoming &&

        item.target === "/notifications/"

    ) {

        const badge = document.createElement("span");

        badge.className = "notification-nav-badge";

        badge.setAttribute(

            "data-notification-count",

            ""

        );

        badge.setAttribute(

            "aria-label",

            "0 unread notifications"

        );

        badge.textContent = "0";

        badge.hidden = true;

        element.append(badge);

    }


    // ==============================================
    // EXISTING UPCOMING FEATURE HANDLING
    // ==============================================

    if (item.upcoming) {

        element.type = "button";

        element.addEventListener("click", () => {

            showMessage(

                byId("dashboardMessage"),

                `${item.label} will be available in Phase ${item.upcoming}.`,

                "info"

            );

            byId("dashboardMessage").scrollIntoView({

                block: "nearest"

            });

        });

    } else {

        element.href = item.target;

    }

    return element;

}


function renderNavigation(config) {

    const navigation = byId("sidebarNavigation");

    const actions = byId("quickActions");

    navigation.replaceChildren();

    actions.replaceChildren();

    config.navigation.forEach((item, index) => {

        const link = createAction(item, true);

        if (index === 0) {

            link.classList.add("active");

        }

        link.addEventListener("click", () => {

            navigation.querySelectorAll(".sidebar-link")

                .forEach(element => {

                    element.classList.remove("active");

                });

            link.classList.add("active");

        });

        navigation.append(link);

    });

    config.actions.forEach(item => {

        actions.append(

            createAction(item)

        );

    });

}


// ==================================================
// PHASE 16I - LIVE NOTIFICATION COUNT
// ==================================================

function updateDashboardNotificationCount(count) {

    if (

        !Number.isSafeInteger(count) ||

        count < 0

    ) {

        return;

    }

    const notificationCount = byId("notificationCount");

    if (notificationCount) {

        notificationCount.textContent =

            count > 99

                ? "99+"

                : String(count);

    }


    // Update the dashboard statistics card without
    // hiding the card when the unread count is zero.

    document.querySelectorAll(

        "[data-dashboard-notification-count]"

    ).forEach(element => {

        element.textContent = formatValue(count);

    });

}


function handleNotificationCount(event) {

    updateDashboardNotificationCount(

        event.detail?.count

    );

}


function initializeNotificationUpdates() {

    // Prevent duplicate registration if the dashboard
    // is initialized more than once.

    document.removeEventListener(

        "bloodlink:notification-count",

        handleNotificationCount

    );

    document.addEventListener(

        "bloodlink:notification-count",

        handleNotificationCount

    );

}


// ==================================================
// MOBILE SIDEBAR
// ==================================================

function initializeSidebar() {

    const sidebar = byId("dashboardSidebar");

    const toggle = byId("sidebarToggle");

    const overlay = byId("sidebarOverlay");

    const mobile = window.matchMedia(

        "(max-width: 991px)"

    );


    function closeSidebar(restoreFocus = false) {

        sidebar.classList.remove("open");

        overlay.hidden = true;

        toggle.setAttribute(

            "aria-expanded",

            "false"

        );

        sidebar.inert = mobile.matches;

        if (restoreFocus && mobile.matches) {

            toggle.focus();

        }

    }


    function openSidebar() {

        sidebar.inert = false;

        sidebar.classList.add("open");

        overlay.hidden = false;

        toggle.setAttribute(

            "aria-expanded",

            "true"

        );

        sidebar.querySelector("a")?.focus();

    }


    toggle.addEventListener("click", () => {

        if (sidebar.classList.contains("open")) {

            closeSidebar(true);

        } else {

            openSidebar();

        }

    });


    overlay.addEventListener("click", () => {

        closeSidebar(true);

    });


    sidebar.querySelectorAll("a").forEach(link => {

        link.addEventListener("click", () => {

            if (mobile.matches) {

                closeSidebar(true);

            }

        });

    });


    document.addEventListener("keydown", event => {

        if (

            event.key === "Escape" &&

            sidebar.classList.contains("open")

        ) {

            closeSidebar(true);

        }

    });


    mobile.addEventListener("change", () => {

        closeSidebar();

    });


    closeSidebar();

}


// ==================================================
// DASHBOARD DATA LOADING
// ==================================================

async function loadDashboardData(user) {

    const errors = [];


    async function read(endpoint, allowMissing = false) {

        try {

            return await apiRequest(endpoint);

        } catch (error) {

            if (

                allowMissing &&

                error.status === 404

            ) {

                return null;

            }

            errors.push({

                endpoint,

                message: error.message

            });

            return null;

        }

    }


    // ==============================================
    // NOTIFICATION SUMMARY AND RECENT NOTIFICATIONS
    // ==============================================

    const [

        unreadResponse,

        notificationsResponse

    ] = await Promise.all([

        read("blood/notifications/unread-count/"),

        read("blood/notifications/?ordering=-created_at")

    ]);


    const unreadCount =

        unreadResponse?.unread_count ??

        unreadResponse?.count ??

        null;


    byId("notificationCount").textContent =

        unreadCount === null

            ? "—"

            : unreadCount > 99

                ? "99+"

                : String(unreadCount);


    renderActivity(

        byId("notificationList"),

        getItems(notificationsResponse),

        item => ({

            title: item.title,

            description: item.message,

            date: item.created_at

        })

    );


    const notificationStat = {

        label: "Unread Notifications",

        value: unreadCount,

        icon: "bell"

    };


    let stats = [];

    let activity = null;

    let activityMapper = item => ({

        title: `${item.blood_group || ""} Blood Request`,

        description: item.status || "",

        date: item.created_at

    });


    // ==============================================
    // DONOR DASHBOARD
    // ==============================================

    if (user.role === "Donor") {

        const [

            profileResponse,

            donationsResponse,

            requestsResponse

        ] = await Promise.all([

            read("blood/donors/me/", true),

            read("blood/donors/me/donations/", true),

            read("blood/requests/")

        ]);


        const profile = unwrap(

            profileResponse,

            "donor_profile",

            "profile",

            "donor"

        );


        stats = [

            {

                label: "Donation Records",

                value: getCount(donationsResponse),

                icon: "heart-pulse"

            },

            {

                label: "Availability",

                value: profile

                    ? profile.is_available

                        ? "Available"

                        : "Unavailable"

                    : "Not configured",

                icon: "toggle-on"

            },

            {

                label: "Visible Blood Requests",

                value: getCount(requestsResponse),

                icon: "droplet"

            },

            notificationStat

        ];


        byId("activityTitle").textContent =

            "Recent Donations";


        activity = getItems(donationsResponse);


        activityMapper = item => ({

            title: `${item.blood_group || ""} Donation`,

            description:

                `${item.status || ""} · ${item.units_donated ?? "—"} unit(s)`,

            date: item.donation_date

        });

    }


    // ==============================================
    // REQUESTER DASHBOARD
    // ==============================================

    else if (user.role === "Requester") {

        const [

            requests,

            pending,

            completed

        ] = await Promise.all([

            read("blood/requests/me/"),

            read("blood/requests/?status=Pending"),

            read("blood/requests/?status=Completed")

        ]);


        stats = [

            {

                label: "My Request Records",

                value: getCount(requests),

                icon: "droplet"

            },

            {

                label: "Pending Requests",

                value: getCount(pending),

                icon: "hourglass-split"

            },

            {

                label: "Completed Requests",

                value: getCount(completed),

                icon: "check-circle"

            },

            notificationStat

        ];


        byId("activityTitle").textContent =

            "Recent Blood Requests";


        activity = getItems(requests);

    }


    // ==============================================
    // HOSPITAL AND BLOOD BANK
    // ==============================================

    else if (

        ["Hospital", "Blood Bank"].includes(user.role)

    ) {

        const requests = await read(

            "blood/requests/"

        );


        let inventory = null;

        let donations = null;


        if (user.is_verified) {

            const responses = await Promise.all([

                read("blood/inventory/summary/"),

                read("blood/donations/summary/")

            ]);


            inventory = unwrap(

                responses[0],

                "summary",

                "inventory"

            );


            donations = unwrap(

                responses[1],

                "summary",

                "donations"

            );

        }


        stats = [

            {

                label: "Accessible Blood Requests",

                value: getCount(requests),

                icon: "droplet"

            },

            {

                label: "Available Blood Units",

                value: user.is_verified

                    ? inventory?.available_units ??

                      inventory?.total_available_units ??

                      null

                    : "Verify first",

                icon: "boxes"

            },

            {

                label: "Completed Donations",

                value: user.is_verified

                    ? donations?.completed_donations ?? null

                    : "Verify first",

                icon: "heart-pulse"

            },

            notificationStat

        ];


        byId("activityTitle").textContent =

            "Recent Blood Requests";


        activity = getItems(requests);

    }


    // ==============================================
    // ADMIN DASHBOARD
    // ==============================================

    else if (user.role === "ADMIN") {

        const response = await read(

            "blood/admin/dashboard/"

        );


        const dashboard = unwrap(

            response,

            "dashboard",

            "statistics"

        );


        stats = [

            {

                label: "Registered Users",

                value: dashboard?.users?.total_users,

                icon: "people"

            },

            {

                label: "Verified Donors",

                value: dashboard?.donors?.verified_donors,

                icon: "person-check"

            },

            {

                label: "Active Blood Requests",

                value:

                    dashboard?.blood_requests?.active_requests,

                icon: "droplet"

            },

            {

                label: "Pending Reports",

                value:

                    dashboard?.reports?.pending_reports,

                icon: "flag"

            },

            notificationStat

        ];


        const requests = await read(

            "blood/requests/?ordering=-created_at"

        );


        activity = getItems(requests);


        byId("activityTitle").textContent =

            "Recent Platform Requests";

    }


    // ==============================================
    // RENDER DASHBOARD STATISTICS
    // ==============================================

    renderStats(stats);


    renderActivity(

        byId("activityList"),

        activity,

        activityMapper

    );


    // ==============================================
    // PHASE 16I - INITIAL NOTIFICATION BADGE
    // ==============================================

    if (

        Number.isSafeInteger(unreadCount) &&

        unreadCount >= 0

    ) {

        document.querySelectorAll(

            "[data-notification-count]"

        ).forEach(element => {

            element.textContent =

                unreadCount > 99

                    ? "99+"

                    : String(unreadCount);

            element.hidden = unreadCount === 0;

            element.setAttribute(

                "aria-label",

                `${unreadCount} unread notifications`

            );

        });

        updateDashboardNotificationCount(unreadCount);

    }


    // ==============================================
    // PARTIAL DATA LOADING ERRORS
    // ==============================================

    if (errors.length) {

        showMessage(

            byId("dashboardMessage"),

            "Some dashboard information could not be loaded. Use Refresh to try again.",

            "warning"

        );

    }

}


// ==================================================
// INITIALIZE DASHBOARD
// ==================================================

export async function initializeDashboard(user) {

    const config = DASHBOARD_CONFIG[user.role];

    if (!config) {

        throw new Error(

            "Unsupported dashboard role."

        );

    }


    // ==============================================
    // DASHBOARD ACCOUNT INFORMATION
    // ==============================================

    byId("dashboardTitle").textContent = config.title;


    byId("dashboardUsername").textContent =

        user.first_name || user.username;


    byId("dashboardDescription").textContent =

        config.description;


    byId("dashboardRole").textContent = user.role;


    byId("dashboardVerification").textContent =

        user.is_verified

            ? "Verified Account"

            : "Not Verified";


    byId("sidebarUsername").textContent = user.username;


    byId("sidebarRole").textContent = user.role;


    // ==============================================
    // ROLE-BASED NAVIGATION
    // ==============================================

    renderNavigation(config);

    initializeSidebar();


    // ==============================================
    // PHASE 16I - LIVE NOTIFICATION UPDATES
    // ==============================================

    initializeNotificationUpdates();


    // ==============================================
    // ACCOUNT VERIFICATION NOTICE
    // ==============================================

    if (

        !user.is_verified &&

        ["Donor", "Hospital", "Blood Bank"].includes(user.role)

    ) {

        byId("verificationNotice").hidden = false;


        byId("verificationMessage").textContent =

            "Complete your role profile and contact the administrator for verification. Some features remain restricted until verification.";

    }


    // ==============================================
    // PHASE 16I - NOTIFICATION CENTER SHORTCUT
    // ==============================================

    byId("notificationShortcut").addEventListener(

        "click",

        event => {

            event.preventDefault();

            window.location.assign("/notifications/");

        }

    );


    // ==============================================
    // DASHBOARD REFRESH
    // ==============================================

    const refreshButton = byId("refreshDashboard");

    let refreshing = false;


    async function refresh() {

        if (refreshing) {

            return;

        }

        refreshing = true;


        clearMessage(

            byId("dashboardMessage")

        );


        setLoading(

            refreshButton,

            true,

            "Loading..."

        );


        try {

            await loadDashboardData(user);

        } catch (error) {

            showMessage(

                byId("dashboardMessage"),

                error.message

            );

        } finally {

            refreshing = false;

            setLoading(refreshButton, false);

        }

    }


    refreshButton.addEventListener(

        "click",

        refresh

    );


    window.addEventListener(

        "bloodlink:dashboard-refresh",

        refresh

    );


    // ==============================================
    // INITIAL LOADING STATE
    // ==============================================

    renderStats([

        {

            label: "Dashboard Statistics",

            value: "Loading...",

            icon: "hourglass-split"

        }

    ]);


    // ==============================================
    // LOAD DASHBOARD AND ROLE PROFILE
    // ==============================================

    await Promise.all([

        refresh(),

        config.profileType

            ? initializeRoleProfile(config.profileType)

            : Promise.resolve()

    ]);

}