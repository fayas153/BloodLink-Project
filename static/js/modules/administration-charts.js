import {
    element
} from "./communications-ui.js";


const charts = new Map();


const COLORS = [

    "#be123c",
    "#2563eb",
    "#16a34a",
    "#d97706",
    "#7c3aed",
    "#0891b2",
    "#64748b",
    "#db2777"

];


export function destroyCharts() {

    charts.forEach(chart => {

        chart.destroy();

    });

    charts.clear();
}


function normalizeChart(data) {

    if (
        !data ||
        !Array.isArray(data.labels) ||
        !Array.isArray(data.datasets)
    ) {
        return null;
    }

    return {

        labels: data.labels.map(String),

        datasets: data.datasets.map(dataset => ({

            label: String(dataset.label || "Total"),

            data: data.labels.map((_, index) => {

                const value = Number(
                    dataset.data?.[index] ?? 0
                );

                return Number.isFinite(value)
                    ? value
                    : 0;

            })

        }))

    };
}


function createChart(container, id, title, type, source) {

    const panel = element(
        "article",
        "",
        "admin-panel admin-chart-panel"
    );

    panel.append(
        element("h2", title, "h6 mb-3")
    );

    container.append(panel);

    const data = normalizeChart(source);

    if (!data) {

        panel.append(

            element(
                "p",
                "Analytics data unavailable.",
                "text-secondary"
            )

        );

        return;
    }

    const hasData = data.datasets.some(

        dataset => dataset.data.some(value => value !== 0)

    );

    if (!hasData) {

        panel.append(

            element(
                "p",
                "No activity for the selected filters.",
                "text-secondary"
            )

        );

        return;
    }

    if (!window.Chart) {

        panel.append(

            element(
                "p",
                "Chart library unavailable. See data below.",
                "text-secondary"
            )

        );

    } else {

        const wrapper = element(
            "div",
            "",
            "admin-chart-canvas"
        );

        const canvas = document.createElement("canvas");

        canvas.id = id;

        canvas.setAttribute("role", "img");

        canvas.setAttribute("aria-label", title);

        wrapper.append(canvas);

        panel.append(wrapper);

        const circular = [
            "pie",
            "doughnut"
        ].includes(type);

        const datasets = data.datasets.map(
            (dataset, index) => ({

                ...dataset,

                backgroundColor: circular

                    ? data.labels.map(
                        (_, i) => COLORS[i % COLORS.length]
                    )

                    : COLORS[index % COLORS.length],

                borderColor:
                    COLORS[index % COLORS.length],

                borderWidth: 2,

                tension: 0.3,

                fill: false

            })
        );

        try {

            const chart = new window.Chart(canvas, {

                type,

                data: {

                    labels: data.labels,

                    datasets

                },

                options: {

                    responsive: true,

                    maintainAspectRatio: false,

                    animation: window.matchMedia(
                        "(prefers-reduced-motion: reduce)"
                    ).matches ? false : undefined,

                    plugins: {

                        legend: {

                            position: "bottom"

                        }

                    },

                    scales: circular ? {} : {

                        y: {

                            beginAtZero: true,

                            ticks: {
                                precision: 0
                            }

                        }

                    }

                }

            });

            charts.set(id, chart);

        } catch (error) {

            wrapper.remove();

            panel.append(

                element(
                    "p",
                    "Unable to render chart.",
                    "text-secondary"
                )

            );

        }

    }

    // Accessible tabular alternative.

    const details = document.createElement("details");

    details.className = "mt-3";

    details.append(
        element("summary", "View chart data")
    );

    const table = element(
        "table",
        "",
        "table table-sm mt-2"
    );

    const header = document.createElement("tr");

    header.append(element("th", "Category"));

    data.datasets.forEach(dataset => {

        header.append(
            element("th", dataset.label)
        );

    });

    const head = document.createElement("thead");

    head.append(header);

    const body = document.createElement("tbody");

    data.labels.forEach((label, index) => {

        const row = document.createElement("tr");

        row.append(element("td", label));

        data.datasets.forEach(dataset => {

            row.append(

                element(
                    "td",
                    dataset.data[index]
                )

            );

        });

        body.append(row);

    });

    table.append(head, body);

    const responsive = element(
        "div",
        "",
        "table-responsive"
    );

    responsive.append(table);

    details.append(responsive);

    panel.append(details);
}


export function renderCharts(container, dashboard) {

    destroyCharts();

    container.replaceChildren();

    const definitions = [

        [
            "usersChart",
            "Users by role",
            "doughnut",
            dashboard.users?.chart
        ],

        [
            "institutionsChart",
            "Registered institutions",
            "bar",
            dashboard.institutions?.chart
        ],

        [
            "donorsChart",
            "Donor distribution",
            "bar",
            dashboard.donors?.chart
        ],

        [
            "requestStatusChart",
            "Blood request statuses",
            "doughnut",
            dashboard.blood_requests?.status_chart
        ],

        [
            "requestUrgencyChart",
            "Blood request urgency",
            "bar",
            dashboard.blood_requests?.urgency_chart
        ],

        [
            "inventoryGroupChart",
            "Inventory by blood group",
            "bar",
            dashboard.inventory?.blood_group_chart
        ],

        [
            "inventoryComponentChart",
            "Inventory by component",
            "doughnut",
            dashboard.inventory?.component_chart
        ],

        [
            "donationsChart",
            "Donation statuses",
            "bar",
            dashboard.donations?.chart
        ],

        [
            "reportsChart",
            "Report statuses",
            "doughnut",
            dashboard.reports?.chart
        ],

        [
            "monthlyActivityChart",
            "Monthly platform activity",
            "line",

            dashboard.monthly_activity?.chart ??
            dashboard.monthly_activity
        ]

    ];

    definitions.forEach(definition => {

        createChart(container, ...definition);

    });
}
