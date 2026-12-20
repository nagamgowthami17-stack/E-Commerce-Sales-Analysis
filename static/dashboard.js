const numberFormat = new Intl.NumberFormat(undefined, { maximumFractionDigits: 0 });
const moneyFormat = new Intl.NumberFormat(undefined, { style: "currency", currency: "GBP", maximumFractionDigits: 2 });
const setError = (elementId, message) => {
  const element = document.getElementById(elementId);
  if (element) element.innerHTML = `<tr><td colspan="3" class="error">${message}</td></tr>`;
};

async function loadDashboard() {
  try {
    const response = await fetch("/api/dashboard");
    if (!response.ok) throw new Error("Dashboard data could not be loaded.");
    const data = await response.json();
    document.getElementById("revenue").textContent = moneyFormat.format(data.kpis.total_revenue);
    document.getElementById("orders").textContent = numberFormat.format(data.kpis.total_orders);
    document.getElementById("customers").textContent = numberFormat.format(data.kpis.total_customers);
    document.getElementById("products-count").textContent = numberFormat.format(data.kpis.total_products);

    document.getElementById("products-table").innerHTML = data.top_products.map((item, index) =>
      `<tr><td><span class="product-cell"><span class="product-rank">${String(index + 1).padStart(2, "0")}</span>${escapeHtml(item.product)}</span></td><td>${numberFormat.format(item.units_sold)}</td><td class="align-right money">${moneyFormat.format(item.revenue)}</td></tr>`
    ).join("");
    document.getElementById("categories-table").innerHTML = data.categories.map((item) =>
      `<tr><td>${escapeHtml(item.category)}</td><td class="align-right money">${moneyFormat.format(item.revenue)}</td></tr>`
    ).join("");
    document.getElementById("countries-table").innerHTML = data.countries.map((item) =>
      `<tr><td>${escapeHtml(item.country)}</td><td>${numberFormat.format(item.orders)}</td><td class="align-right money">${moneyFormat.format(item.revenue)}</td></tr>`
    ).join("");
  } catch (error) {
    document.getElementById("revenue").textContent = "Unavailable";
    document.getElementById("orders").textContent = "—";
    document.getElementById("customers").textContent = "—";
    document.getElementById("products-count").textContent = "—";
    setError("products-table", error.message);
    setError("categories-table", error.message);
    setError("countries-table", error.message);
  }
}

async function loadInsights() {
  const container = document.getElementById("insights-list");
  try {
    const response = await fetch("/api/insights");
    if (!response.ok) throw new Error("Insights could not be loaded.");
    const result = await response.json();
    container.innerHTML = result.insights.map((item) =>
      `<article class="insight-item"><h3>${escapeHtml(item.title)}</h3><p>${escapeHtml(item.detail)}</p></article>`
    ).join("");
  } catch (error) {
    container.innerHTML = `<p class="error">${escapeHtml(error.message)}</p>`;
  }
}

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, (character) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  })[character]);
}

loadDashboard();
loadInsights();
