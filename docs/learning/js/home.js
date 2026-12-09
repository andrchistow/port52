import { apiLearning, getToken, getUser } from "./api.js";
import {
  courseCard,
  el,
  mount,
  progressBar,
  renderAuthNav,
  showStatus,
} from "./ui.js";

const authNav = document.querySelector("#authNav");
renderAuthNav(authNav);

const continueBlock = document.querySelector("#continueBlock");
const courseGrid = document.querySelector("#courseGrid");
const statusNode = document.querySelector("#homeStatus");
const reviewsPanel = document.querySelector("#reviewsPanel");
const skillsPanel = document.querySelector("#skillsPanel");

function setGoal() {
  const user = getUser();
  document.querySelector("#goalMinutes").textContent = user ? "0" : "0";
  document.querySelector("#goalProgress span").style.width = "0%";
}

function renderContinue(course) {
  if (!course) {
    mount(
      continueBlock,
      el("h3", {}, "Начни с Python"),
      el("p", { class: "muted" }, "Первый курс — основы Python: от print до коллекций."),
      el("a", { class: "button button-primary", href: "course.html?slug=python-fundamentals" }, "Открыть курс"),
    );
    return;
  }
  const enrolled = Boolean(course.enrollment);
  mount(
    continueBlock,
    el("div", { class: "eyebrow" }, enrolled ? "ТЫ ЗДЕСЬ" : "РЕКОМЕНДУЕМ"),
    el("h3", {}, course.title),
    el("p", { class: "muted" }, course.short_description),
    enrolled
      ? el(
          "div",
          { class: "continue-progress" },
          progressBar(course.enrollment.progress),
          el("span", { class: "mono" }, `${Math.round((course.enrollment.progress || 0) * 100)}%`),
        )
      : null,
    el(
      "a",
      { class: "button button-primary", href: `course.html?slug=${encodeURIComponent(course.slug)}` },
      enrolled ? "Продолжить" : "Начать курс",
    ),
  );
}


function masteryLabel(state) {
  return {
    learning: "в процессе",
    practicing: "тренируется",
    mastered: "освоено",
    needs_review: "требует повторения",
  }[state] || state;
}

function renderSkills(data) {
  const items = (data.skills || []).filter((skill) => skill.evidence_count > 0).slice(0, 5);
  if (!items.length) {
    mount(skillsPanel, el("div", { class: "eyebrow" }, "НАВЫКИ"), el("h3", {}, "Пока пусто"), el("p", { class: "muted" }, "Пройди первый урок — здесь появятся навыки."));
    return;
  }
  mount(
    skillsPanel,
    el("div", { class: "eyebrow" }, "НАВЫКИ"),
    el("h3", {}, "Освоение"),
    el(
      "div",
      { class: "skill-progress-list" },
      ...items.map((skill) =>
        el(
          "div",
          { class: "skill-progress-row" },
          el("span", {}, skill.title),
          el("span", { class: `skill-state skill-state-${skill.state}` }, masteryLabel(skill.state)),
          progressBar(skill.score / 100),
        ),
      ),
    ),
  );
}

function renderReviews(data) {
  const items = data.items || [];
  if (!items.length) {
    mount(reviewsPanel, el("div", { class: "eyebrow" }, "СВЕРКА КУРСА"), el("h3", {}, "Рифов нет"), el("p", { class: "muted" }, "Просроченных повторений нет. Система вернёт темы позже."));
    return;
  }
  const list = el("div", { class: "review-list" });
  for (const item of items.slice(0, 4)) {
    const done = el(
      "button",
      {
        class: "text-link",
        type: "button",
        on: {
          click: async () => {
            try {
              await apiLearning(`/reviews/${encodeURIComponent(item.review_id)}/complete`, { method: "POST" });
              done.closest(".review-item").remove();
            } catch {
              done.textContent = "Ошибка";
            }
          },
        },
      },
      "Готово",
    );
    list.append(
      el(
        "div",
        { class: "review-item" },
        el("div", {}, el("strong", {}, item.skill_title), el("span", { class: "mono" }, "пора повторить")),
        el(
          "div",
          { class: "review-actions" },
          item.lesson_key
            ? el("a", { class: "text-link", href: `lesson.html?key=${encodeURIComponent(item.lesson_key)}` }, "Повторить")
            : null,
          done,
        ),
      ),
    );
  }
  mount(reviewsPanel, el("div", { class: "eyebrow" }, "СВЕРКА КУРСА"), el("h3", {}, "Где мелко"), list);
}

async function loadProgress() {
  if (!getToken()) {
    mount(reviewsPanel, el("div", { class: "eyebrow" }, "СВЕРКА КУРСА"), el("h3", {}, "Войди, чтобы повторять"), el("a", { class: "button button-outline", href: "login.html" }, "Войти"));
    mount(skillsPanel, el("div", { class: "eyebrow" }, "НАВЫКИ"), el("h3", {}, "Прогресс в одном месте"), el("p", { class: "muted" }, "Навыки, мили и повторение появляются после входа."));
    return;
  }
  try {
    const [gamification, reviews] = await Promise.all([
      apiLearning("/users/me/gamification"),
      apiLearning("/reviews/due"),
    ]);
    renderSkills(gamification);
    renderReviews(reviews);
  } catch {
    mount(reviewsPanel, el("div", { class: "eyebrow" }, "СВЕРКА КУРСА"), el("h3", {}, "Не удалось загрузить"), el("p", { class: "muted" }, "Проверь связь с API."));
  }
}

async function load() {
  setGoal();
  loadProgress();
  try {
    const [courses, tracks] = await Promise.all([
      apiLearning("/courses"),
      apiLearning("/tracks"),
    ]);
    const items = courses.items || [];
    const enrolled = items.find((course) => course.enrollment);
    renderContinue(enrolled || items[0]);
    mount(courseGrid, ...items.slice(0, 4).map((course) => courseCard(course)));
    if (!items.length) {
      mount(courseGrid, el("p", { class: "muted" }, "Курсы пока готовятся."));
    }
    if (tracks.items?.length) {
      document.querySelector("#goalHint").textContent =
        "Цель дня — 10 минут. Начни с короткого урока.";
    }
  } catch (error) {
    showStatus(statusNode, error.message, "error");
    mount(continueBlock, el("p", { class: "muted" }, "Не удалось загрузить курсы."));
  }
}

load();
