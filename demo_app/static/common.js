export const byId = (id) => document.getElementById(id);

export const money = (cents) => `$${(cents / 100).toFixed(2)}`;

export function addRow(body, cells) {
  const row = body.insertRow();
  for (const { text, className = "" } of cells) {
    const cell = row.insertCell();
    cell.textContent = text;
    cell.className = className;
  }
  return row;
}

export async function api(path, { method = "GET", body, headers = {} } = {}) {
  const response = await fetch(`/api${path}`, {
    method,
    headers: { "Content-Type": "application/json", ...headers },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.message || "Something went wrong. Please try again.");
  }
  return data;
}

// Runs a user action, showing its error (if any) and blocking double submits.
export async function run(button, action) {
  byId("error").textContent = "";
  if (button) button.disabled = true;
  try {
    await action();
  } catch (error) {
    byId("error").textContent = error.message;
  } finally {
    if (button) button.disabled = false;
  }
}
