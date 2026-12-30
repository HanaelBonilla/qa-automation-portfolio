// Smoke test: a few users for a short time. It answers "is it healthy and correct
// under light load?", not "how much load can it take?".
import http from "k6/http";
import { check, sleep } from "k6";

const BASE_URL = __ENV.BASE_URL || "http://127.0.0.1:8000";
const JSON_HEADERS = { headers: { "Content-Type": "application/json" } };

export const options = {
  vus: 5,
  duration: "20s",
  thresholds: {
    checks: ["rate==1"],
    http_req_failed: ["rate==0"],
    http_req_duration: ["p(95)<300"],
  },
};

export default function () {
  check(http.get(`${BASE_URL}/api/products`), {
    "catalog is available": (response) => response.status === 200,
  });

  const payload = JSON.stringify({
    customer_name: "Load Test",
    items: [{ sku: "NOTEBOOK", quantity: 2 }],
  });
  const created = http.post(`${BASE_URL}/api/orders`, payload, JSON_HEADERS);
  const correct = check(created, {
    "order is created": (response) => response.status === 201,
    "total is correct under load": (response) => response.json("total_cents") === 10170,
  });

  // Cancelling returns the stock, so the test never runs out of products.
  if (correct) {
    const cancelled = http.post(`${BASE_URL}/api/orders/${created.json("id")}/cancel`);
    check(cancelled, { "order is cancelled": (response) => response.status === 200 });
  }
  sleep(0.5);
}
