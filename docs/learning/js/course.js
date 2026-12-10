import { apiLearning, getToken } from "./api.js";
import {
  el,
  formatMinutes,
  mount,
  progressBar,
  renderAuthNav,
  showStatus,
  stateLabel,
} from "./ui.js";

const authNav = document.querySelector("#authNav");
renderAuthNav(authNav);

const root = document.querySelector("#courseRoot");
const slug = new URLSearchParams(location.search).get("slug") || "python-fundamentals";
let statusNode;

function nodeClass(node) {
  return `map-node map-node-${node.state} map-node-${node.type}`;
}

function renderNode(node, moduleTitle) {
  const isLocked = node.state === "locked";
  const tag = isLocked ? "button" : "a";
  const props = {
    class: nodeClass(node),
    attrs: {
      "aria-label": `${node.title}: ${stateLabel(node.state)}`,
      title: `${node.title} — ${stateLabel(node.state)}`,
    },
  };
  if (isLocked) {
    props.type = "button";
    props.on = {
      click: () => {
        showStatus(statusNode, `Урок откроется после предыдущего шага модуля «${moduleTitle}».`, "info");
        statusNode.scrollIntoView({ behavior: "smooth", block: "center" });
      },
    };
  } else {
    props.href = `lesson.html?key=${encodeURIComponent(node.key)}`;
  }

  let label = String(node.index);
  if (node.state === "completed") label = "✓";
  else if (node.state === "current") label = "▶";
  else if (node.type === "checkpoint") label = "★";
  else if (node.type === "project") label = "◆";
  return el(
    tag,
    props,
    el("span", { class: "map-node-dot" }, label),
    el(
      "span",
      { class: "map-node-text" },
      el("strong", {}, node.title),
      el("span", { class: "mono" }, stateLabel(node.state)),
    ),
    node.state === "current" ? el("span", { class: "current-pin" }, "ТЫ ЗДЕСЬ") : null,
  );
}

function renderMap(map) {
  return el(
    "div",
    { class: "course-map" },
    ...map.modules.map((module, moduleIndex) =>
      el(
        "section",
        { class: `map-module ${module.collapsed_by_default ? "is-collapsed" : ""}` },
        el(
          "header",
          { class: "map-module-head" },
          el(
            "div",
            { class: "map-module-title" },
            el("span", { class: "module-number" }, String(moduleIndex + 1).padStart(2, "0")),
            el("div", {}, el("div", { class: "eyebrow" }, "ПЕРЕХОД"), el("h3", {}, module.title)),
          ),
          el(
            "div",
            { class: "map-module-progress" },
            el(
              "div",
              { class: "module-ring", style: `--p:${Math.round(module.progress * 360)}deg` },
              el("span", {}, `${Math.round(module.progress * 100)}%`),
            ),
            progressBar(module.progress),
          ),
        ),
        el("div", { class: "map-route" }, ...module.nodes.map((node) => renderNode(node, module.title))),
      ),
    ),
  );
}

function animateNodes() {
  const nodes = root.querySelectorAll(".map-node");
  if (!("IntersectionObserver" in window) || window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    nodes.forEach((node) => node.classList.add("is-visible"));
    return;
  }
  const observer = new IntersectionObserver(
    (entries) => {
      for (const entry of entries) {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-visible");
          observer.unobserve(entry.target);
        }
      }
    },
    { threshold: 0.15, rootMargin: "0px 0px -20px 0px" },
  );
  nodes.forEach((node, index) => {
    node.style.animationDelay = `${Math.min(index % 6, 5) * 35}ms`;
    observer.observe(node);
  });
}

