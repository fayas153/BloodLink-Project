"use strict";

import { apiRequest } from "../api.js";

import {

    showMessage,
    clearMessage,
    setLoading

} from "../ui.js";


// ==================================================
// EDITABLE PROFILE FIELDS
// ==================================================

const EDITABLE_FIELDS = [

    "first_name",

    "last_name",

    "phone",

    "address",

    "city",

    "district",

    "state",

    "pincode"

];


// ==================================================
// DISPLAY PROFILE
// ==================================================

function displayProfile(user) {

    const form = document.getElementById(
        "profileForm"
    );

    document.getElementById(
        "profileUsername"
    ).textContent = user.username;

    document.getElementById(
        "profileRole"
    ).textContent = user.role;

    const verification = document.getElementById(
        "profileVerification"
    );

    verification.textContent = user.is_verified

        ? "Verified account"

        : "Not verified";

    verification.className = user.is_verified

        ? "text-success fw-semibold"

        : "text-warning fw-semibold";

    document.getElementById(
        "username"
    ).value = user.username || "";

    document.getElementById(
        "email"
    ).value = user.email || "";

    EDITABLE_FIELDS.forEach(field => {

        form.elements[field].value = user[field] ?? "";

    });

    const avatar = document.getElementById(
        "profileAvatar"
    );

    const placeholder = document.getElementById(
        "profileAvatarPlaceholder"
    );

    avatar.hidden = true;

    placeholder.hidden = false;

    avatar.removeAttribute("src");

    if (user.profile_picture) {

        try {

            const url = new URL(

                user.profile_picture,

                window.location.origin

            );

            if (
                url.origin === window.location.origin &&
                ["http:", "https:"].includes(url.protocol)
            ) {

                avatar.src = url.href;

                avatar.hidden = false;

                placeholder.hidden = true;

            }

        } catch {

            // Keep the default avatar.

        }

    }

}


// ==================================================
// PROFILE UPDATE
// ==================================================

export function initializeProfile(user) {

    const form = document.getElementById(
        "profileForm"
    );

    if (!form) {

        return;

    }

    displayProfile(user);

    const message = document.getElementById(
        "profileMessage"
    );

    const button = form.querySelector(
        'button[type="submit"]'
    );

    form.addEventListener("submit", async event => {

        event.preventDefault();

        clearMessage(message);

        if (!form.reportValidity()) {

            return;

        }

        const data = new FormData();

        EDITABLE_FIELDS.forEach(field => {

            data.append(

                field,

                form.elements[field].value.trim()

            );

        });

        const file = form.elements
            .profile_picture.files[0];

        // ==========================================
        // PROFILE PICTURE VALIDATION
        // ==========================================

        if (file) {

            const allowedTypes = [

                "image/jpeg",

                "image/png",

                "image/webp"

            ];

            if (!allowedTypes.includes(file.type)) {

                showMessage(

                    message,

                    "Select a JPEG, PNG or WebP image."

                );

                return;

            }

            if (file.size > 2 * 1024 * 1024) {

                showMessage(

                    message,

                    "Profile picture must not exceed 2 MB."

                );

                return;

            }

            data.append("profile_picture", file);

        }

        // ==========================================
        // LOADING STATE
        // ==========================================

        setLoading(

            button,

            true,

            "Saving changes..."

        );

        try {

            // ======================================
            // UPDATE PROFILE API
            // ======================================

            const response = await apiRequest(

                "auth/profile/",

                {

                    method: "PATCH",

                    body: data

                }

            );

            // ======================================
            // NORMALIZE PROFILE RESPONSE
            // ======================================

            const updatedUser = response?.user ?? response;

            if (

                !updatedUser ||

                typeof updatedUser !== "object" ||

                !updatedUser.username ||

                !updatedUser.role

            ) {

                throw new Error(

                    "Invalid profile update response."

                );

            }

            // ======================================
            // DISPLAY UPDATED PROFILE
            // ======================================

            displayProfile(updatedUser);

            form.elements.profile_picture.value = "";

            showMessage(

                message,

                "Profile updated successfully.",

                "success"

            );

        } catch (error) {

            showMessage(

                message,

                error.message

            );

        } finally {

            setLoading(button, false);

        }

    });

}