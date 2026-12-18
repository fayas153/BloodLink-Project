"use strict";

// ==================================================
// COMMON DASHBOARD NAVIGATION
// ==================================================

const commonNavigation = [
    {
        label: "Overview",
        icon: "speedometer2",
        target: "#dashboardOverview"
    },
    {
        label: "Recent Activity",
        icon: "clock-history",
        target: "#recentActivity"
    },
    {
        label: "Notifications",
        icon: "bell",
        target: "/notifications/"
    },
    {
        label: "Blood Requests",
        icon: "droplet",
        target: "/blood-requests/"
    }
];


// ==================================================
// PHASE 16I - USER REPORT NAVIGATION
// ==================================================

const reportNavigation = {
    label: "My Reports",
    icon: "flag",
    target: "/reports/"
};


// ==================================================
// ROLE-BASED DASHBOARD CONFIGURATION
// ==================================================

export const DASHBOARD_CONFIG = {

    // ==================================================
    // DONOR DASHBOARD
    // ==================================================

    "Donor": {

        title: "Donor Dashboard",

        description:
            "Manage your donor profile, availability and donation activity.",

        profileType: "donor",

        navigation: [

            ...commonNavigation,

            {
                label: "Donor Profile",
                icon: "person-vcard",
                target: "#roleProfileSection"
            },

            // Phase 16H - Donation History

            {
                label: "Donation History",
                icon: "clock-history",
                target: "/donation-history/"
            },

            // Phase 16I - User Reports

            { ...reportNavigation }

        ],

        actions: [

            {
                label: "Manage Donor Profile",
                icon: "person-gear",
                target: "#roleProfileSection"
            },
            {
                label: "Update Availability",
                icon: "toggle-on",
                target: "#roleProfileSection"
            },
            {
                label: "Blood Requests",
                icon: "droplet",
                target: "/blood-requests/"
            },

            // Phase 16H - Donation History

            {
                label: "Donation History",
                icon: "clock-history",
                target: "/donation-history/"
            }

        ]

    },


    // ==================================================
    // REQUESTER DASHBOARD
    // ==================================================

    "Requester": {

        title: "Requester Dashboard",

        description:
            "Monitor your blood requests and coordinate with verified institutions.",

        profileType: null,

        navigation: [

            ...commonNavigation,

            // Phase 16G - Blood Stock Discovery

            {
                label: "Find Blood Stock",
                icon: "search",
                target: "/stock-search/"
            },

            // Phase 16I - User Reports

            { ...reportNavigation }

        ],

        actions: [

            {
                label: "Create Blood Request",
                icon: "plus-circle",
                target: "/blood-requests/?action=create"
            },
            {
                label: "Manage Blood Requests",
                icon: "droplet",
                target: "/blood-requests/"
            },

            // Phase 16F:
            // Requesters access smart donor matching
            // through their authorized blood requests.
            // General donor search is not permitted.

            // Phase 16G - Blood Stock Discovery

            {
                label: "Find Blood Stock",
                icon: "search",
                target: "/stock-search/"
            },
            {
                label: "Manage Account",
                icon: "person-gear",
                target: "/profile/"
            }

        ]

    },


    // ==================================================
    // HOSPITAL DASHBOARD
    // ==================================================

    "Hospital": {

        title: "Hospital Dashboard",

        description:
            "Manage your institution profile, blood requests and donation coordination.",

        profileType: "hospital",

        navigation: [

            ...commonNavigation,

            {
                label: "Hospital Profile",
                icon: "hospital",
                target: "#roleProfileSection"
            },

            // Phase 16G - Blood Inventory

            {
                label: "Blood Inventory",
                icon: "box-seam",
                target: "/inventory/"
            },
            {
                label: "Find Blood Stock",
                icon: "search",
                target: "/stock-search/"
            },

            // Phase 16H - Donation Management

            {
                label: "Donation Management",
                icon: "droplet-half",
                target: "/donations/"
            },

            // Phase 16I - User Reports

            { ...reportNavigation }

        ],

        actions: [

            {
                label: "Manage Hospital Profile",
                icon: "hospital",
                target: "#roleProfileSection"
            },
            {
                label: "Manage Blood Requests",
                icon: "droplet",
                target: "/blood-requests/"
            },

            // Phase 16F - Smart Donor Matching

            {
                label: "Smart Donor Matching",
                icon: "geo-alt",
                target: "/donor-matching/"
            },

            // Phase 16G - Blood Inventory Management

            {
                label: "Blood Inventory",
                icon: "box-seam",
                target: "/inventory/"
            },

            // Phase 16G - Blood Stock Discovery

            {
                label: "Find Blood Stock",
                icon: "search",
                target: "/stock-search/"
            },

            // Phase 16H - Donation Management

            {
                label: "Donation Management",
                icon: "droplet-half",
                target: "/donations/"
            }

        ]

    },


    // ==================================================
    // BLOOD BANK DASHBOARD
    // ==================================================

    "Blood Bank": {

        title: "Blood Bank Dashboard",

        description:
            "Monitor blood stock and manage your institution's donation activities.",

        profileType: "bloodBank",

        navigation: [

            ...commonNavigation,

            {
                label: "Blood Bank Profile",
                icon: "building",
                target: "#roleProfileSection"
            },

            // Phase 16G - Blood Inventory

            {
                label: "Blood Inventory",
                icon: "box-seam",
                target: "/inventory/"
            },
            {
                label: "Find Blood Stock",
                icon: "search",
                target: "/stock-search/"
            },

            // Phase 16H - Donation Management

            {
                label: "Donation Management",
                icon: "droplet-half",
                target: "/donations/"
            },

            // Phase 16I - User Reports

            { ...reportNavigation }

        ],

        actions: [

            {
                label: "Manage Blood Bank Profile",
                icon: "building",
                target: "#roleProfileSection"
            },

            // Phase 16F - Smart Donor Matching

            {
                label: "Smart Donor Matching",
                icon: "geo-alt",
                target: "/donor-matching/"
            },

            // Phase 16G - Blood Inventory Management

            {
                label: "Blood Inventory",
                icon: "box-seam",
                target: "/inventory/"
            },

            // Phase 16G - Blood Stock Discovery

            {
                label: "Find Blood Stock",
                icon: "search",
                target: "/stock-search/"
            },

            // Phase 16H - Donation Management

            {
                label: "Donation Management",
                icon: "droplet-half",
                target: "/donations/"
            },
            {
                label: "Blood Requests",
                icon: "droplet",
                target: "/blood-requests/"
            }

        ]

    },


    // ==================================================
    // ADMINISTRATOR DASHBOARD
    // ==================================================

    "ADMIN": {

        title: "Administrator Dashboard",

        description:
            "Monitor platform activity, account verification and administrative statistics.",

        profileType: null,

        navigation: [

            ...commonNavigation,

            // Phase 16G - Read-only Inventory Access

            {
                label: "Blood Inventory",
                icon: "box-seam",
                target: "/inventory/"
            },
            {
                label: "Find Blood Stock",
                icon: "search",
                target: "/stock-search/"
            },

            // Phase 16H - Donation Records

            {
                label: "Donation Records",
                icon: "clipboard-data",
                target: "/donations/"
            }

        ],

        actions: [

            {
                label: "Monitor Blood Requests",
                icon: "droplet",
                target: "/blood-requests/"
            },

            // Phase 16F - Smart Donor Matching

            {
                label: "Smart Donor Matching",
                icon: "geo-alt",
                target: "/donor-matching/"
            },

            // Phase 16G - Read-only Inventory Access

            {
                label: "Blood Inventory",
                icon: "box-seam",
                target: "/inventory/"
            },

            // Phase 16G - Blood Stock Discovery

            {
                label: "Find Blood Stock",
                icon: "search",
                target: "/stock-search/"
            },

            // Phase 16H - Donation Records

            {
                label: "Donation Records",
                icon: "clipboard-data",
                target: "/donations/"
            },

            // Phase 16J - Administrative Management

            {
                label: "Manage Accounts",
                icon: "people",
                target: "/administration/?section=users"
            },
            {
                label: "Administrative Analytics",
                icon: "bar-chart",
                target: "/administration/?section=overview"
            },
            {
                label: "Review Reports",
                icon: "flag",
                target: "/administration/?section=reports"
            },
            {
                label: "Audit Logs",
                icon: "journal-check",
                target: "/administration/?section=audit"
            }

        ]

    }

};