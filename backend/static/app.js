/*
 * app.js
 * All frontend logic for the Repayment Register.
 * No framework — plain fetch() calls against /api/records, matching the
 * "Easy level, simple and clear" brief.
 */

const API_BASE = "/api/records";

// -- element references --------------------------------------------------
const els = {
  summaryStrip: document.getElementById("summaryStrip"),
  searchInput: document.getElementById("searchInput"),
  statusFilter: document.getElementById("statusFilter"),
  loadingState: document.getElementById("loadingState"),
  errorState: document.getElementById("errorState"),
  errorMessage: document.getElementById("errorMessage"),
  emptyState: document.getElementById("emptyState"),
  noResultsState: document.getElementById("noResultsState"),
  tableWrap: document.getElementById("tableWrap"),
  ledgerBody: document.getElementById("ledgerBody"),
  retryBtn: document.getElementById("retryBtn"),
  clearFiltersBtn: document.getElementById("clearFiltersBtn"),
  newEntryBtn: document.getElementById("newEntryBtn"),
  emptyNewBtn: document.getElementById("emptyNewBtn"),
  modalBackdrop: document.getElementById("modalBackdrop"),
  modalTitle: document.getElementById("modalTitle"),
  modalCloseBtn: document.getElementById("modalCloseBtn"),
  cancelBtn: document.getElementById("cancelBtn"),
  recordForm: document.getElementById("recordForm"),
  formError: document.getElementById("formError"),
  entryId: document.getElementById("entryId"),
  memberId: document.getElementById("memberId"),
  memberName: document.getElementById("memberName"),
  loanAmount: document.getElementById("loanAmount"),
  repayment: document.getElementById("repayment"),
  dueDate: document.getElementById("dueDate"),
  toast: document.getElementById("toast"),
};

let allRecordsHadDataOnce = false; // tracks whether the register has ever had any record at all
let lastKnownTotalCount = null;

// -- helpers --------------------------------------------------------------
function formatCurrency(n) {
  return "₹" + Number(n).toLocaleString("en-IN", { maximumFractionDigits: 2 });
}

function badgeClass(status) {
  if (status === "Overdue") return "badge badge-overdue";
  if (status === "Closed") return "badge badge-closed";
  return "badge badge-active";
}

function showOnly(panel) {
  const panels = [els.loadingState, els.errorState, els.emptyState, els.noResultsState, els.tableWrap];
  panels.forEach((p) => (p.hidden = p !== panel));
}

function showToast(message, isError = false) {
  els.toast.textContent = message;
  els.toast.className = "toast" + (isError ? " error" : "");
  els.toast.hidden = false;
  clearTimeout(showToast._t);
  showToast._t = setTimeout(() => (els.toast.hidden = true), 3000);
}

// -- rendering --------------------------------------------------------------
function renderSummary(records) {
  const totalOutstanding = records.reduce((sum, r) => sum + r.balance, 0);
  const overdueCount = records.filter((r) => r.status === "Overdue").length;
  const activeCount = records.filter((r) => r.status === "Active").length;
  const closedCount = records.filter((r) => r.status === "Closed").length;

  els.summaryStrip.innerHTML = `
    <div class="summary-card">
      <div class="label">Total records</div>
      <div class="value">${records.length}</div>
    </div>
    <div class="summary-card overdue">
      <div class="label">Overdue accounts</div>
      <div class="value">${overdueCount}</div>
    </div>
    <div class="summary-card">
      <div class="label">Active accounts</div>
      <div class="value">${activeCount}</div>
    </div>
    <div class="summary-card green">
      <div class="label">Outstanding balance</div>
      <div class="value">${formatCurrency(totalOutstanding)}</div>
    </div>
  `;
}

function renderTable(records) {
  els.ledgerBody.innerHTML = records
    .map((r) => {
      const overdueText = r.days_overdue > 0 ? `${r.days_overdue}d` : "—";
      return `
      <tr data-id="${r.entry_id}">
        <td data-label="Member">
          <div class="member-name">${escapeHtml(r.member_name)}</div>
          <div class="member-id">${escapeHtml(r.member_id)}</div>
        </td>
        <td class="num" data-label="Loan">${formatCurrency(r.loan_amount)}</td>
        <td class="num" data-label="Repaid">${formatCurrency(r.repayment)}</td>
        <td class="num" data-label="Balance">${formatCurrency(r.balance)}</td>
        <td data-label="Due date">${r.due_date}</td>
        <td class="num" data-label="Overdue">${overdueText}</td>
        <td data-label="Status"><span class="${badgeClass(r.status)}">${r.status}</span></td>
        <td class="actions-cell" data-label="">
          <button class="row-edit-btn" data-edit="${r.entry_id}">Edit</button>
        </td>
      </tr>`;
    })
    .join("");

  els.ledgerBody.querySelectorAll("[data-edit]").forEach((btn) => {
    btn.addEventListener("click", () => openEditModal(Number(btn.dataset.edit)));
  });
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}

