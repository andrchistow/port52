import { apiLearning, getToken } from "./api.js";
import { el, mount, progressBar, renderAuthNav } from "./ui.js";

renderAuthNav(document.querySelector("#authNav"));

const root = document.querySelector("#statsContent");
const NS = "http://www.w3.org/2000/svg";

function svg(tag, attrs = {}) {
  const node = document.createElementNS(NS, tag);
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
  return node;
}

function masteryLabel(state) {
  return {
    learning: "в процессе",
    practicing: "тренируется",
    mastered: "освоено",
    needs_review: "требует повторения",
  }[state] || state;
}

function shortSkill(title) {
  const map = {
    "Программа и интерпретатор": "Программа",
    "Вывод: print": "Вывод",
    "Ввод: input": "Ввод",
    "Преобразование типов": "Типы",
  };
  return map[title] || title.split(" ").slice(0, 2).join(" ");
}

function plural(n, one, few, many) {
  const value = Math.abs(n) % 100;
  const last = value % 10;
  if (value > 10 && value < 20) return many;
  if (last === 1) return one;
  if (last >= 2 && last <= 4) return few;
  return many;
}

function radar(skills) {
  const items = skills.slice(0, 6);
  const size = 360;
  const center = size / 2;
  const radius = 118;
  const step = (Math.PI * 2) / items.length;
  const chart = svg("svg", {
    viewBox: `0 0 ${size} ${size}`,
    class: "skill-radar",
    role: "img",
    "aria-label": "Карта освоения навыков",
  });

  for (const percent of [0.25, 0.5, 0.75, 1]) {
    const points = items
      .map((_, i) => {
        const angle = -Math.PI / 2 + i * step;
        return `${center + Math.cos(angle) * radius * percent},${center + Math.sin(angle) * radius * percent}`;
      })
      .join(" ");
    chart.append(svg("polygon", { points, class: "radar-grid" }));
  }

  items.forEach((_, i) => {
    const angle = -Math.PI / 2 + i * step;
    chart.append(
      svg("line", {
        x1: center,
        y1: center,
        x2: center + Math.cos(angle) * radius,
        y2: center + Math.sin(angle) * radius,
        class: "radar-axis",
      }),
    );
  });

  const points = items
    .map((skill, i) => {
      const angle = -Math.PI / 2 + i * step;
      const value = Math.max(0.06, Math.min(1, (skill.score || 0) / 100));
      return `${center + Math.cos(angle) * radius * value},${center + Math.sin(angle) * radius * value}`;
    })
    .join(" ");
  chart.append(svg("polygon", { points, class: "radar-value" }));

  items.forEach((skill, i) => {
    const angle = -Math.PI / 2 + i * step;
    const x = center + Math.cos(angle) * (radius + 26);
    const y = center + Math.sin(angle) * (radius + 26);
    const label = svg("text", {
      x,
      y,
      class: "radar-label",
      "text-anchor": x < center - 10 ? "end" : x > center + 10 ? "start" : "middle",
    });
    label.textContent = shortSkill(skill.title);
    chart.append(label);
  });

  return chart;
}

function achievements(data, reviews) {
  const items = [
    { title: "Первый урок", text: "Завершён хотя бы один урок", done: data.completed_lessons >= 1 },
    { title: "Первые шаги", text: "50 миль", done: data.xp >= 50 },
    { title: "В деле", text: "100 миль", done: data.xp >= 100 },
    { title: "Три навыка", text: "Есть свидетельства по трём навыкам", done: data.skills.filter((skill) => skill.evidence_count > 0).length >= 3 },
    { title: "Память", text: "Есть темы для повторения", done: (reviews.items || []).length > 0 },
  ];
  return el(
    "div",
    { class: "achievement-grid" },
    ...items.map((item) =>
      el(
        "div",
        { class: `achievement ${item.done ? "is-done" : ""}` },
        el("span", { class: "achievement-mark" }, item.done ? "✓" : "·"),
        el("div", {}, el("strong", {}, item.title), el("span", {}, item.text)),
      ),
    ),
  );
}

