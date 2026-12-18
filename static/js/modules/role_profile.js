"use strict";

import { apiRequest } from "../api.js";

import {
    showMessage,
    clearMessage,
    setLoading
} from "../ui.js";

import { attachLocationPicker } from "./maps.js";


// ==================================================
// BLOOD GROUPS
// ==================================================

const BLOOD_GROUPS = [

    "A+", "A-",
    "B+", "B-",
    "AB+", "AB-",
    "O+", "O-"

];


// ==================================================
// LOCATION FIELDS
// ==================================================

const LOCATION_FIELDS = [

    {
        name: "latitude",
        label: "Latitude",
        type: "number",
        min: -90,
        max: 90,
        step: "0.000001"
    },

    {
        name: "longitude",
        label: "Longitude",
        type: "number",
        min: -180,
        max: 180,
        step: "0.000001"
    }

];


// ==================================================
// INSTITUTION FIELDS
// ==================================================

const INSTITUTION_FIELDS = [

    {
        name: "contact_person",
        label: "Contact Person",
        required: true,
        maxLength: 150
    },

    {
        name: "emergency_contact",
        label: "Emergency Contact",
        type: "tel",
        required: true,
        maxLength: 15
    },

    {
        name: "website",
        label: "Website",
        type: "url"
    },

    ...LOCATION_FIELDS

];


// ==================================================
// ROLE PROFILE CONFIGURATION
// ==================================================

const PROFILE_CONFIG = {

    donor: {

        title: "Donor Profile",

        detail: "blood/donors/me/",

        create: "blood/donors/",

        update: profile =>
            `blood/donors/${profile.uuid}/`,

        fields: [

            {
                name: "blood_group",
                label: "Blood Group",
                options: BLOOD_GROUPS,
                required: true
            },

            {
                name: "date_of_birth",
                label: "Date of Birth",
                type: "date",
                required: true
            },

            {
                name: "weight",
                label: "Weight (kg)",
                type: "number",
                min: 1,
                max: 999.99,
                step: "0.01",
                required: true
            },

            ...LOCATION_FIELDS,

            {
                name: "receive_emergency_emails",
                label: "Receive emergency blood request emails",
                type: "checkbox"
            }

        ]

    },


    hospital: {

        title: "Hospital Profile",

        detail: "blood/hospitals/me/",

        create: "blood/hospitals/",

        update: () => "blood/hospitals/me/",

        fields: [

            {
                name: "name",
                label: "Hospital Name",
                required: true,
                maxLength: 200,
                immutable: true
            },

            {
                name: "registration_number",
                label: "Registration Number",
                required: true,
                maxLength: 100,
                immutable: true
            },

            ...INSTITUTION_FIELDS

        ]

    },


    bloodBank: {

        title: "Blood Bank Profile",

        detail: "blood/blood-banks/me/",

        create: "blood/blood-banks/",

        update: () => "blood/blood-banks/me/",

        fields: [

            {
                name: "name",
                label: "Blood Bank Name",
                required: true,
                maxLength: 200,
                immutable: true
            },

            {
                name: "license_number",
                label: "License Number",
                required: true,
                maxLength: 100,
                immutable: true
            },

            ...INSTITUTION_FIELDS

        ]

    }

};


// ==================================================
// RESPONSE HANDLING
// ==================================================

function extractProfile(response) {

    const profile =

        response?.donor_profile ??

        response?.hospital ??

        response?.blood_bank ??

        response?.profile ??

        response?.donor ??

        response;

    if (
        !profile ||
        typeof profile !== "object" ||
        !profile.uuid
    ) {

        throw new Error(
            "Unexpected role profile response."
        );

    }

    return profile;

}


// ==================================================
// GENERATE FORM FIELDS
// ==================================================

