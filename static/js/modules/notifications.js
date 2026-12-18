
import { getCurrentUser } from "../auth.js";

import {
    NOTIFICATION_TYPES,
    isUUID,
    listNotifications,
    getUnreadCount,
    getNotification,
    updateNotificationRead,
    markAllNotificationsRead,
    deleteNotification
} from "./communications-api.js";

import {
    $,
    element,
    setText,
    show,
    message,
    clearMessage,
    displayError,
    formatDate,
    button,
    badge,
    fillSelect,
    renderPagination,
    withButton
} from "./communications-ui.js";

import {
    startNotificationCounter,
    notifyNotificationChange
} from "./notification-counter.js";


let currentPage = 1;
let listVersion = 0;
let selectedNotification = null;
let mutationPending = false;

let detailModal;
let deleteModal;


const CATEGORY_ICONS = {
    "Blood Request": "bi-droplet-fill",
    "Donor Response": "bi-person-check",
    "Status Update": "bi-arrow-repeat",
    "Verification": "bi-shield-check",
    "General": "bi-bell"
};


function isEmergency(record) {
    return (
        record.notification_type === "Blood Request" &&
        (
            record.urgency === "Emergency" ||
            /\bemergency\b/i.test(record.title || "")
        )
    );
}


function getFilters() {
    return {
        notification_type:
            $("notificationCategory").value,

        is_read:
            $("notificationReadFilter").value,

        page: currentPage
    };
}


async function refreshCount() {
    try {
        const count = await getUnreadCount();

        setText(
            "unreadNotificationCount",
            count
        );

        $("markAllRead").disabled = count === 0;

    } catch (error) {
        setText(
            "unreadNotificationCount",
            "Unavailable"
        );
    }
}


function renderNotifications(records) {
    const container = $("notificationRecords");

    container.replaceChildren();

    show(
        "communicationEmpty",
        records.length === 0
    );

    records.forEach(record => {
        const emergency = isEmergency(record);

        const card = element(
            "article",
            "",
            "notification-card"
        );

        if (!record.is_read) {
            card.classList.add("notification-unread");
        }

        if (emergency) {
            card.classList.add("notification-emergency");
        }

        const layout = element(
            "div",
            "",
            "notification-layout"
        );

        const iconBox = element(
            "div",
            "",
            "communication-icon"
        );

        const icon = document.createElement("i");

        icon.className = `bi ${
            emergency
                ? "bi-exclamation-triangle-fill"
                : CATEGORY_ICONS[
                    record.notification_type
                ] || "bi-bell"
        }`;

        icon.setAttribute("aria-hidden", "true");

        iconBox.append(icon);

        const content = element(
            "div",
            "",
            "notification-body"
        );

        const heading = element(
            "div",
            "",
            "notification-heading"
        );

        heading.append(
            element(
                "h2",
                record.title,
                "h6 mb-0"
            )
        );

        if (!record.is_read) {
            heading.append(
                badge("Unread", "primary")
            );
        }

        if (emergency) {
            heading.append(
                badge("Emergency", "danger")
            );
        }

        content.append(
            heading,

            element(
                "p",
                record.notification_type,
                "small text-secondary mb-2"
            ),

            element(
                "p",
                record.message,
                "notification-preview"
            ),

            element(
                "p",
                formatDate(record.created_at),
                "small text-secondary mb-2"
            )
        );

        const actions = element(
            "div",
            "",
            "communication-actions"
        );

        actions.append(
            button(
                "View",
                "btn btn-sm btn-outline-secondary",
                () => openDetails(record.uuid)
            ),

            button(
                record.is_read
                    ? "Mark unread"
                    : "Mark read",

                "btn btn-sm btn-outline-primary",

                event => changeReadStatus(
                    record,
                    event.currentTarget
                )
            ),

            button(
                "Delete",
                "btn btn-sm btn-outline-danger",
                () => openDelete(record)
            )
        );

        content.append(actions);

        layout.append(iconBox, content);
        card.append(layout);
        container.append(card);
    });
}


async function loadNotifications(page = 1) {
    currentPage = page;

    const version = ++listVersion;

    show("communicationLoading");

    $("notificationRecords").replaceChildren();

    show("communicationEmpty", false);

    try {
        const data = await listNotifications(
            getFilters()
        );

        if (version !== listVersion) return;

        if (
            data.results.length === 0 &&
            page > 1
        ) {
            return loadNotifications(page - 1);
        }

        renderNotifications(data.results);

        renderPagination(
            data,
            currentPage,
            loadNotifications
        );

        show("communicationContent");

    } catch (error) {
        if (version === listVersion) {
            displayError(error);
        }

    } finally {
        if (version === listVersion) {
            show("communicationLoading", false);
        }
    }
}


