"use strict";


// ==================================================
// API CONFIGURATION
// ==================================================

const API_ROOT = "/api/";

const LEGACY_REFRESH_KEY = "bloodlink.refresh";

const SESSION_KEY = "bloodlink.browser-session";

const SESSION_LOCK = "bloodlink-auth-session";

let accessToken = null;

let refreshPromise = null;

let refreshVersion = null;

let sessionVersion = 0;

let logoutPending = false;

let activeMarker = localStorage.getItem(SESSION_KEY);


// Remove the old browser refresh token.

sessionStorage.removeItem(LEGACY_REFRESH_KEY);


// ==================================================
// API ERROR
// ==================================================

export class APIError extends Error {

    constructor(message, status = 0, data = null) {

        super(message);

        this.name = "APIError";

        this.status = status;

        this.data = data;

    }

}


// ==================================================
// TOKEN MANAGEMENT
// ==================================================

export function getRefreshToken() {

    // Retained for compatibility.
    // HttpOnly refresh cookies cannot be read by JS.

    return null;

}


export function hasSession() {

    return Boolean(

        !logoutPending &&

        activeMarker &&

        activeMarker === localStorage.getItem(
            SESSION_KEY
        )

    );

}


export function setTokens(access) {

    if (
        typeof access !== "string" ||
        !access
    ) {

        throw new APIError(
            "Invalid authentication response."
        );

    }

    if (!hasSession()) {

        throw new APIError(
            "Authentication session required.",
            401
        );

    }

    accessToken = access;

    sessionStorage.removeItem(
        LEGACY_REFRESH_KEY
    );

}


function resetLocalState() {

    sessionVersion += 1;

    accessToken = null;

    refreshPromise = null;

    refreshVersion = null;

}


export function clearSession() {

    resetLocalState();

    // Do not remove a newer session created
    // by another browser tab.

    if (
        activeMarker === localStorage.getItem(
            SESSION_KEY
        )
    ) {

        localStorage.removeItem(
            SESSION_KEY
        );

    }

    activeMarker = null;

    sessionStorage.removeItem(
        LEGACY_REFRESH_KEY
    );

}


// ==================================================
// CROSS-TAB SESSION SYNCHRONIZATION
// ==================================================

window.addEventListener(

    "storage",

    event => {

        if (
            event.key !== SESSION_KEY &&
            event.key !== null
        ) {

            return;

        }

        const currentMarker = localStorage.getItem(
            SESSION_KEY
        );

        if (currentMarker === activeMarker) {

            return;

        }

        resetLocalState();

        activeMarker = currentMarker;

        window.dispatchEvent(

            new Event(
                "bloodlink:session-expired"
            )

        );

        // Reload to remove previous account data.

        window.location.reload();

    }

);


// ==================================================
// SESSION VERSION VALIDATION
// ==================================================

function ensureSessionVersion(version) {

    if (
        version !== sessionVersion ||
        !hasSession()
    ) {

        throw new APIError(
            "Session changed.",
            401
        );

    }

}


// ==================================================
// ERROR MESSAGE EXTRACTION
// ==================================================

export function errorMessage(data) {

    if (typeof data === "string") {

        return data;

    }

    if (Array.isArray(data)) {

        return data.map(errorMessage).join(" ");

    }

    if (data && typeof data === "object") {

        return Object.entries(data)

            .map(([key, value]) => {

                const message = errorMessage(value);

                if (
                    key === "detail" ||
                    key === "message" ||
                    key === "msg" ||
                    key === "non_field_errors"
                ) {

                    return message;

                }

                return `${key.replaceAll("_", " ")}: ${message}`;

            })

            .join(" ");

    }

    return "Unable to complete the request.";

}


// ==================================================
// LOW-LEVEL API REQUEST
// ==================================================