function renderCourse(course, map) {
  statusNode = el("div", { class: "learning-status", hidden: true });
  const enrolled = Boolean(course.enrollment);
  const stateByKey = new Map(
    (map.modules || []).flatMap((module) => module.nodes).map((node) => [node.key, node.state]),
  );
  const requireAuth = () => {
    const returnTo = encodeURIComponent(`course.html?slug=${course.slug}`);
    location.href = `login.html?return_to=${returnTo}`;
  };

  const enrollButton = el(
    "button",
    {
      class: "button button-primary",
      type: "button",
      on: {
        click: async () => {
          if (!getToken()) return requireAuth();
          if (enrolled && map.current) {
            location.href = `lesson.html?key=${encodeURIComponent(map.current.key)}`;
            return;
          }
          try {
            await apiLearning(`/courses/${encodeURIComponent(course.slug)}/enroll`, { method: "POST" });
            location.reload();
          } catch (error) {
            showStatus(statusNode, error.message, "error");
          }
        },
      },
    },
    enrolled ? "Держать курс" : "Взять курс",
  );

  mount(
    root,
    el(
      "section",
      { class: "course-hero course-hero-grid" },
      el(
        "div",
        { class: "course-hero-copy" },
        el("a", { class: "text-link", href: "catalog.html" }, "← В гавани"),
        el("div", { class: "eyebrow" }, course.level === "beginner" ? "С НУЛЯ" : course.level.toUpperCase()),
        el("h1", {}, course.title),
        el("p", { class: "learning-lead" }, course.description),
        el(
          "div",
          { class: "course-hero-meta" },
          el("span", {}, `${course.modules.length} модулей`),
          el("span", {}, formatMinutes(course.estimated_minutes)),
          el("span", {}, `${course.skills.length} навыков`),
        ),
        el(
          "div",
          { class: "hero-actions" },
          enrollButton,
          el("a", { class: "text-link", href: `certificate.html?slug=${encodeURIComponent(course.slug)}` }, "Судовой диплом →"),
          el("a", { class: "text-link", href: "catalog.html" }, "Другой рейс →"),
        ),
        statusNode,
      ),
      el(
        "div",
        { class: "course-cover" },
        el("div", { class: "course-cover-top" }, el("span", { class: "mono" }, "кИТ / PYTHON"), el("span", { class: "mono" }, `${course.modules.length} ЭТАПОВ`)),
        el(
          "pre",
          { class: "course-cover-code" },
          `def learn(topic):\n    practice(topic)\n    reflect(topic)\n    return skill\n\nlearn("python")`,
        ),
        el(
          "div",
          { class: "course-cover-bottom" },
          el("span", {}, "от первой программы"),
          el("span", {}, "до своего проекта"),
        ),
      ),
    ),
    el(
      "section",
      { class: "learning-section learning-two-col" },
      el(
        "div",
        { class: "learning-card" },
        el("div", { class: "eyebrow" }, "ЧТО ОСВОИШЬ"),
        el("ul", { class: "learning-list" }, ...course.outcomes.map((item) => el("li", {}, item))),
      ),
      el(
        "div",
        { class: "learning-card" },
        el("div", { class: "eyebrow" }, "ЧТО ВЗЯТЬ НА БОРТ"),
        course.prerequisites.length
          ? el("ul", { class: "learning-list" }, ...course.prerequisites.map((item) => el("li", {}, item)))
          : el("p", { class: "muted" }, "Ничего, начнём с основ."),
        el("div", { class: "eyebrow skills-title" }, "НАВЫКИ"),
        el("div", { class: "skill-chips" }, ...course.skills.slice(0, 8).map((skill) => el("span", { class: "skill-chip" }, skill.title))),
      ),
    ),
    el("section", { class: "learning-section" }, el("div", { class: "section-heading" }, el("div", {}, el("div", { class: "eyebrow" }, "ФАРВАТЕР"), el("h2", {}, "Фарватер курса"))), renderMap(map)),
    el(
      "section",
      { class: "learning-section" },
      el("div", { class: "section-heading" }, el("div", {}, el("div", { class: "eyebrow" }, "ПРОГРАММА"), el("h2", {}, "Переходы"))),
      el(
        "div",
        { class: "program-list" },
        ...course.modules.map((module) =>
          el(
            "article",
            { class: "program-module" },
            el("div", { class: "program-module-head" }, el("h3", {}, module.title), el("span", { class: "mono" }, formatMinutes(module.estimated_minutes))),
            el("p", { class: "muted" }, module.summary),
            el(
              "ol",
              { class: "program-lessons" },
              ...module.lessons.map((lesson) => {
                const state = stateByKey.get(lesson.key) || "locked";
                const title = state === "locked"
                  ? el("span", {}, lesson.title)
                  : el("a", { href: `lesson.html?key=${encodeURIComponent(lesson.key)}` }, lesson.title);
                return el(
                  "li",
                  { class: `program-lesson program-lesson-${state}` },
                  el("span", { class: `lesson-kind lesson-kind-${lesson.kind}` }, lesson.kind === "checkpoint" ? "★" : lesson.kind === "project" ? "◆" : "•"),
                  title,
                  el("span", { class: "mono muted" }, state === "completed" ? "✓" : `${lesson.estimated_minutes} мин`),
                );
              }),
            ),
          ),
        ),
      ),
    ),
  );
  animateNodes();
}

async function load() {
  try {
    const [course, map] = await Promise.all([
      apiLearning(`/courses/${encodeURIComponent(slug)}`),
      apiLearning(`/courses/${encodeURIComponent(slug)}/map`),
    ]);
    renderCourse(course, map);
  } catch (error) {
    if (!getToken()) {
      location.href = `login.html?return_to=${encodeURIComponent(`course.html?slug=${slug}`)}`;
      return;
    }
    mount(
      root,
      el("div", { class: "learning-card" }, el("h1", {}, "Курс не найден"), el("p", { class: "muted" }, error.message), el("a", { class: "button button-primary", href: "catalog.html" }, "В каталог")),
    );
  }
}

load();
