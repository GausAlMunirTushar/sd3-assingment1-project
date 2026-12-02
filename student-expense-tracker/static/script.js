const expenseForm = document.getElementById("expenseForm");
const editingIdInput = document.getElementById("editingId");
const titleInput = document.getElementById("expenseTitle");
const categoryInput = document.getElementById("expenseCategory");
const amountInput = document.getElementById("expenseAmount");
const dateInput = document.getElementById("expenseDate");
const statusInput = document.getElementById("expenseStatus");
const addBtn = document.getElementById("addBtn");
const cancelEditBtn = document.getElementById("cancelEditBtn");
const formError = document.getElementById("formError");

let cachedExpenses = [];

// Default date to today
dateInput.value = new Date().toISOString().split("T")[0];

function showError(message) {
  formError.textContent = message;
  formError.classList.remove("hidden");
}

function clearError() {
  formError.textContent = "";
  formError.classList.add("hidden");
}

// 1. READ (GET /api/expenses)
async function loadExpenses(customHeader = null, customPayload = null) {
  const res = await fetch("/api/expenses");
  const data = await res.json();
  cachedExpenses = data.expenses || [];
  renderSummary(data);
  renderExpenses(cachedExpenses);

  const label = customHeader || "Last API Call: GET /api/expenses -> Status: 200 OK (READ)";
  const payload = customPayload || data;
  document.getElementById("apiActionLabel").textContent = label;
  document.getElementById("apiJsonOutput").textContent = JSON.stringify(payload, null, 2);
}

function renderSummary(data) {
  document.getElementById("totalAmount").textContent = `৳${Number(data.total_amount || 0).toFixed(2)}`;
  document.getElementById("paidAmount").textContent = `৳${Number(data.paid_amount || 0).toFixed(2)}`;
  document.getElementById("unpaidAmount").textContent = `৳${Number(data.unpaid_amount || 0).toFixed(2)}`;
  document.getElementById("totalCount").textContent = data.count || 0;
}

function renderExpenses(expenses) {
  const list = document.getElementById("expenseList");
  list.innerHTML = "";

  if (expenses.length === 0) {
    list.innerHTML = '<li class="expense-item">No expenses recorded yet. Add one above!</li>';
    return;
  }

  expenses.forEach((exp) => {
    const li = document.createElement("li");
    li.className = "expense-item" + (exp.status === "Unpaid" ? " unpaid" : "");
    const nextStatus = exp.status === "Paid" ? "Unpaid" : "Paid";
    const statusClass = exp.status === "Paid" ? "paid" : "unpaid";

    li.innerHTML = `
      <div class="expense-info">
        <div>
          <strong>#${exp.id} ${escapeHtml(exp.title)}</strong>
          <span class="amount-pill"> — ৳${Number(exp.amount).toFixed(2)}</span>
        </div>
        <div class="expense-meta">
          <span class="badge">${escapeHtml(exp.category)}</span>
          <span class="badge ${statusClass}">${escapeHtml(exp.status)}</span>
          <span>Date: ${escapeHtml(exp.expense_date)}</span>
        </div>
      </div>
      <div class="actions">
        <button type="button" onclick="startEdit(${exp.id})">Edit</button>
        <button type="button" onclick="toggleStatus(${exp.id}, '${nextStatus}')">Mark ${nextStatus}</button>
        <button type="button" class="btn-del" onclick="deleteExpense(${exp.id})">Delete</button>
      </div>
    `;
    list.appendChild(li);
  });
}

function escapeHtml(str) {
  return String(str)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

// 2. CREATE (POST /api/expenses) & UPDATE (PUT /api/expenses/<id>)
expenseForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  clearError();

  const title = titleInput.value.trim();
  const category = categoryInput.value;
  const amount = parseFloat(amountInput.value);
  const expense_date = dateInput.value;
  const status = statusInput.value;

  if (!title) return showError("Please enter an expense title.");
  if (isNaN(amount) || amount <= 0) return showError("Please enter a valid amount greater than 0.");
  if (!expense_date) return showError("Please select an expense date.");

  const editId = editingIdInput.value;
  const url = editId ? `/api/expenses/${editId}` : "/api/expenses";
  const method = editId ? "PUT" : "POST";

  const res = await fetch(url, {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title, category, amount, expense_date, status }),
  });
  const result = await res.json();

  if (!res.ok) {
    return showError(result.error || "Request failed.");
  }

  resetForm();
  const actionLabel = editId
    ? `Last API Call: PUT /api/expenses/${editId} -> Status: 200 OK (UPDATE)`
    : "Last API Call: POST /api/expenses -> Status: 201 Created (CREATE)";
  await loadExpenses(actionLabel, result);
});

function startEdit(id) {
  const exp = cachedExpenses.find((item) => item.id === id);
  if (!exp) return;
  editingIdInput.value = exp.id;
  titleInput.value = exp.title;
  categoryInput.value = exp.category;
  amountInput.value = exp.amount;
  dateInput.value = exp.expense_date;
  statusInput.value = exp.status;
  addBtn.textContent = "Save Update (PUT)";
  cancelEditBtn.classList.remove("hidden");
  titleInput.focus();
}

function resetForm() {
  editingIdInput.value = "";
  titleInput.value = "";
  amountInput.value = "";
  dateInput.value = new Date().toISOString().split("T")[0];
  statusInput.value = "Paid";
  addBtn.textContent = "+ Add Expense";
  cancelEditBtn.classList.add("hidden");
  clearError();
}

cancelEditBtn.addEventListener("click", resetForm);

// 3. UPDATE Status Toggle (PUT /api/expenses/<id>)
async function toggleStatus(id, newStatus) {
  const res = await fetch(`/api/expenses/${id}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ status: newStatus }),
  });
  const result = await res.json();
  await loadExpenses(`Last API Call: PUT /api/expenses/${id} -> Status: 200 OK (UPDATE)`, result);
}

// 4. DELETE (DELETE /api/expenses/<id>)
async function deleteExpense(id) {
  if (!confirm(`Are you sure you want to delete Expense #${id}?`)) return;
  const res = await fetch(`/api/expenses/${id}`, { method: "DELETE" });
  const result = await res.json();
  await loadExpenses(`Last API Call: DELETE /api/expenses/${id} -> Status: 200 OK (DELETE)`, result);
}

loadExpenses();