async function sendRequest(

    endpoint,

    options = {},

    token = null

) {

    const url = new URL(

        API_ROOT + endpoint.replace(/^\/+/, ""),

        window.location.origin

    );

    if (
        url.origin !== window.location.origin ||
        !url.pathname.startsWith(API_ROOT)
    ) {

        throw new APIError(
            "Invalid API endpoint."
        );

    }

    const headers = new Headers(
        options.headers || {}
    );

    headers.set(
        "Accept",
        "application/json"
    );

    if (token) {

        headers.set(

            "Authorization",

            `Bearer ${token}`

        );

    } else {

        headers.delete("Authorization");

    }

    let body = options.body;

    if (
        body !== undefined &&
        body !== null &&
        !(body instanceof FormData)
    ) {

        headers.set(

            "Content-Type",

            "application/json"

        );

        // Preserve already serialized JSON bodies.

        if (typeof body !== "string") {

            body = JSON.stringify(body);

        }

    }

    let response;

    try {

        response = await fetch(url, {

            ...options,

            headers,

            body,

            credentials: "same-origin",

            cache: "no-store",

            redirect: "error"

        });

    } catch {

        throw new APIError(

            "Unable to connect to BloodLink. Check your connection."

        );

    }

    let data = null;

    if (response.status !== 204) {

        const contentType =

            response.headers.get("content-type") || "";

        if (contentType.includes("application/json")) {

            try {

                data = await response.json();

            } catch {

                throw new APIError(

                    "Invalid server response.",

                    response.status

                );

            }

        } else if (response.ok) {

            throw new APIError(

                "Unexpected server response.",

                response.status

            );

        }

    }

    if (!response.ok) {

        throw new APIError(

            data

                ? errorMessage(data)

                : `Request failed (${response.status}).`,

            response.status,

            data

        );

    }

    return data;

}


// ==================================================
// CSRF TOKEN MANAGEMENT
// ==================================================

async function getCSRFToken() {

    const data = await sendRequest(

        "auth/browser/csrf/"

    );

    if (
        typeof data?.csrf_token !== "string" ||
        !data.csrf_token
    ) {

        throw new APIError(

            "Unable to initialize secure authentication."

        );

    }

    return data.csrf_token;

}


// ==================================================
// COOKIE AUTHENTICATION REQUEST
// ==================================================

async function browserPost(

    endpoint,

    body = {}

) {

    const csrfToken = await getCSRFToken();

    return sendRequest(

        endpoint,

        {

            method: "POST",

            headers: {

                "X-CSRFToken": csrfToken

            },

            body

        }

    );

}


// ==================================================
// CROSS-TAB SESSION LOCK
// ==================================================

async function withSessionLock(callback) {

    if (!navigator.locks) {

        throw new APIError(

            "Secure session locking is unavailable. " +
            "Use a supported browser over HTTPS."

        );

    }

    return navigator.locks.request(

        SESSION_LOCK,

        {

            mode: "exclusive"

        },

        callback

    );

}


// ==================================================
// SECURE BROWSER LOGIN
// ==================================================

export async function loginBrowser(credentials) {

    if (logoutPending) {

        throw new APIError(

            "Please wait for logout to finish."

        );

    }

    return withSessionLock(async () => {

        const response = await browserPost(

            "auth/browser/login/",

            {

                username: credentials.username,

                password: credentials.password

            }

        );

        if (
            typeof response?.access_token !== "string" ||
            !response.access_token
        ) {

            throw new APIError(

                "Invalid authentication response."

            );

        }

        // Invalidate pending operations.

        resetLocalState();

        // Store only a non-secret session marker.

        activeMarker = crypto.randomUUID();

        localStorage.setItem(

            SESSION_KEY,

            activeMarker

        );

        accessToken = response.access_token;

        sessionStorage.removeItem(

            LEGACY_REFRESH_KEY

        );

        return response;

    });

}


// ==================================================
// SESSION EXPIRATION
// ==================================================

function expireSession(version = sessionVersion) {

    if (version !== sessionVersion) {

        return;

    }

    clearSession();

    window.dispatchEvent(

        new Event("bloodlink:session-expired")

    );

}


// ==================================================
// REFRESH ACCESS TOKEN
// ==================================================

