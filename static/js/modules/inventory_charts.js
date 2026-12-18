
"use strict";

import {

    BLOOD_GROUPS,

    BLOOD_COMPONENTS,

    isUsable

} from "./inventory_service.js";


let groupChart = null;

let componentChart = null;


export function calculateChartData(items) {

    const groups = Object.fromEntries(

        BLOOD_GROUPS.map(group => [group, 0])

    );

    const components = Object.fromEntries(

        BLOOD_COMPONENTS.map(component => [component, 0])

    );

    for (const item of items) {

        if (!isUsable(item)) {

            continue;

        }

        const units = Number(item.units_available);

        if (Object.hasOwn(groups, item.blood_group)) {

            groups[item.blood_group] += units;

        }

        if (Object.hasOwn(components, item.blood_component)) {

            components[item.blood_component] += units;

        }

    }

    return {

        groups,

        components

    };

}


export function destroyInventoryCharts() {

    groupChart?.destroy();

    componentChart?.destroy();

    groupChart = null;

    componentChart = null;

}


export function renderInventoryCharts(items) {

    const notice = document.getElementById(

        "inventoryChartNotice"

    );

    destroyInventoryCharts();

    if (!window.Chart) {

        notice.textContent =

            "Chart library unavailable. Inventory management remains functional.";

        return;

    }

    const data = calculateChartData(items);

    const total = Object.values(data.groups).reduce(

        (sum, value) => sum + value,

        0

    );

    if (total === 0) {

        notice.textContent =

            "No usable stock is available for analytics.";

        return;

    }

    notice.textContent =

        "Charts include active, unexpired batches with available units.";

    groupChart = new window.Chart(

        document.getElementById("inventoryGroupChart"),

        {

            type: "bar",

            data: {

                labels: Object.keys(data.groups),

                datasets: [{

                    label: "Available units",

                    data: Object.values(data.groups),

                    backgroundColor: "#be123c",

                    borderRadius: 6

                }]

            },

            options: {

                responsive: true,

                maintainAspectRatio: false,

                plugins: {

                    legend: {

                        display: false

                    }

                },

                scales: {

                    y: {

                        beginAtZero: true,

                        ticks: {

                            precision: 0

                        }

                    }

                }

            }

        }

    );

    componentChart = new window.Chart(

        document.getElementById("inventoryComponentChart"),

        {

            type: "doughnut",

            data: {

                labels: Object.keys(data.components),

                datasets: [{

                    data: Object.values(data.components),

                    backgroundColor: [

                        "#be123c",

                        "#2563eb",

                        "#d97706",

                        "#0f766e"

                    ],

                    borderWidth: 2

                }]

            },

            options: {

                responsive: true,

                maintainAspectRatio: false,

                cutout: "65%",

                plugins: {

                    legend: {

                        position: "bottom"

                    }

                }

            }

        }

    );

}
