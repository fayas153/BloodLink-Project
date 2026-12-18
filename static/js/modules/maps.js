
"use strict";


const DEFAULT_CENTER = [8.5241, 76.9366];

const DEFAULT_ZOOM = 12;


// ==================================================
// NUMERIC VALIDATION
// ==================================================

function validNumber(value) {

    if (

        typeof value !== "number" &&
        typeof value !== "string"

    ) {

        return false;

    }

    if (

        typeof value === "string" &&
        value.trim() === ""

    ) {

        return false;

    }

    return Number.isFinite(Number(value));

}


// ==================================================
// COORDINATE VALIDATION
// ==================================================

function validCoordinates(latitude, longitude) {

    return validNumber(latitude) &&
        validNumber(longitude) &&
        Number(latitude) >= -90 &&
        Number(latitude) <= 90 &&
        Number(longitude) >= -180 &&
        Number(longitude) <= 180;

}


// ==================================================
// SEARCH RADIUS VALIDATION
// ==================================================

function validRadius(radiusKm) {

    return validNumber(radiusKm) &&
        Number(radiusKm) > 0 &&
        Number.isFinite(Number(radiusKm) * 1000);

}


// ==================================================
// SAFE DOM ELEMENT CREATION
// ==================================================

function createElement(tag, className = "", text = "") {

    const element = document.createElement(tag);

    if (className) {

        element.className = className;

    }

    if (text) {

        element.textContent = text;

    }

    return element;

}


// ==================================================
// SHARED MAP INITIALIZATION
// ==================================================

function createMap(container, center, zoom) {

    if (!window.L) {

        throw new Error(
            "Map library could not be loaded."
        );

    }

    const map = L.map(container).setView(center, zoom);

    L.tileLayer(

        "https://tile.openstreetmap.org/{z}/{x}/{y}.png",

        {

            maxZoom: 19,

            attribution:
                '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',

            referrerPolicy:
                "strict-origin-when-cross-origin"

        }

    ).addTo(map);

    return map;

}


// ==================================================
// BROWSER GEOLOCATION
// ==================================================

export function getCurrentLocation() {

    return new Promise((resolve, reject) => {

        if (!window.isSecureContext) {

            reject(new Error(

                "Location access requires HTTPS or localhost."

            ));

            return;

        }

        if (!navigator.geolocation) {

            reject(new Error(

                "Geolocation is not supported by this browser."

            ));

            return;

        }

        navigator.geolocation.getCurrentPosition(

            position => {

                const latitude =
                    position.coords.latitude;

                const longitude =
                    position.coords.longitude;

                if (!validCoordinates(

                    latitude,

                    longitude

                )) {

                    reject(new Error(

                        "The browser returned invalid coordinates."

                    ));

                    return;

                }

                resolve({

                    latitude,

                    longitude

                });

            },

            error => {

                const messages = {

                    1: "Location permission was denied. Select your location manually.",

                    2: "Your current location is unavailable.",

                    3: "Location request timed out. Try again or select manually."

                };

                reject(new Error(

                    messages[error.code] ||
                    "Unable to retrieve your location."

                ));

            },

            {

                enableHighAccuracy: false,

                timeout: 10000,

                maximumAge: 60000

            }

        );

    });

}


// ==================================================
// SAFE LOCATION PICKER MARKUP
// ==================================================

function createLocationPickerMarkup() {

    const wrapper = createElement(

        "section",

        "location-picker mt-3 mb-3"

    );


    // Location heading

    const heading = createElement(

        "h3",

        "fs-6",

        "Profile Location"

    );


    // Location privacy information

    const description = createElement(

        "p",

        "small text-secondary",

        "Select your coordination location on the map. " +
        "Exact coordinates must not be shared with other donors " +
        "or requesters."

    );


    // Leaflet map container

    const mapContainer = createElement(

        "div",

        "profile-location-map"

    );


    // Location action buttons

    const actions = createElement(

        "div",

        "d-flex flex-wrap gap-2 mt-3"

    );


    // Use current location button

    const locateButton = createElement(

        "button",

        "btn btn-outline-danger location-current"

    );

    locateButton.type = "button";


    const locationIcon = createElement(

        "i",

        "bi bi-geo-alt"

    );

    locationIcon.setAttribute(

        "aria-hidden",

        "true"

    );

    locateButton.append(

        locationIcon,

        document.createTextNode(" Use My Location")

    );


    // Clear location button

    const clearButton = createElement(

        "button",

        "btn btn-outline-secondary location-clear",

        "Clear Location"

    );

    clearButton.type = "button";


    // Location status message

    const message = createElement(

        "p",

        "location-message small mt-2"

    );

    message.setAttribute("role", "status");

    message.setAttribute("aria-live", "polite");


    // Assemble the location picker

    actions.append(

        locateButton,

        clearButton

    );

    wrapper.append(

        heading,

        description,

        mapContainer,

        actions,

        message

    );


    return {

        wrapper,

        mapContainer,

        locateButton,

        clearButton,

        message

    };

}