function createField(field, profile) {

    const wrapper = document.createElement("div");

    wrapper.className = field.type === "checkbox"

        ? "col-12"

        : "col-md-6";

    const label = document.createElement("label");

    label.className = "form-label";

    label.textContent = field.label;

    label.htmlFor = `role_${field.name}`;

    let input;

    if (field.options) {

        input = document.createElement("select");

        input.className = "form-select";

        const emptyOption =
            document.createElement("option");

        emptyOption.value = "";

        emptyOption.textContent = "Select an option";

        input.append(emptyOption);

        field.options.forEach(value => {

            const option =
                document.createElement("option");

            option.value = value;

            option.textContent = value;

            input.append(option);

        });

    } else {

        input = document.createElement("input");

        input.type = field.type || "text";

        input.className = field.type === "checkbox"

            ? "form-check-input me-2"

            : "form-control";

    }

    input.id = `role_${field.name}`;

    input.name = field.name;

    input.required = Boolean(field.required);

    if (field.min !== undefined) {

        input.min = field.min;

    }

    if (field.max !== undefined) {

        input.max = field.max;

    }

    if (field.step) {

        input.step = field.step;

    }

    if (field.maxLength) {

        input.maxLength = field.maxLength;

    }

    if (field.name === "date_of_birth") {

        const today = new Date();

        const year = today.getFullYear();

        const month = String(
            today.getMonth() + 1
        ).padStart(2, "0");

        const day = String(
            today.getDate()
        ).padStart(2, "0");

        input.max = `${year}-${month}-${day}`;

    }

    if (field.type === "checkbox") {

        input.checked = Boolean(
            profile?.[field.name]
        );

        wrapper.append(input, label);

    } else {

        input.value = profile?.[field.name] ?? "";

        wrapper.append(label, input);

    }

    if (profile && field.immutable) {

        input.disabled = true;

    }

    return wrapper;

}


// ==================================================
// FORM DATA VALIDATION
// ==================================================

function buildPayload(form, config) {

    const payload = {};

    config.fields.forEach(field => {

        const input = form.elements[field.name];

        if (!input || input.disabled) {

            return;

        }

        if (field.type === "checkbox") {

            payload[field.name] = input.checked;

        } else {

            const value = input.value.trim();

            if (field.required && !value) {

                throw new Error(
                    `${field.label} is required.`
                );

            }

            if (field.type === "number") {

                payload[field.name] = value === ""

                    ? null

                    : value;

            } else {

                payload[field.name] = value;

            }

        }

    });


    // ==================================================
    // PHASE 16F - LOCATION PAYLOAD VALIDATION
    // ==================================================

    const latitude =
        form.elements.latitude.value.trim();

    const longitude =
        form.elements.longitude.value.trim();

    if (Boolean(latitude) !== Boolean(longitude)) {

        throw new Error(
            "Both latitude and longitude must be provided."
        );

    }

    payload.latitude = latitude === ""

        ? null

        : latitude;

    payload.longitude = longitude === ""

        ? null

        : longitude;

    return payload;

}


// ==================================================
// ROLE PROFILE INITIALIZATION
// ==================================================

