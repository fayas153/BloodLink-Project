
"use strict";

import {

    showMessage,

    clearMessage,

    setLoading

} from "../ui.js";

import {

    searchBloodStock,

    extractList,

    validateStockFilters,

    BLOOD_GROUPS,

    BLOOD_COMPONENTS

} from "./inventory_service.js";


const PAGE_SIZE = 6;


function byId(id) {

    return document.getElementById(id);

}


function element(tag, className = "", text = "") {

    const node = document.createElement(tag);

    node.className = className;

    node.textContent = String(text ?? "");

    return node;

}


// ==================================================
// SAFE STOCK RESULT FIELDS
// ==================================================

export function publicStockFields(item) {

    return {

        institution_name: String(

            item.institution_name ?? "Institution"

        ),

        institution_type: String(

            item.institution_type ?? ""

        ),

        blood_group: BLOOD_GROUPS.includes(

            item.blood_group

        ) ? item.blood_group : "",

        blood_component: BLOOD_COMPONENTS.includes(

            item.blood_component

        ) ? item.blood_component : "",

        city: String(item.city ?? ""),

        district: String(item.district ?? ""),

        units_available: Number(item.units_available),

        emergency_contact: String(

            item.emergency_contact ?? ""

        )

    };

}


export async function initializeStockSearch(user) {

    const form = byId("stockSearchForm");

    const message = byId("stockSearchMessage");

    const searchButton = byId("stockSearchButton");

    const resetButton = byId("stockResetButton");

    const results = byId("stockSearchResults");

    const state = {

        items: [],

        page: 1,

        busy: false,

        searched: false

    };


    function renderEmpty(text) {

        results.replaceChildren(

            element("div", "inventory-empty", text)

        );

    }


    function renderResults() {

        results.replaceChildren();

        const totalPages = Math.max(

            1,

            Math.ceil(state.items.length / PAGE_SIZE)

        );

        state.page = Math.min(state.page, totalPages);

        const start = (state.page - 1) * PAGE_SIZE;

        const visible = state.items.slice(

            start,

            start + PAGE_SIZE

        );

        byId("stockResultCount").textContent =

            `${state.items.length} matching stock result(s)`;

        byId("stockPagination").hidden =

            state.items.length <= PAGE_SIZE;

        byId("stockPageInfo").textContent =

            `Page ${state.page} of ${totalPages}`;

        byId("stockPrevious").disabled =

            state.page <= 1;

        byId("stockNext").disabled =

            state.page >= totalPages;


        if (!visible.length) {

            renderEmpty(

                "No available stock matches these preferences."

            );

            return;

        }


        for (const raw of visible) {

            const item = publicStockFields(raw);

            const card = element(

                "article",

                "stock-card"

            );

            const header = element(

                "div",

                "d-flex justify-content-between gap-3 flex-wrap"

            );

            const info = element("div", "flex-grow-1");

            info.append(

                element(

                    "span",

                    "badge text-bg-light mb-2",

                    item.institution_type

                ),

                element(

                    "h3",

                    "mb-1",

                    item.institution_name

                ),

                element(

                    "p",

                    "stock-location mb-2",

                    [item.city, item.district]

                        .filter(Boolean)

                        .join(", ") || "Location not specified"

                )

            );

            const stock = element("div", "text-end");

            stock.append(

                element(

                    "div",

                    "stock-units",

                    item.units_available

                ),

                element(

                    "small",

                    "text-secondary",

                    "Recorded units"

                )

            );

            header.append(info, stock);

            const details = element(

                "div",

                "d-flex align-items-center gap-2 flex-wrap mb-3"

            );

            details.append(

                element(

                    "span",

                    "inventory-group",

                    item.blood_group

                ),

                element(

                    "span",

                    "text-secondary",

                    item.blood_component

                )

            );

            card.append(header, details);

            const contact = item.emergency_contact

                .replace(/[\s()-]/g, "");

            if (/^\+?\d{7,15}$/.test(contact)) {

                const link = element(

                    "a",

                    "btn btn-outline-danger btn-sm",

                    "Contact Institution"

                );

                link.href = `tel:${contact}`;

                card.append(link);

            }

            card.append(

                element(

                    "p",

                    "small text-secondary mt-3 mb-0",

                    "Confirm current stock and release requirements with the institution."

                )

            );

            results.append(card);

        }

    }


    async function collectStockResults(filters) {

        const items = [];

        const seen = new Set();

        for (let page = 1; page <= 100; page++) {

            const response = extractList(

                await searchBloodStock({

                    ...filters,

                    page

                })

            );

            for (const item of response.results) {

                const key = [

                    item.institution_uuid,

                    item.blood_group,

                    item.blood_component

                ].join("|");

                if (!item.institution_uuid || seen.has(key)) {

                    throw new Error(

                        "Unexpected or duplicate stock result."

                    );

                }

                seen.add(key);

                const units = Number(item.units_available);

                if (

                    Number.isSafeInteger(units) &&

                    units >= filters.min_units &&

                    item.blood_group === filters.blood_group &&

                    (

                        !filters.blood_component ||

                        item.blood_component ===

                            filters.blood_component

                    )

                ) {

                    items.push(item);

                }

            }

            if (!response.next) {

                return items;

            }

        }

        throw new Error("Stock result pagination limit exceeded.");

    }


    form.addEventListener("submit", async event => {

        event.preventDefault();

        if (state.busy || !form.reportValidity()) {

            return;

        }

        clearMessage(message);

        let filters;

        try {

            filters = validateStockFilters(

                Object.fromEntries(new FormData(form))

            );

        } catch (error) {

            showMessage(message, error.message);

            return;

        }

        state.busy = true;

        state.items = [];

        state.page = 1;

        results.replaceChildren();

        byId("stockPagination").hidden = true;

        byId("stockResultCount").textContent = "Searching...";

        byId("stockSearchLoading").hidden = false;

        resetButton.disabled = true;

        const fields = Array.from(

            form.querySelectorAll("input, select")

        );

        const previous = fields.map(

            field => field.disabled

        );

        fields.forEach(field => {

            field.disabled = true;

        });

        setLoading(searchButton, true, "Searching...");

        try {

            state.items = await collectStockResults(filters);

            state.searched = true;

            renderResults();

        } catch (error) {

            showMessage(

                message,

                error.message || "Stock search failed."

            );

            byId("stockResultCount").textContent =

                "Search unavailable";

            renderEmpty("Unable to retrieve stock results.");

        } finally {

            state.busy = false;

            fields.forEach((field, index) => {

                field.disabled = previous[index];

            });

            resetButton.disabled = false;

            byId("stockSearchLoading").hidden = true;

            setLoading(searchButton, false);

        }

    });


    resetButton.addEventListener("click", () => {

        if (state.busy) {

            return;

        }

        form.reset();

        state.items = [];

        state.page = 1;

        state.searched = false;

        clearMessage(message);

        byId("stockResultCount").textContent = "0 results";

        byId("stockPagination").hidden = true;

        renderEmpty("Select a blood group to begin.");

    });


    byId("stockPrevious").addEventListener("click", () => {

        if (!state.busy && state.page > 1) {

            state.page -= 1;

            renderResults();

        }

    });


    byId("stockNext").addEventListener("click", () => {

        if (!state.busy) {

            state.page += 1;

            renderResults();

        }

    });


    // Optional pre-filled search from a blood request.

    const params = new URLSearchParams(

        window.location.search

    );

    const group = params.get("blood_group");

    const component = params.get("blood_component");

    const units = params.get("min_units");

    if (BLOOD_GROUPS.includes(group)) {

        byId("stockBloodGroup").value = group;

    }

    if (BLOOD_COMPONENTS.includes(component)) {

        byId("stockComponent").value = component;

    }

    if (

        /^\d+$/.test(units ?? "") &&

        Number(units) >= 1 &&

        Number(units) <= 2147483647

    ) {

        byId("stockMinimumUnits").value = units;

    }

}