// ==================================================
// INTERACTIVE PROFILE LOCATION PICKER
// ==================================================

export function attachLocationPicker(form) {

    if (!form) {

        return;

    }

    if (

        form.dataset.locationPickerAttached === "true"

    ) {

        return;

    }


    const latitudeInput = form.querySelector(

        '[name="latitude"]'

    );

    const longitudeInput = form.querySelector(

        '[name="longitude"]'

    );


    if (!latitudeInput || !longitudeInput) {

        return;

    }


    form.dataset.locationPickerAttached = "true";


    // Construct markup without HTML string insertion.

    const {

        wrapper,

        mapContainer,

        locateButton,

        clearButton,

        message

    } = createLocationPickerMarkup();


    // Insert the location picker before the submit button.

    const submitButton = form.querySelector(

        'button[type="submit"]'

    );

    if (

        submitButton &&
        submitButton.parentElement === form

    ) {

        form.insertBefore(

            wrapper,

            submitButton

        );

    } else {

        form.append(wrapper);

    }


    let map;

    let marker = null;

    let observer = null;

    let destroyed = false;

    let locationSequence = 0;


    // Initialize Leaflet.

    try {

        map = createMap(

            mapContainer,

            DEFAULT_CENTER,

            DEFAULT_ZOOM

        );

    } catch (error) {

        message.textContent = error.message;

        locateButton.disabled = true;

        clearButton.addEventListener("click", () => {

            latitudeInput.value = "";

            longitudeInput.value = "";

            message.textContent = "Location cleared.";

        });

        return {

            synchronizeInputs() {},

            destroy() {

                wrapper.remove();

                delete form.dataset.locationPickerAttached;

            }

        };

    }


    // ==============================================
    // MARKER MANAGEMENT
    // ==============================================

    function removeMarker() {

        if (marker) {

            marker.remove();

            marker = null;

        }

    }


    // ==============================================
    // SET SELECTED LOCATION
    // ==============================================

    function setLocation(

        latitude,

        longitude,

        writeInputs = true

    ) {

        if (

            destroyed ||
            !validCoordinates(latitude, longitude)

        ) {

            return;

        }

        const lat = Number(latitude);

        const lng = Number(longitude);


        if (writeInputs) {

            latitudeInput.value = lat.toFixed(6);

            longitudeInput.value = lng.toFixed(6);

        }


        if (marker) {

            marker.setLatLng([lat, lng]);

        } else {

            marker = L.marker(

                [lat, lng],

                {

                    draggable: true

                }

            ).addTo(map);


            marker.on("dragend", () => {

                if (destroyed || !marker) {

                    return;

                }

                locationSequence++;

                const point = marker.getLatLng();

                setLocation(

                    point.lat,

                    point.lng

                );

            });

        }


        map.panTo([lat, lng]);

        message.textContent =

            "Location selected. Save your profile to confirm.";

    }


    // ==============================================
    // SYNCHRONIZE COORDINATE INPUTS
    // ==============================================

    function synchronizeInputs() {

        if (destroyed) {

            return;

        }

        if (validCoordinates(

            latitudeInput.value,

            longitudeInput.value

        )) {

            setLocation(

                latitudeInput.value,

                longitudeInput.value,

                false

            );

        } else {

            removeMarker();

        }

    }


    function handleInputChange() {

        locationSequence++;

        synchronizeInputs();

    }


    // ==============================================
    // MANUAL MAP SELECTION
    // ==============================================

    function handleMapClick(event) {

        if (destroyed) {

            return;

        }

        locationSequence++;

        setLocation(

            event.latlng.lat,

            event.latlng.lng

        );

    }


    map.on(

        "click",

        handleMapClick

    );


    latitudeInput.addEventListener(

        "change",

        handleInputChange

    );

    longitudeInput.addEventListener(

        "change",

        handleInputChange

    );


    // ==============================================
    // CURRENT LOCATION
    // ==============================================

    async function handleLocateClick() {

        if (destroyed) {

            return;

        }

        const currentSequence = ++locationSequence;

        locateButton.disabled = true;

        message.textContent =

            "Retrieving your location...";


        try {

            const location = await getCurrentLocation();


            // Ignore results from a destroyed picker
            // or an outdated location request.

            if (

                destroyed ||
                currentSequence !== locationSequence

            ) {

                return;

            }


            setLocation(

                location.latitude,

                location.longitude

            );

            map.setZoom(15);

        } catch (error) {

            if (

                !destroyed &&
                currentSequence === locationSequence

            ) {

                message.textContent = error.message;

            }

        } finally {

            if (!destroyed) {

                locateButton.disabled = false;

            }

        }

    }


    locateButton.addEventListener(

        "click",

        handleLocateClick

    );


    // ==============================================
    // CLEAR SELECTED LOCATION
    // ==============================================

    function handleClearClick() {

        if (destroyed) {

            return;

        }


        // Invalidate pending geolocation results.

        locationSequence++;

        latitudeInput.value = "";

        longitudeInput.value = "";

        removeMarker();

        message.textContent = "Location cleared.";

    }


    clearButton.addEventListener(

        "click",

        handleClearClick

    );


    // ==============================================
    // INITIAL LOCATION
    // ==============================================

    synchronizeInputs();


    // ==============================================
    // RESPONSIVE MAP HANDLING
    // ==============================================

    if (typeof ResizeObserver !== "undefined") {

        observer = new ResizeObserver(() => {

            if (!destroyed) {

                map.invalidateSize({

                    pan: false

                });

            }

        });

        observer.observe(wrapper);

    }


    // ==============================================
    // PUBLIC LOCATION PICKER CONTROLS
    // ==============================================

    return {

        synchronizeInputs,


        destroy() {

            if (destroyed) {

                return;

            }

            destroyed = true;

            locationSequence++;


            if (observer) {

                observer.disconnect();

                observer = null;

            }


            latitudeInput.removeEventListener(

                "change",

                handleInputChange

            );

            longitudeInput.removeEventListener(

                "change",

                handleInputChange

            );

            locateButton.removeEventListener(

                "click",

                handleLocateClick

            );

            clearButton.removeEventListener(

                "click",

                handleClearClick

            );


            map.off(

                "click",

                handleMapClick

            );


            removeMarker();

            map.remove();

            wrapper.remove();

            delete form.dataset.locationPickerAttached;

        }

    };

}