export async function refreshAccessToken() {

    const version = sessionVersion;

    // Reuse the current session's refresh operation.

    if (
        refreshPromise &&
        refreshVersion === version
    ) {

        return refreshPromise;

    }

    ensureSessionVersion(version);

    const marker = activeMarker;

    const operation = withSessionLock(

        async () => {

            try {

                ensureSessionVersion(version);

                if (
                    marker !== localStorage.getItem(
                        SESSION_KEY
                    )
                ) {

                    throw new APIError(

                        "Session changed.",

                        401

                    );

                }

                // Refresh cookie is sent automatically.

                const data = await browserPost(

                    "auth/browser/refresh/"

                );

                ensureSessionVersion(version);

                if (
                    marker !== localStorage.getItem(
                        SESSION_KEY
                    )
                ) {

                    throw new APIError(

                        "Session changed.",

                        401

                    );

                }

                if (
                    typeof data?.access !== "string" ||
                    !data.access
                ) {

                    throw new APIError(

                        "Invalid authentication response."

                    );

                }

                setTokens(data.access);

                return accessToken;

            } catch (error) {

                if (
                    version === sessionVersion &&
                    marker === localStorage.getItem(
                        SESSION_KEY
                    ) &&
                    [400, 401].includes(error.status)
                ) {

                    expireSession(version);

                }

                throw error;

            }

        }

    );

    refreshPromise = operation;

    refreshVersion = version;

    try {

        return await operation;

    } finally {

        if (refreshPromise === operation) {

            refreshPromise = null;

            refreshVersion = null;

        }

    }

}


// ==================================================
// SECURE BROWSER LOGOUT
// ==================================================

export async function logoutBrowser() {

    if (logoutPending) {

        throw new APIError(

            "Logout is already in progress."

        );

    }

    logoutPending = true;

    const marker = activeMarker;

    // Prevent pending API operations from updating UI.

    resetLocalState();

    try {

        return await withSessionLock(

            async () => {

                if (
                    marker !== localStorage.getItem(
                        SESSION_KEY
                    )
                ) {

                    throw new APIError(

                        "Session changed during logout."

                    );

                }

                // Server must confirm logout.

                await browserPost(

                    "auth/browser/logout/"

                );

                clearSession();

                return true;

            }

        );

    } finally {

        logoutPending = false;

    }

}


// ==================================================
// ENSURE ACCESS TOKEN
// ==================================================

export async function ensureAccessToken() {

    const version = sessionVersion;

    ensureSessionVersion(version);

    // Wait for an existing refresh operation.

    if (
        refreshPromise &&
        refreshVersion === version
    ) {

        await refreshPromise;

    } else if (!accessToken) {

        await refreshAccessToken();

    }

    ensureSessionVersion(version);

    if (!accessToken) {

        throw new APIError(

            "Please sign in.",

            401

        );

    }

    return accessToken;

}


// ==================================================
// AUTHENTICATED API REQUEST
// ==================================================

export async function apiRequest(

    endpoint,

    options = {}

) {

    const {

        auth = true,

        ...requestOptions

    } = options;

    // Public API endpoints.

    if (!auth) {

        return sendRequest(

            endpoint,

            requestOptions

        );

    }

    const version = sessionVersion;

    ensureSessionVersion(version);

    // Obtain the current access token.

    const tokenUsed = await ensureAccessToken();

    ensureSessionVersion(version);

    try {

        const data = await sendRequest(

            endpoint,

            requestOptions,

            tokenUsed

        );

        // Reject stale responses from old sessions.

        ensureSessionVersion(version);

        return data;

    } catch (error) {

        if (error.status !== 401) {

            throw error;

        }

        ensureSessionVersion(version);

        // Avoid unnecessary duplicate refreshes.

        if (accessToken === tokenUsed) {

            await refreshAccessToken();

        }

        ensureSessionVersion(version);

        const retryToken = await ensureAccessToken();

        ensureSessionVersion(version);

        // Retry the original request only once.

        try {

            const data = await sendRequest(

                endpoint,

                requestOptions,

                retryToken

            );

            ensureSessionVersion(version);

            return data;

        } catch (retryError) {

            if (
                retryError.status === 401 &&
                version === sessionVersion &&
                accessToken === retryToken
            ) {

                expireSession(version);

            }

            throw retryError;

        }

    }

}