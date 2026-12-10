import { apiLearning } from "./api.js";

export function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props || {})) {
    if (value === undefined || value === null || value === false) continue;
    if (key === "class") node.className = value;
    else if (key === "text") node.textContent = value;
    else if (key === "html") node.innerHTML = value;
    else if (key === "style") node.style.cssText = value;
    else if (key === "dataset") Object.assign(node.dataset, value);
    else if (key === "on") {
      for (const [event, handler] of Object.entries(value)) node.addEventListener(event, handler);
    } else if (key === "attrs") {
      for (const [attr, attrValue] of Object.entries(value)) node.setAttribute(attr, attrValue);
    } else if (key in node && key !== "list") node[key] = value;
    else node.setAttribute(key, value);
  }
  const append = (child) => {
    if (child === undefined || child === null || child === false) return;
    if (Array.isArray(child)) child.forEach(append);
    else node.append(child instanceof Node ? child : document.createTextNode(String(child)));
  };
  children.forEach(append);
  return node;
}

export function clear(node) {
  while (node.firstChild) node.removeChild(node.firstChild);
}

export function mount(node, ...children) {
  clear(node);
  children.forEach((child) => {
    if (child === undefined || child === null) return;
    node.append(child instanceof Node ? child : document.createTextNode(String(child)));
  });
}

export function stateLabel(state) {
  return {
    completed: "Пройдено",
    current: "На курсе",
    available: "Доступно",
    locked: "Закрыто",
    needs_review: "Повторить",
  }[state] || state;
}

export function formatMinutes(minutes) {
  if (!minutes) return "";
  if (minutes < 60) return `${minutes} мин`;
  const hours = Math.floor(minutes / 60);
  const rest = minutes % 60;
  return rest ? `${hours} ч ${rest} мин` : `${hours} ч`;
}

export function progressBar(percent, className = "progress") {
  const value = Math.max(0, Math.min(1, Number(percent) || 0));
  return el(
    "div",
    { class: className, attrs: { role: "progressbar", "aria-valuemin": "0", "aria-valuemax": "100", "aria-valuenow": String(Math.round(value * 100)) } },
    el("span", { style: `width:${(value * 100).toFixed(1)}%` }),
  );
}

export function courseCard(course) {
  const enrolled = course.enrollment;
  return el(
    "article",
    { class: "course-card" },
    el(
      "div",
      { class: "course-card-cover" },
      el("span", { class: "mono" }, course.track?.title || "кИТ"),
      el("span", { class: "cover-glyph" }, "</>"),
      el("span", { class: "cover-level" }, course.level === "beginner" ? "START" : course.level.toUpperCase()),
    ),
    el("h3", {}, el("a", { href: `course.html?slug=${encodeURIComponent(course.slug)}` }, course.title)),
    el("p", { class: "muted" }, course.short_description),
    el(
      "div",
      { class: "course-meta" },
      el("span", {}, `${course.modules_count} модулей`),
      el("span", {}, `${course.lessons_count} уроков`),
      el("span", {}, formatMinutes(course.estimated_minutes)),
    ),
    enrolled
      ? el(
          "div",
          { class: "course-progress" },
          progressBar(enrolled.progress),
          el("span", { class: "mono" }, `${Math.round((enrolled.progress || 0) * 100)}%`),
        )
      : null,
    el(
      "a",
      { class: "button button-outline course-card-action", href: `course.html?slug=${encodeURIComponent(course.slug)}` },
      enrolled ? "Продолжить" : "Начать",
    ),
  );
}

export function showStatus(node, message, kind = "info") {
  if (!node) return;
  node.textContent = message;
  node.className = `learning-status learning-status-${kind}`;
  node.hidden = false;
}

export function hideStatus(node) {
  if (node) node.hidden = true;
}

export function renderAuthNav(container) {
  let user = null;
  try {
    user = JSON.parse(sessionStorage.getItem("p52_user") || "null");
  } catch {
    sessionStorage.removeItem("p52_user");
  }
  if (!user) {
    container.replaceChildren(
      el("a", { class: "profile-button", href: "login.html" }, el("span", { class: "avatar avatar-you" }, "Я"), el("span", {}, "Войти")),
    );
    return;
  }
  const xp = el("span", { class: "xp-badge", title: "Учебные мили" }, "⚓ … миль");
  const rank = el("span", { class: "rank-badge", hidden: true, title: "Место в недельном рейтинге" }, "");
  container.replaceChildren(
    el("span", { class: "learning-user forum-user-name" }, user.display_name || user.email || "Пользователь"),
    rank,
    xp,
    el(
      "button",
      {
        class: "profile-button forum-logout",
        type: "button",
        on: {
          click: async () => {
            const { logout } = await import("./api.js");
            await logout();
            window.location.reload();
          },
        },
      },
      el("span", {}, "Выйти"),
    ),
  );
  apiLearning("/users/me/gamification")
    .then((data) => {
      xp.textContent = `⚓ ${data.xp} миль · ${data.rank || "юнга"}`;
    })
    .catch(() => xp.remove());
  apiLearning("/leaderboard?period=week")
    .then((data) => {
      if (!data.me?.rank) return;
      rank.hidden = false;
      rank.textContent = `#${data.me.rank}`;
      rank.classList.toggle("is-medal", Boolean(data.me.badge));
      rank.title = `Место в недельном рейтинге: ${data.me.rank}`;
    })
    .catch(() => rank.remove());
}

const menuToggle = document.querySelector("#menuToggle");
const topNav = document.querySelector(".top-nav");
if (menuToggle && topNav) {
  const setOpen = (open) => {
    topNav.classList.toggle("is-open", open);
    menuToggle.setAttribute("aria-expanded", String(open));
    menuToggle.textContent = open ? "×" : "☰";
  };
  menuToggle.addEventListener("click", () => setOpen(!topNav.classList.contains("is-open")));
  topNav.querySelectorAll("a").forEach((link) => link.addEventListener("click", () => setOpen(false)));
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") setOpen(false);
  });
  document.addEventListener("click", (event) => {
    if (!topNav.contains(event.target) && !menuToggle.contains(event.target)) setOpen(false);
  });
}

const pageName = new URL(window.location.href).pathname.split("/").pop() || "index.html";
const learningSectionPath = new URL("index.html", window.location.href).pathname;
const activePageByName = {
  "index.html": "index.html",
  "catalog.html": "catalog.html",
  "course.html": "catalog.html",
  "lesson.html": "catalog.html",
  "competitions.html": "competitions.html",
  "competition.html": "competitions.html",
  "task.html": "competitions.html",
  "stats.html": "stats.html",
  "certificate.html": "stats.html",
  "leaderboard.html": "leaderboard.html",
};
const activePagePath = activePageByName[pageName]
  ? new URL(activePageByName[pageName], window.location.href).pathname
  : null;

for (const link of topNav?.querySelectorAll("a") || []) {
  const linkPath = new URL(link.href, window.location.href).pathname;
  const isActive = activePagePath !== null && linkPath === activePagePath;
  const isLearningContext = linkPath === learningSectionPath && pageName !== "index.html";
  link.classList.toggle("nav-active", isActive);
  link.classList.toggle("nav-context", isLearningContext && !isActive);
  if (isActive) {
    link.setAttribute("aria-current", linkPath === window.location.pathname ? "page" : "location");
  } else {
    link.removeAttribute("aria-current");
  }
}