// ==================================================
// SEARCH ORIGIN MAP
// ==================================================

export function createSearchMap(container) {

    const map = createMap(

        container,

        DEFAULT_CENTER,

        DEFAULT_ZOOM

    );


    let circle = null;

    let marker = null;

    let destroyed = false;


    // ==============================================
    // CLEAR SEARCH MAP LAYERS
    // ==============================================

    function clearLayers() {

        if (circle) {

            circle.remove();

            circle = null;

        }

        if (marker) {

            marker.remove();

            marker = null;

        }

    }


    // ==============================================
    // PUBLIC SEARCH MAP CONTROLS
    // ==============================================

    return {

        showOrigin(latitude, longitude, radiusKm) {

            if (

                destroyed ||
                !validCoordinates(latitude, longitude) ||
                !validRadius(radiusKm)

            ) {

                return false;

            }


            const center = [

                Number(latitude),

                Number(longitude)

            ];


            const radius = Number(radiusKm) * 1000;


            clearLayers();


            // Search origin marker

            marker = L.marker(center).addTo(map);

            marker.bindTooltip("Search origin");


            // Search radius circle

            circle = L.circle(center, {

                radius,

                color: "#be123c",

                fillColor: "#be123c",

                fillOpacity: 0.10

            }).addTo(map);


            map.invalidateSize();

            map.fitBounds(

                circle.getBounds(),

                {

                    padding: [20, 20]

                }

            );

            return true;

        },


        clear() {

            if (destroyed) {

                return;

            }

            clearLayers();

        },


        destroy() {

            if (destroyed) {

                return;

            }

            destroyed = true;

            clearLayers();

            map.remove();

        }

    };

}