async function refreshAfterMutation() {
    notifyNotificationChange();

    await Promise.allSettled([
        refreshCount(),
        loadNotifications(currentPage)
    ]);
}


async function changeReadStatus(record, target) {
    if (mutationPending) return;

    mutationPending = true;

    clearMessage();

    try {
        await withButton(target, async () => {
            await updateNotificationRead(
                record.uuid,
                !record.is_read
            );

            await refreshAfterMutation();
        });

    } catch (error) {
        displayError(error);

    } finally {
        mutationPending = false;
    }
}


async function openDetails(id) {
    if (mutationPending) return;

    mutationPending = true;

    clearMessage();

    try {
        const record = await getNotification(id);

        setText(
            "notificationDetailTitle",
            record.title
        );

        setText(
            "notificationDetailCategory",
            record.notification_type
        );

        setText(
            "notificationDetailMessage",
            record.message
        );

        setText(
            "notificationDetailDate",
            formatDate(record.created_at)
        );

        const link = $("notificationRequestLink");

        const requestId =
            record.request_uuid ??
            record.blood_request_uuid;

        link.removeAttribute("href");

        if (isUUID(requestId)) {

            // PHASE 16I - REQUEST DETAIL NAVIGATION

            link.href =
                `/blood-requests/?request=${encodeURIComponent(requestId)}`;

            show("notificationRequestLink");

        } else {
            show(
                "notificationRequestLink",
                false
            );
        }

        detailModal.show();

        if (!record.is_read) {
            await updateNotificationRead(
                record.uuid,
                true
            );

            await refreshAfterMutation();
        }

    } catch (error) {
        displayError(error);

    } finally {
        mutationPending = false;
    }
}


function openDelete(record) {
    if (mutationPending) return;

    selectedNotification = record;

    setText(
        "deleteNotificationName",
        record.title
    );

    show(
        "deleteNotificationError",
        false
    );

    deleteModal.show();
}


async function confirmDelete() {
    if (
        mutationPending ||
        !selectedNotification
    ) return;

    mutationPending = true;

    try {
        await withButton(
            $("confirmDeleteNotification"),
            async () => {
                await deleteNotification(
                    selectedNotification.uuid
                );

                selectedNotification = null;

                deleteModal.hide();

                message(
                    "Notification deleted successfully.",
                    "success"
                );

                await refreshAfterMutation();
            }
        );

    } catch (error) {
        setText(
            "deleteNotificationError",
            error.message ||
            "Unable to delete notification."
        );

        show("deleteNotificationError");

    } finally {
        mutationPending = false;
    }
}


async function markAllRead() {
    if (mutationPending) return;

    mutationPending = true;

    try {
        await withButton(
            $("markAllRead"),
            async () => {
                await markAllNotificationsRead();

                message(
                    "All notifications marked as read.",
                    "success"
                );

                await refreshAfterMutation();
            }
        );

    } catch (error) {
        displayError(error);

    } finally {
        mutationPending = false;

        await refreshCount();
    }
}


function bindEvents() {
    $("notificationFilters").addEventListener(
        "submit",
        event => {
            event.preventDefault();

            clearMessage();

            loadNotifications(1);
        }
    );

    $("markAllRead").addEventListener(
        "click",
        markAllRead
    );

    $("confirmDeleteNotification").addEventListener(
        "click",
        confirmDelete
    );

    document.addEventListener(
        "bloodlink:notification-count",
        event => {
            const count = event.detail.count;

            setText(
                "unreadNotificationCount",
                count
            );

            if (!mutationPending) {
                $("markAllRead").disabled =
                    count === 0;
            }
        }
    );
}


async function initialize() {
    try {
        const user = await getCurrentUser();

        if (!user) {
            window.location.replace("/login/");
            return;
        }

        fillSelect(
            "notificationCategory",
            NOTIFICATION_TYPES,
            "All categories"
        );

        detailModal =
            bootstrap.Modal.getOrCreateInstance(
                $("notificationModal")
            );

        deleteModal =
            bootstrap.Modal.getOrCreateInstance(
                $("deleteNotificationModal")
            );

        bindEvents();

        show("markAllRead");

        startNotificationCounter();

        await Promise.allSettled([
            refreshCount(),
            loadNotifications()
        ]);

    } catch (error) {
        displayError(error);

    } finally {
        show("communicationLoading", false);
    }
}


initialize();