function weakSkills(skills) {
  const items = skills
    .filter((skill) => skill.evidence_count > 0)
    .sort((a, b) => a.score - b.score)
    .slice(0, 4);
  if (!items.length) {
    return el("p", { class: "muted" }, "Пройди первый урок — здесь появятся слабые темы.");
  }
  return el(
    "div",
    { class: "weak-list" },
    ...items.map((skill) =>
      el(
        "div",
        { class: "weak-item" },
        el("div", {}, el("strong", {}, skill.title), el("span", { class: `skill-state skill-state-${skill.state}` }, masteryLabel(skill.state))),
        progressBar(skill.score / 100),
        skill.lesson_key
          ? el("a", { class: "text-link", href: `lesson.html?key=${encodeURIComponent(skill.lesson_key)}` }, "Повторить →")
          : null,
      ),
    ),
  );
}

function xpTimeline(items) {
  if (!items.length) return el("p", { class: "muted" }, "Пока нет начислений.");
  return el(
    "div",
    { class: "xp-timeline" },
    ...items.slice(0, 8).map((item) =>
      el(
        "div",
        { class: "xp-row" },
        el("span", { class: "xp-dot" }),
        el("div", {}, el("strong", {}, item.label), el("span", { class: "mono" }, new Date(item.created_at).toLocaleDateString("ru-RU", { day: "numeric", month: "short" }))),
        el("span", { class: "xp-amount" }, `+${item.xp}`),
      ),
    ),
  );
}

async function load() {
  if (!getToken()) {
    mount(root, el("div", { class: "learning-card" }, el("h3", {}, "Войди, чтобы увидеть прогресс"), el("a", { class: "button button-primary", href: "login.html" }, "Войти")));
    return;
  }
  try {
    const [data, history, reviews] = await Promise.all([
      apiLearning("/users/me/gamification"),
      apiLearning("/users/me/xp-history"),
      apiLearning("/reviews/due"),
    ]);
    const skills = data.skills || [];
    const skillWithEvidence = skills.filter((skill) => skill.evidence_count > 0);
    mount(
      root,
      el(
        "section",
        { class: "stats-hero" },
        el("div", {}, el("div", { class: "eyebrow" }, "РАНГ"), el("div", { class: "stats-level" }, String(data.level)), el("p", { class: "muted" }, `${data.rank || "юнга"} · до следующего: ${data.next_level_at ?? "—"} миль`)),
        el("div", {}, el("div", { class: "eyebrow" }, "МИЛИ"), el("div", { class: "stats-xp" }, `${data.xp} миль`), progressBar(data.next_level_at ? data.xp / data.next_level_at : 1)),
        el("div", {}, el("div", { class: "eyebrow" }, "ВАХТЫ"), el("div", { class: "stats-xp" }, String(data.completed_lessons)), el("p", { class: "muted" }, "завершено")),
        el("div", {}, el("div", { class: "eyebrow" }, "СВЕРКА"), el("div", { class: "stats-xp" }, String(data.due_reviews)), el("p", { class: "muted" }, `${plural(data.due_reviews, "тема ждёт", "темы ждут", "тем ждут")}`)),
      ),
      el(
        "section",
        { class: "learning-section learning-two-col" },
        el("div", { class: "learning-card" }, el("div", { class: "eyebrow" }, "КАРТА НАВЫКОВ"), el("h2", {}, "Что уже получается"), skillWithEvidence.length >= 3 ? radar(skillWithEvidence) : el("p", { class: "muted" }, "Нужно минимум три навыка с практикой.")),
        el("div", { class: "learning-card" }, el("div", { class: "eyebrow" }, "РИФЫ"), el("h2", {}, "Где мелко"), weakSkills(skills)),
      ),
      el(
        "section",
        { class: "learning-section learning-two-col" },
        el("div", { class: "learning-card" }, el("div", { class: "eyebrow" }, "НАГРАДЫ"), el("h2", {}, "Флаги на мачте"), achievements(data, reviews)),
        el("div", { class: "learning-card" }, el("div", { class: "eyebrow" }, "ИСТОРИЯ МИЛЬ"), el("h2", {}, "Последние начисления"), xpTimeline(history.items || [])),
      ),
    );
  } catch (error) {
    mount(root, el("div", { class: "learning-card" }, el("h3", {}, "Не удалось загрузить прогресс"), el("p", { class: "muted" }, error.message)));
  }
}

load();
