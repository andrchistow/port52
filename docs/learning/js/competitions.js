import { apiLearning, getToken } from "./api.js";
import { el, mount, renderAuthNav, showStatus } from "./ui.js";

renderAuthNav(document.querySelector("#authNav"));

const filters = document.querySelector("#competitionFilters");
const grid = document.querySelector("#competitionGrid");
const statusNode = document.querySelector("#competitionStatus");
let all = [];
let category = new URLSearchParams(location.search).get("category") || "";

function renderFilters(categories) {
  const items = [["", "Все"], ...Object.entries(categories || {})];
  filters.replaceChildren(
    ...items.map(([key, label]) =>
      el(
        "button",
        {
          class: `competition-chip ${category === key ? "active" : ""}`,
          type: "button",
          dataset: { category: key },
          on: {
            click: () => {
              category = key;
              renderFilters(categories);
              renderGrid();
            },
          },
        },
        label,
      ),
    ),
  );
}

function renderGrid() {
  const items = all.filter((item) => !category || item.category === category);
  if (!items.length) {
    mount(grid, el("div", { class: "learning-card" }, el("h3", {}, "В этой гавани пока тихо"), el("p", { class: "muted" }, "Соревнования появятся позже.")));
    return;
  }
  mount(
    grid,
    ...items.map((item) =>
      el(
        "article",
        { class: "competition-card" },
        el(
          "div",
          { class: `competition-card-top competition-${item.category}` },
          el("span", { class: "mono" }, item.category_label),
          el("span", { class: "mono" }, `${item.max_points} миль`),
        ),
        el("h3", {}, el("a", { href: `competition.html?slug=${encodeURIComponent(item.slug)}` }, item.title)),
        el("p", { class: "muted" }, item.short_description),
        el(
          "div",
          { class: "competition-meta" },
          el("span", {}, `${item.tasks_count} заданий`),
          el("span", {}, getToken() ? `${item.my_points} моих миль` : "войди, чтобы решать"),
        ),
        el(
          "a",
          { class: "button button-outline competition-action", href: `competition.html?slug=${encodeURIComponent(item.slug)}` },
          "Открыть соревнование",
        ),
      ),
    ),
  );
}

async function load() {
  if (!getToken()) {
    // Каталог можно смотреть без входа, но решение потребует аккаунт.
  }
  try {
    const data = await apiLearning("/competitions");
    all = data.items || [];
    const categories = data.categories || {};
    if (category && !Object.hasOwn(categories, category)) category = "";
    renderFilters(categories);
    renderGrid();
  } catch (error) {
    showStatus(statusNode, error.message, "error");
  }
}

load();
