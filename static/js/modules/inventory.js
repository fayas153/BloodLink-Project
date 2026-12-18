"use strict";

import { showMessage, clearMessage, setLoading } from "../ui.js";

import {
  getInventory,
  createInventory,
  updateInventory,
  getInventorySummary,
  collectInventory,
  extractInventory,
  extractSummary,
  validateBatch,
  todayDate,
  isExpired,
  isLowStock,
  isExpiringSoon,
  isUsable,
  daysUntilExpiry,
} from "./inventory_service.js";

import {
  renderInventoryCharts,
  destroyInventoryCharts,
} from "./inventory_charts.js";

const PAGE_SIZE = 10;

function byId(id) {
  return document.getElementById(id);
}

function element(tag, className = "", text = "") {
  const node = document.createElement(tag);

  node.className = className;

  node.textContent = String(text ?? "");

  return node;
}

function createButton(label, className, handler) {
  const button = element(
    "button",

    className,

    label,
  );

  button.type = "button";

  button.addEventListener("click", handler);

  return button;
}

// ==================================================
// PERMISSIONS
// ==================================================

export function canManageInventory(user) {
  return (
    ["Hospital", "Blood Bank"].includes(user.role) && user.is_verified === true
  );
}

export function canViewInventory(user) {
  return user.role === "ADMIN" || canManageInventory(user);
}

// ==================================================
// FILTERING
// ==================================================

export function filterInventory(items, filters) {
  const search = String(filters.search ?? "")
    .trim()
    .toLowerCase();

  return items.filter((item) => {
    if (item.active_status === false) {
      return false;
    }

    if (
      search &&
      !String(item.batch_number ?? "")
        .toLowerCase()

        .includes(search)
    ) {
      return false;
    }

    if (filters.blood_group && item.blood_group !== filters.blood_group) {
      return false;
    }

    if (
      filters.blood_component &&
      item.blood_component !== filters.blood_component
    ) {
      return false;
    }

    switch (filters.status) {
      case "available":
        return isUsable(item);

      case "low":
        return isLowStock(item);

      case "expiring":
        return isExpiringSoon(item);

      case "expired":
        return isExpired(item);

      case "empty":
        return !isExpired(item) && Number(item.units_available) === 0;

      default:
        return true;
    }
  });
}

// ==================================================
// MAIN INVENTORY PAGE
// ==================================================

