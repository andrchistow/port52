import { apiLearning, getToken } from "./api.js";
import { el, mount, renderAuthNav } from "./ui.js";

renderAuthNav(document.querySelector("#authNav"));

const root = document.querySelector("#leaderboardContent");
let period = "week";

function medal(badge) {
  return { gold: "🥇", silver: "🥈", bronze: "🥉" }[badge] || "";
}

function podium(items) {
  if (!items.length) return el("p", { class: "muted" }, "Пока нет участников.");
  const byRank = new Map(items.slice(0, 3).map((item) => [item.rank, item]));
  const order = [2, 1, 3];
  return el(
    "div",
    { class: "podium" },
    ...order.map((rank) => {
      const item = byRank.get(rank);
      if (!item) return el("div", { class: "podium-card is-empty" });
      return el(
        "div",
        { class: `podium-card podium-${item.badge} ${item.is_me ? "is-me" : ""}` },
        el("div", { class: "podium-medal" }, medal(item.badge)),
        el("div", { class: "podium-rank" }, `#${item.rank}`),
        el("strong", {}, item.name),
        el("span", { class: "podium-xp" }, `${item.xp} миль`),
        item.is_demo ? el("span", { class: "demo-tag" }, "demo") : null,
      );
    }),
  );
}

function row(item, topXp) {
  return el(
    "div",
    { class: `leaderboard-row ${item.is_me ? "is-me" : ""}` },
    el("span", { class: "leaderboard-rank" }, item.rank ? String(item.rank) : "—"),
    el("div", { class: "leaderboard-name" }, el("strong", {}, item.name), item.is_demo ? el("span", { class: "demo-tag" }, "demo") : null),
    el("div", { class: "leaderboard-bar" }, el("span", { style: `width:${topXp ? Math.max(4, (item.xp / topXp) * 100) : 0}%` })),
    el("span", { class: "leaderboard-xp" }, `${item.xp} миль`),
    el("span", { class: "leaderboard-badge" }, medal(item.badge)),
  );
}

function render(data) {
  const topXp = data.items[0]?.xp || data.me.xp || 1;
  const rest = data.items.filter((item) => !item.badge);
  const meInTop = data.items.some((item) => item.is_me);
  mount(
    root,
    podium(data.items),
    el(
      "section",
      { class: "leaderboard-card" },
      el("div", { class: "leaderboard-card-head" }, el("div", { class: "eyebrow" }, "ЭКИПАЖ"), el("span", { class: "mono" }, `${data.total_participants} в экипаже`)),
      el("div", { class: "leaderboard-list" }, ...rest.map((item) => row(item, topXp))),
      !meInTop && data.me.rank ? row(data.me, topXp) : null,
      !meInTop && !data.me.rank ? el("p", { class: "muted" }, "Ты пока без миль за этот период. Пройди урок — и появишься в таблице.") : null,
    ),
    el(
      "div",
      { class: "leaderboard-actions" },
      el("a", { class: "button button-primary", href: "course.html?slug=python-fundamentals" }, "Заработать мили"),
      el("a", { class: "text-link", href: "stats.html" }, "Мой прогресс →"),
    ),
  );
}

async function load() {
  if (!getToken()) {
    mount(root, el("div", { class: "learning-card" }, el("h3", {}, "Войди, чтобы увидеть рейтинг"), el("a", { class: "button button-primary", href: "login.html" }, "Войти")));
    return;
  }
  try {
    const data = await apiLearning(`/leaderboard?period=${period}`);
    render(data);
  } catch (error) {
    mount(root, el("div", { class: "learning-card" }, el("h3", {}, "Рейтинг недоступен"), el("p", { class: "muted" }, error.message)));
  }
}

document.querySelectorAll("[data-period]").forEach((button) => {
  button.addEventListener("click", () => {
    document.querySelectorAll("[data-period]").forEach((item) => item.classList.toggle("active", item === button));
    period = button.dataset.period;
    load();
  });
});

load();