export async function initializeRoleProfile(type) {

    const config = PROFILE_CONFIG[type];

    if (!config) {

        return;

    }

    const section = document.getElementById(
        "roleProfileSection"
    );

    const form = document.getElementById(
        "roleProfileForm"
    );

    const fields = document.getElementById(
        "roleProfileFields"
    );

    const message = document.getElementById(
        "roleProfileMessage"
    );

    const loading = document.getElementById(
        "roleProfileLoading"
    );

    const status = document.getElementById(
        "roleProfileStatus"
    );

    const availabilitySection =
        document.getElementById(
            "donorAvailabilitySection"
        );

    const availability = document.getElementById(
        "donorAvailability"
    );

    const availabilityButton =
        document.getElementById(
            "saveAvailability"
        );

    const submitButton = form.querySelector(
        'button[type="submit"]'
    );

    let profile = null;

    section.hidden = false;

    document.getElementById(
        "roleProfileTitle"
    ).textContent = config.title;


    // ==================================================
    // RENDER PROFILE
    // ==================================================

    function renderProfile() {

        fields.replaceChildren();

        config.fields.forEach(field => {

            fields.append(
                createField(field, profile)
            );

        });

        status.textContent = profile

            ? "Profile created. Manage your information below."

            : "No profile found. Complete the form to create one.";

        submitButton.textContent = profile

            ? "Save Changes"

            : "Create Profile";

        form.hidden = false;

        availabilitySection.hidden =

            type !== "donor" || !profile;

        if (type === "donor" && profile) {

            availability.checked = Boolean(
                profile.is_available
            );

        }


        // ==================================================
        // PHASE 16F - ATTACH LOCATION PICKER
        // ==================================================

        attachLocationPicker(form);

    }


    // ==================================================
    // RETRIEVE EXISTING ROLE PROFILE
    // ==================================================

    try {

        const response = await apiRequest(
            config.detail
        );

        profile = extractProfile(response);

        renderProfile();

    } catch (error) {

        if (error.status === 404) {

            profile = null;

            renderProfile();

        } else {

            showMessage(
                message,
                error.message
            );

            return;

        }

    } finally {

        loading.hidden = true;

    }


    // ==================================================
    // CREATE OR UPDATE PROFILE
    // ==================================================

    form.addEventListener("submit", async event => {

        event.preventDefault();

        clearMessage(message);

        if (
            submitButton.disabled ||
            !form.reportValidity()
        ) {

            return;

        }

        let payload;

        try {

            payload = buildPayload(form, config);

        } catch (error) {

            showMessage(
                message,
                error.message
            );

            return;

        }

        const creating = !profile;

        if (creating && type === "donor") {

            payload.is_available = false;

        }


        // Select the correct API endpoint.

        const endpoint = creating

            ? config.create

            : config.update(profile);


        setLoading(

            submitButton,

            true,

            "Saving..."

        );

        let saved = false;

        let reloaded = false;

        try {

            await apiRequest(

                endpoint,

                {

                    method: creating

                        ? "POST"

                        : "PATCH",

                    body: payload

                }

            );

            saved = true;


            // Reload the saved profile.

            profile = extractProfile(

                await apiRequest(config.detail)

            );

            reloaded = true;


            // Display success message.

            showMessage(

                message,

                creating

                    ? "Profile created successfully."

                    : "Profile updated successfully.",

                "success"

            );


            // Refresh dashboard statistics.

            window.dispatchEvent(

                new Event(
                    "bloodlink:dashboard-refresh"
                )

            );

        } catch (error) {

            showMessage(

                message,

                saved

                    ? "Profile saved, but reloading failed. Refresh the page before editing again."

                    : error.message

            );

        } finally {

            setLoading(
                submitButton,
                false
            );

            if (reloaded) {

                renderProfile();

            } else if (saved) {

                // Prevent editing stale profile information.

                form.hidden = true;

                availabilitySection.hidden = true;

            }

        }

    });


    // ==================================================
    // UPDATE DONOR AVAILABILITY
    // ==================================================

    if (type === "donor") {

        availabilityButton.addEventListener(

            "click",

            async () => {

                if (!profile) {

                    return;

                }

                clearMessage(message);

                setLoading(

                    availabilityButton,

                    true,

                    "Updating..."

                );

                try {

                    await apiRequest(

                        "blood/donors/me/availability/",

                        {

                            method: "PATCH",

                            body: {

                                is_available:
                                    availability.checked

                            }

                        }

                    );


                    // Reload donor profile.

                    profile = extractProfile(

                        await apiRequest(config.detail)

                    );

                    availability.checked = Boolean(
                        profile.is_available
                    );


                    // Display success message.

                    showMessage(

                        message,

                        "Availability updated successfully.",

                        "success"

                    );


                    // Refresh dashboard statistics.

                    window.dispatchEvent(

                        new Event(
                            "bloodlink:dashboard-refresh"
                        )

                    );

                } catch (error) {

                    availability.checked = Boolean(
                        profile.is_available
                    );

                    showMessage(

                        message,

                        error.message

                    );

                } finally {

                    setLoading(

                        availabilityButton,

                        false

                    );

                }

            }

        );

    }

}