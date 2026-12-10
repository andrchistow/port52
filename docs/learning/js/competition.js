import { apiLearning, getToken } from "./api.js";
import { el, mount, renderAuthNav, showStatus } from "./ui.js";

renderAuthNav(document.querySelector("#authNav"));

const root = document.querySelector("#competitionRoot");
const slug = new URLSearchParams(location.search).get("slug") || "";

function statusLabel(task) {
  if (task.solved) return "Решено";
  if (task.my_status === "pending_review") return "На проверке";
  if (task.my_status === "failed") return "Не пройдено";
  return "Открыто";
}

function taskRow(task) {
  return el(
    "a",
    { class: `competition-task ${task.solved ? "is-solved" : ""}`, href: `task.html?slug=${encodeURIComponent(task.slug)}` },
    el("span", { class: "competition-task-mark" }, task.solved ? "✓" : task.kind === "code" ? "</>" : task.kind === "file" ? "↑" : "?"),
    el("div", { class: "competition-task-copy" }, el("strong", {}, task.title), el("span", { class: "mono" }, `${task.points} миль · ${statusLabel(task)}`)),
    el("span", { class: "competition-task-arrow" }, "→"),
  );
}

function render(data) {
  const competition = data.competition;
  mount(
    root,
    el(
      "section",
      { class: "competition-hero" },
      el("a", { class: "text-link", href: "competitions.html" }, "← Все соревнования"),
      el("div", { class: `competition-category competition-${competition.category}` }, competition.category_label),
      el("h1", {}, competition.title),
      el("p", { class: "learning-lead" }, competition.description),
      el(
        "div",
        { class: "competition-hero-meta" },
        el("span", {}, `${data.tasks.length} заданий`),
        el("span", {}, `${data.tasks.reduce((sum, task) => sum + task.points, 0)} миль максимум`),
        el("span", { class: "competition-my" }, `Мой результат: ${data.me.points} миль`),
      ),
    ),
    el(
      "div",
      { class: "competition-layout" },
      el(
        "section",
        { class: "competition-tasks" },
        el("div", { class: "eyebrow" }, "ЗАДАНИЯ"),
        ...data.tasks.map(taskRow),
        !getToken() ? el("p", { class: "muted" }, "Войди, чтобы отправлять решения.") : null,
      ),
      el(
        "aside",
        { class: "competition-board" },
        el("div", { class: "eyebrow" }, "ЭКИПАЖ"),
        el("h3", {}, "Результаты"),
        ...(data.scoreboard.length
          ? data.scoreboard.map((item) =>
              el(
                "div",
                { class: "competition-board-row" },
                el("span", { class: "mono" }, `#${item.rank}`),
                el("span", {}, item.name),
                el("strong", {}, `${item.points}`),
              ),
            )
          : [el("p", { class: "muted" }, "Пока никто не набрал мили.")]),
        data.me.rank ? el("p", { class: "mono" }, `Ты: #${data.me.rank} · ${data.me.points} миль`) : null,
      ),
    ),
  );
}

async function load() {
  try {
    const data = await apiLearning(`/competitions/${encodeURIComponent(slug)}`);
    render(data);
  } catch (error) {
    mount(root, el("div", { class: "learning-card" }, el("h1", {}, "Соревнование не найдено"), el("p", { class: "muted" }, error.message), el("a", { class: "button button-primary", href: "competitions.html" }, "Все соревнования")));
  }
}

load();
