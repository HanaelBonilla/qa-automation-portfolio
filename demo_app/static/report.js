import { addRow, api, byId, money, run } from "./common.js";

function render(rows) {
  byId("rows").replaceChildren();
  for (const row of rows) {
    addRow(byId("rows"), [
      { text: row.sales_date },
      { text: row.paid_orders },
      { text: money(row.gross_cents), className: "money" },
      { text: money(row.refunds_cents), className: "money" },
      { text: money(row.net_cents), className: "money" },
    ]);
  }
}

run(null, async () => render(await api("/reports/daily-sales")));

byId("refresh").addEventListener("click", (event) =>
  run(event.target, async () =>
    render(await api("/reports/daily-sales/refresh", { method: "POST" }))
  )
);
