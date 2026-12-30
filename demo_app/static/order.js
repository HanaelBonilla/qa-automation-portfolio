import { addRow, api, byId, money, run } from "./common.js";

const path = `/orders/${window.location.pathname.split("/").pop()}`;
const payForm = byId("pay-form");
const refundForm = byId("refund-form");
const show = (id, text) => {
  document.querySelector(`[data-testid="${id}"]`).textContent = text;
};

function render(order) {
  show("customer", order.customer_name);
  show("status", order.status.replace("_", " "));
  for (const field of ["subtotal", "discount", "tax", "total", "refunded"]) {
    show(field, money(order[`${field}_cents`]));
  }
  byId("lines").replaceChildren();
  for (const item of order.items) {
    addRow(byId("lines"), [
      { text: item.name },
      { text: item.quantity },
      { text: money(item.unit_price_cents), className: "money" },
      { text: money(item.line_total_cents), className: "money" },
    ]);
  }
  payForm.hidden = order.status !== "pending";
  refundForm.hidden = !["paid", "partially_refunded"].includes(order.status);
}

run(null, async () => render(await api(path)));

payForm.addEventListener("submit", (event) => {
  event.preventDefault();
  run(payForm.querySelector("button"), async () => {
    const body = { card_token: payForm.elements.card.value };
    const headers = { "Idempotency-Key": crypto.randomUUID() };
    render(await api(`${path}/payments`, { method: "POST", body, headers }));
  });
});

refundForm.addEventListener("submit", (event) => {
  event.preventDefault();
  run(refundForm.querySelector("button"), async () => {
    const amount = Math.round(Number(refundForm.elements.amount.value) * 100);
    render(await api(`${path}/refunds`, { method: "POST", body: { amount_cents: amount } }));
    refundForm.reset();
  });
});