// -- data loading -------------------------------------------------------
async function loadRecords() {
  showOnly(els.loadingState);
  els.summaryStrip.innerHTML = "";

  const search = els.searchInput.value.trim();
  const status = els.statusFilter.value;
  const params = new URLSearchParams();
  if (search) params.set("search", search);
  if (status && status !== "all") params.set("status", status);

  try {
    const res = await fetch(`${API_BASE}?${params.toString()}`);
    if (!res.ok) {
      const body = await safeJson(res);
      throw new Error(body?.error || `Server returned ${res.status}`);
    }
    const body = await res.json();
    const records = body.records || [];

    if (lastKnownTotalCount === null || (!search && status === "all")) {
      lastKnownTotalCount = records.length;
    }

    renderSummary(records);

    if (records.length === 0) {
      if (lastKnownTotalCount === 0) {
        showOnly(els.emptyState);
      } else {
        showOnly(els.noResultsState);
      }
      return;
    }

    renderTable(records);
    showOnly(els.tableWrap);
  } catch (err) {
    els.errorMessage.textContent = err.message || "Please check your connection and try again.";
    showOnly(els.errorState);
  }
}

async function safeJson(res) {
  try {
    return await res.json();
  } catch {
    return null;
  }
}

// -- modal / form ---------------------------------------------------------
function openNewModal() {
  els.modalTitle.textContent = "New Entry";
  els.recordForm.reset();
  els.entryId.value = "";
  els.formError.hidden = true;
  els.modalBackdrop.hidden = false;
  els.memberId.focus();
}

async function openEditModal(entryId) {
  try {
    const res = await fetch(`${API_BASE}/${entryId}`);
    if (!res.ok) throw new Error("Could not load this record.");
    const body = await res.json();
    const r = body.record;

    els.modalTitle.textContent = "Edit Entry";
    els.entryId.value = r.entry_id;
    els.memberId.value = r.member_id;
    els.memberName.value = r.member_name;
    els.loanAmount.value = r.loan_amount;
    els.repayment.value = r.repayment;
    els.dueDate.value = r.due_date;
    els.formError.hidden = true;
    els.modalBackdrop.hidden = false;
  } catch (err) {
    showToast(err.message, true);
  }
}

function closeModal() {
  els.modalBackdrop.hidden = true;
}

async function handleFormSubmit(e) {
  e.preventDefault();
  els.formError.hidden = true;

  const payload = {
    member_id: els.memberId.value.trim(),
    member_name: els.memberName.value.trim(),
    loan_amount: els.loanAmount.value,
    repayment: els.repayment.value,
    due_date: els.dueDate.value,
  };

  const id = els.entryId.value;
  const isEdit = Boolean(id);
  const url = isEdit ? `${API_BASE}/${id}` : API_BASE;
  const method = isEdit ? "PUT" : "POST";

  const saveBtn = document.getElementById("saveBtn");
  saveBtn.disabled = true;
  saveBtn.textContent = "Saving…";

  try {
    const res = await fetch(url, {
      method,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const body = await safeJson(res);

    if (!res.ok) {
      throw new Error((body && body.error) || "Could not save this record.");
    }

    closeModal();
    showToast(isEdit ? "Entry updated." : "Entry added.");
    lastKnownTotalCount = null; // force a recount on next load
    await loadRecords();
  } catch (err) {
    els.formError.textContent = err.message;
    els.formError.hidden = false;
  } finally {
    saveBtn.disabled = false;
    saveBtn.textContent = "Save entry";
  }
}

// -- events ---------------------------------------------------------------
let searchDebounce;
els.searchInput.addEventListener("input", () => {
  clearTimeout(searchDebounce);
  searchDebounce = setTimeout(loadRecords, 250);
});
els.statusFilter.addEventListener("change", loadRecords);
els.retryBtn.addEventListener("click", loadRecords);
els.clearFiltersBtn.addEventListener("click", () => {
  els.searchInput.value = "";
  els.statusFilter.value = "all";
  loadRecords();
});
els.newEntryBtn.addEventListener("click", openNewModal);
els.emptyNewBtn.addEventListener("click", openNewModal);
els.modalCloseBtn.addEventListener("click", closeModal);
els.cancelBtn.addEventListener("click", closeModal);
els.modalBackdrop.addEventListener("click", (e) => {
  if (e.target === els.modalBackdrop) closeModal();
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && !els.modalBackdrop.hidden) closeModal();
});
els.recordForm.addEventListener("submit", handleFormSubmit);

// -- init -------------------------------------------------------------------
loadRecords();