export async function initializeInventory(user) {
  const message = byId("inventoryMessage");

  const formMessage = byId("inventoryFormMessage");

  const form = byId("inventoryForm");

  const canManage = canManageInventory(user);

  const state = {
    items: [],

    page: 1,

    editing: null,

    busy: false,

    saving: false,
  };

  if (!canViewInventory(user)) {
    byId("inventoryAccessDenied").hidden = false;

    return;
  }

  byId("inventoryContent").hidden = false;

  byId("inventoryReadOnly").hidden = canManage;

  byId("inventoryAddButton").hidden = !canManage;

  const modalElement = byId("inventoryModal");

  const modal = bootstrap.Modal.getOrCreateInstance(
    modalElement,

    {
      backdrop: "static",

      keyboard: false,
    },
  );

  function readFilters() {
    return {
      search: byId("inventorySearch").value,

      blood_group: byId("inventoryGroupFilter").value,

      blood_component: byId("inventoryComponentFilter").value,

      status: byId("inventoryStatusFilter").value,
    };
  }

  function renderStatus(item) {
    const container = element(
      "div",

      "d-flex flex-wrap gap-1",
    );

    if (isExpired(item)) {
      container.append(
        element(
          "span",

          "badge text-bg-danger",

          "Expired",
        ),
      );

      return container;
    }

    if (Number(item.units_available) === 0) {
      container.append(
        element(
          "span",

          "badge text-bg-secondary",

          "Out of stock",
        ),
      );

      return container;
    }

    if (isLowStock(item)) {
      container.append(
        element(
          "span",

          "badge text-bg-warning",

          "Low stock",
        ),
      );
    }

    if (isExpiringSoon(item)) {
      container.append(
        element(
          "span",

          "badge text-bg-warning",

          "Expiring soon",
        ),
      );
    }

    if (!container.children.length) {
      container.append(
        element(
          "span",

          isUsable(item) ? "badge text-bg-success" : "badge text-bg-secondary",

          isUsable(item) ? "Available" : "Unavailable",
        ),
      );
    }

    return container;
  }

  function renderTable() {
    const filtered = filterInventory(
      state.items,

      readFilters(),
    );

    const totalPages = Math.max(
      1,

      Math.ceil(filtered.length / PAGE_SIZE),
    );

    state.page = Math.min(
      state.page,

      totalPages,
    );

    const start = (state.page - 1) * PAGE_SIZE;

    const visible = filtered.slice(
      start,

      start + PAGE_SIZE,
    );

    const body = byId("inventoryTableBody");

    body.replaceChildren();

    byId("inventoryEmpty").hidden = visible.length > 0;

    byId("inventoryCount").textContent =
      `${filtered.length} matching batch(es)`;

    byId("inventoryPageInfo").textContent =
      `Page ${state.page} of ${totalPages}`;

    byId("inventoryPrevious").disabled = state.page <= 1;

    byId("inventoryNext").disabled = state.page >= totalPages;

    byId("inventoryPagination").hidden = filtered.length === 0;

    for (const item of visible) {
      const row = element("tr");

      const batch = element("td");

      batch.append(
        element(
          "strong",

          "d-block",

          item.batch_number,
        ),
      );

      if (item.institution_name) {
        batch.append(
          element(
            "small",

            "text-secondary",

            item.institution_name,
          ),
        );
      }

      const group = element("td");

      group.append(
        element(
          "span",

          "inventory-group",

          item.blood_group,
        ),
      );

      const expiry = element("td");

      expiry.append(
        element(
          "div",

          "",

          item.expiry_date,
        ),
      );

      const days = daysUntilExpiry(item);

      if (days !== null) {
        expiry.append(
          element(
            "small",

            isExpired(item) ? "text-danger" : "text-secondary",

            days < 0
              ? `${Math.abs(days)} day(s) overdue`
              : `${days} day(s) remaining`,
          ),
        );
      }

      const status = element("td");

      status.append(renderStatus(item));

      const actions = element("td");

      actions.append(
        createButton(
          canManage ? "Edit" : "View",

          "btn btn-outline-danger btn-sm",

          () => openBatch(item.uuid),
        ),
      );

      row.append(
        batch,

        group,

        element("td", "", item.blood_component),

        element("td", "", item.units_available),

        expiry,

        status,

        actions,
      );

      body.append(row);
    }
  }

  function renderSummary(summary = {}) {
    const active = state.items.filter((item) => item.active_status !== false);

    const usable = active.filter(isUsable);

    const availableUnits = usable.reduce(
      (sum, item) => sum + Number(item.units_available),

      0,
    );

    const expired = active.filter(isExpired).length;

    const expiring = active.filter(isExpiringSoon).length;

    const lowStock = active.filter(isLowStock).length;

    // Use the complete authorized inventory collection
    // for consistent usable-stock calculations.

    byId("inventoryAvailableUnits").textContent = availableUnits;

    byId("inventoryTotalBatches").textContent =
      summary.total_batches ?? active.length;

    byId("inventoryExpiringBatches").textContent = expiring;

    byId("inventoryExpiredBatches").textContent = expired;

    const alert = byId("inventoryExpiryAlert");

    alert.hidden = expiring === 0 && expired === 0 && lowStock === 0;

    alert.textContent =
      `${expiring} batch(es) expiring within 7 days, ` +
      `${expired} expired batch(es), ` +
      `${lowStock} low-stock batch(es). ` +
      "Review these records before stock allocation.";
  }

  async function refreshInventory() {
    if (state.busy) {
      return;
    }

    state.busy = true;

    byId("inventoryLoading").hidden = false;

    byId("inventoryAddButton").disabled = true;

    byId("inventoryFilterButton").disabled = true;

    byId("inventoryResetButton").disabled = true;

    byId("inventoryPrevious").disabled = true;

    byId("inventoryNext").disabled = true;

    byId("inventoryTableBody").replaceChildren();

    byId("inventoryEmpty").hidden = true;

    clearMessage(message);

    try {
      const items = await collectInventory();

      let summary = {};

      try {
        summary = extractSummary(await getInventorySummary());
      } catch {
        // The complete inventory collection remains
        // available for local summary calculations.
      }

      state.items = items;

      renderSummary(summary);

      renderTable();

      try {
        renderInventoryCharts(state.items);
      } catch {
        byId("inventoryChartNotice").textContent =
          "Inventory charts could not be displayed.";
      }
    } catch (error) {
      state.items = [];

      destroyInventoryCharts();

      byId("inventoryTableBody").replaceChildren();

      byId("inventoryCount").textContent = "Inventory unavailable";

      byId("inventoryPagination").hidden = true;

      byId("inventoryExpiryAlert").hidden = true;

      for (const id of [
        "inventoryAvailableUnits",

        "inventoryTotalBatches",

        "inventoryExpiringBatches",

        "inventoryExpiredBatches",
      ]) {
        byId(id).textContent = "--";
      }

      showMessage(
        message,

        error.message || "Unable to load inventory.",
      );
    } finally {
      state.busy = false;

      byId("inventoryLoading").hidden = true;

      byId("inventoryAddButton").disabled = false;

      byId("inventoryFilterButton").disabled = false;

      byId("inventoryResetButton").disabled = false;
    }
  }

  // ==============================================
  // CREATE AND EDIT FORM
  // ==============================================

  function resetForm() {
    form.reset();

    state.editing = null;

    clearMessage(formMessage);

    for (const input of form.querySelectorAll("input, select")) {
      input.disabled = false;
    }

    byId("inventoryUnits").removeAttribute("max");

    byId("inventoryUnits").max = "2147483647";

    byId("inventoryExpiryDate").min = todayDate();

    byId("inventorySaveButton").hidden = false;

    byId("inventoryEditNotice").hidden = true;
  }

  function openCreate() {
    if (!canManage || state.busy) {
      return;
    }

    resetForm();

    byId("inventoryModalTitle").textContent = "Add Blood Batch";

    byId("inventorySaveButton").textContent = "Save Batch";

    modal.show();
  }

  async function openBatch(uuid) {
    if (state.busy || state.saving) {
      return;
    }

    resetForm();

    clearMessage(message);

    state.busy = true;

    try {
      const item = extractInventory(await getInventory(uuid));

      state.editing = item;

      byId("inventoryModalTitle").textContent = canManage
        ? "Edit Blood Batch"
        : "Blood Batch Details";

      for (const name of [
        "batch_number",

        "blood_group",

        "blood_component",

        "expiry_date",

        "units_available",
      ]) {
        form.elements[name].value = item[name];
      }

      byId("inventoryExpiryDate").removeAttribute("min");

      for (const name of [
        "batch_number",

        "blood_group",

        "blood_component",

        "expiry_date",
      ]) {
        form.elements[name].disabled = true;
      }

      if (isExpired(item)) {
        byId("inventoryUnits").max = String(item.units_available);
      }

      byId("inventoryUnits").disabled = !canManage;

      byId("inventorySaveButton").hidden = !canManage;

      byId("inventorySaveButton").textContent = "Update Batch";

      byId("inventoryEditNotice").hidden = false;

      modal.show();
    } catch (error) {
      showMessage(message, error.message);
    } finally {
      state.busy = false;
    }
  }

  form.addEventListener("submit", async (event) => {
    event.preventDefault();

    if (!canManage || state.saving || state.busy || !form.reportValidity()) {
      return;
    }

    clearMessage(formMessage);

    let payload;

    try {
      payload = validateBatch(
        {
          batch_number: form.elements.batch_number.value,

          blood_group: form.elements.blood_group.value,

          blood_component: form.elements.blood_component.value,

          units_available: form.elements.units_available.value,

          expiry_date: form.elements.expiry_date.value,
        },

        state.editing,
      );
    } catch (error) {
      showMessage(formMessage, error.message);

      return;
    }

    state.saving = true;

    const saveButton = byId("inventorySaveButton");

    const controls = Array.from(
      form.querySelectorAll("input, select, button"),
    ).filter((control) => control !== saveButton);

    const previous = controls.map((control) => control.disabled);

    controls.forEach((control) => {
      control.disabled = true;
    });

    setLoading(saveButton, true, "Saving...");

    const wasEditing = Boolean(state.editing);

    try {
      if (wasEditing) {
        await updateInventory(
          state.editing.uuid,

          payload,
        );
      } else {
        await createInventory(payload);
      }

      modal.hide();

      state.page = 1;

      await refreshInventory();

      if (state.items.length) {
        showMessage(
          message,

          wasEditing
            ? "Blood batch updated successfully."
            : "Blood batch created successfully.",

          "success",
        );
      }
    } catch (error) {
      showMessage(formMessage, error.message);
    } finally {
      state.saving = false;

      controls.forEach((control, index) => {
        control.disabled = previous[index];
      });

      setLoading(saveButton, false);
    }
  });

  modalElement.addEventListener(
    "hide.bs.modal",

    (event) => {
      // Prevent accidental closure while saving.
      // Successful programmatic closure is allowed
      // after the API request finishes.

      if (state.saving && event.clickEvent) {
        event.preventDefault();
      }
    },
  );

  // ==============================================
  // FILTERS AND PAGINATION
  // ==============================================

  byId("inventoryFilterForm").addEventListener(
    "submit",

    (event) => {
      event.preventDefault();

      if (state.busy) {
        return;
      }

      state.page = 1;

      renderTable();
    },
  );

  byId("inventoryResetButton").addEventListener(
    "click",

    () => {
      byId("inventoryFilterForm").reset();

      state.page = 1;

      renderTable();
    },
  );

  byId("inventoryPrevious").addEventListener(
    "click",

    () => {
      if (!state.busy && state.page > 1) {
        state.page -= 1;

        renderTable();
      }
    },
  );

  byId("inventoryNext").addEventListener(
    "click",

    () => {
      if (!state.busy) {
        state.page += 1;

        renderTable();
      }
    },
  );

  byId("inventoryAddButton").addEventListener(
    "click",

    openCreate,
  );

  await refreshInventory();
}
