import { addRow, api, byId, money, run } from "./common.js";

const form = byId("order-form");

run(null, async () => {
  for (const product of await api("/products")) {
    const row = addRow(byId("products"), [
      { text: product.name },
      { text: money(product.unit_price_cents), className: "money" },
      { text: product.stock },
      { text: "" },
    ]);
    const input = document.createElement("input");
    Object.assign(input, { type: "number", min: 0, max: 100, value: 0, name: product.sku });
    input.setAttribute("aria-label", `Quantity of ${product.name}`);
    row.cells[3].append(input);
  }
});

form.addEventListener("submit", (event) => {
  event.preventDefault();
  run(form.querySelector("button"), async () => {
    const items = [...byId("products").querySelectorAll("input")]
      .map((input) => ({ sku: input.name, quantity: Number(input.value) }))
      .filter((item) => item.quantity > 0);
    if (items.length === 0) throw new Error("Add at least one product.");
    const order = await api("/orders", {
      method: "POST",
      body: { customer_name: form.elements.customer.value, items },
    });
    window.location.assign(`/orders/${order.id}`);
  });
});
