"use strict";

import {
    getUnreadCount
} from "./communications-api.js";

import {
    hasSession
} from "../api.js";


// ==================================================
// CONFIGURATION AND STATE
// ==================================================

const REFRESH_INTERVAL = 30000;

let timer = null;

let pending = null;

let generation = 0;

let refreshQueued = false;

let running = false;


// ==================================================
// RENDER NOTIFICATION COUNT
// ==================================================

function renderCount(count) {

    document.querySelectorAll(
        "[data-notification-count]"
    ).forEach(node => {

        node.textContent =
            count > 99 ? "99+" : String(count);

        node.hidden = count === 0;

        node.setAttribute(
            "aria-label",
            `${count} unread notifications`
        );

    });

    document.dispatchEvent(

        new CustomEvent(

            "bloodlink:notification-count",

            {
                detail: { count }
            }

        )

    );

}


// ==================================================
// CHECK POLLING AVAILABILITY
// ==================================================

function canPoll() {

    return (

        running &&

        hasSession() &&

        !document.hidden

    );

}


// ==================================================
// STOP POLLING TIMER
// ==================================================

function stopPollingTimer() {

    if (timer !== null) {

        window.clearInterval(timer);

        timer = null;

    }

}


// ==================================================
// START POLLING TIMER
// ==================================================

function startPollingTimer() {

    // Never create a second polling interval.

    if (
        timer !== null ||
        !canPoll()
    ) {

        return;

    }

    timer = window.setInterval(

        refreshNotificationCount,

        REFRESH_INTERVAL

    );

}


// ==================================================
// REFRESH NOTIFICATION COUNT
// ==================================================

export async function refreshNotificationCount() {

    // Do not poll public pages, expired sessions,
    // stopped counters or hidden browser tabs.

    if (!canPoll()) {

        return;

    }

    // Prevent overlapping requests, including
    // requests remaining from a previous session.

    if (pending) {

        refreshQueued = true;

        return pending;

    }

    const currentGeneration = generation;

    refreshQueued = false;

    const request = (async () => {

        try {

            const count = await getUnreadCount();

            // Validate the unread count.

            if (
                !Number.isSafeInteger(count) ||
                count < 0
            ) {

                throw new Error(

                    "Invalid unread notification count."

                );

            }

            // Ignore responses from previous sessions
            // and stopped or hidden counters.

            if (
                canPoll() &&
                currentGeneration === generation
            ) {

                renderCount(count);

            }

        } catch (error) {

            // Background failures must not replace
            // a valid count with a false zero.

            if (
                canPoll() &&
                currentGeneration === generation
            ) {

                console.warn(

                    "Notification count refresh failed."

                );

            }

        }

    })();

    pending = request;

    try {

        await request;

    } finally {

        // Only the active request may clear
        // the pending request reference.

        if (pending === request) {

            pending = null;

            // A new session may have requested a refresh
            // while the previous request was finishing.

            if (
                canPoll() &&
                refreshQueued
            ) {

                refreshQueued = false;

                const queuedGeneration = generation;

                queueMicrotask(() => {

                    if (
                        canPoll() &&
                        queuedGeneration === generation
                    ) {

                        refreshNotificationCount();

                    }

                });

            }

        }

    }

}


// ==================================================
// BROWSER VISIBILITY
// ==================================================

function handleVisibility() {

    if (!running) {

        return;

    }

    // Completely suspend the interval while hidden.

    if (document.hidden) {

        stopPollingTimer();

        return;

    }

    // Do not restart polling for an expired session.

    if (!hasSession()) {

        stopNotificationCounter();

        return;

    }

    // Restart a single interval when visible again.

    startPollingTimer();

    // Refresh immediately after returning to the tab.

    refreshNotificationCount();

}


// ==================================================
// SESSION EXPIRATION
// ==================================================

function handleSessionExpired() {

    stopNotificationCounter();

}


// ==================================================
// START NOTIFICATION COUNTER
// ==================================================

export function startNotificationCounter() {

    // Prevent duplicate timers and unauthorized
    // notification requests.

    if (
        running ||
        !hasSession()
    ) {

        return;

    }

    generation++;

    running = true;

    refreshQueued = false;

    document.addEventListener(

        "visibilitychange",

        handleVisibility

    );

    document.addEventListener(

        "bloodlink:notifications-changed",

        refreshNotificationCount

    );

    window.addEventListener(

        "bloodlink:session-expired",

        handleSessionExpired

    );

    // Only start polling when the document is visible.

    startPollingTimer();

    // Load the current unread count immediately
    // when polling is available.

    refreshNotificationCount();

}


// ==================================================
// STOP NOTIFICATION COUNTER
// ==================================================

export function stopNotificationCounter() {

    // Invalidate responses from the previous session.

    generation++;

    running = false;

    refreshQueued = false;

    // Do not clear pending here.
    //
    // An existing network request must finish before
    // another notification request can begin.
    //
    // The generation identifier prevents its response
    // from being rendered into a different session.

    stopPollingTimer();

    document.removeEventListener(

        "visibilitychange",

        handleVisibility

    );

    document.removeEventListener(

        "bloodlink:notifications-changed",

        refreshNotificationCount

    );

    window.removeEventListener(

        "bloodlink:session-expired",

        handleSessionExpired

    );

    // Clear notification information from the UI.

    renderCount(0);

}


// ==================================================
// NOTIFICATION CHANGE EVENT
// ==================================================

export function notifyNotificationChange() {

    document.dispatchEvent(

        new Event(

            "bloodlink:notifications-changed"

        )

    );

}