import { apiLearning, apiUpload, getToken } from "./api.js";
import { el, mount, renderAuthNav, showStatus } from "./ui.js";

renderAuthNav(document.querySelector("#authNav"));

const root = document.querySelector("#taskRoot");
const slug = new URLSearchParams(location.search).get("slug") || "";
let task;
let resultNode;

function result(data) {
  const passed = data.status === "passed";
  const pending = data.status === "pending_review";
  return el(
    "div",
    { class: `competition-result ${passed ? "is-passed" : pending ? "is-pending" : "is-failed"}` },
    el("h3", {}, passed ? "Задание решено" : pending ? "Решение на проверке" : "Пока не прошло"),
    el("p", {}, data.message || ""),
    data.points ? el("span", { class: "mono" }, `+${data.points} миль`) : null,
    data.results?.length
      ? el(
          "div",
          { class: "competition-test-list" },
          ...data.results.map((item) => el("div", { class: `competition-test ${item.passed ? "is-ok" : ""}` }, el("span", {}, item.passed ? "✓" : "×"), el("span", {}, item.name))),
        )
      : null,
    passed
      ? el("a", { class: "text-link", href: `competition.html?slug=${encodeURIComponent(task.competition.slug)}` }, "К таблице результатов →")
      : null,
  );
}

async function submitJson(kind, payload) {
  const button = document.querySelector("#submitSolution");
  if (!getToken()) {
    location.href = `login.html?return_to=${encodeURIComponent(`task.html?slug=${slug}`)}`;
    return;
  }
  button.disabled = true;
  button.textContent = "Проверяем…";
  try {
    const data = await apiLearning(`/competitions/tasks/${encodeURIComponent(slug)}/submit`, {
      method: "POST",
      body: { kind, ...payload },
    });
    resultNode.replaceChildren(result(data));
  } catch (error) {
    showStatus(resultNode, error.message, "error");
  } finally {
    button.disabled = false;
    button.textContent = kind === "code" ? "Отправить код" : "Отправить ответ";
  }
}

async function submitFile(file) {
  const button = document.querySelector("#submitSolution");
  button.disabled = true;
  button.textContent = "Загружаем…";
  try {
    const form = new FormData();
    form.append("file", file);
    const data = await apiUpload(`/competitions/tasks/${encodeURIComponent(slug)}/submit-file`, form);
    resultNode.replaceChildren(result(data));
  } catch (error) {
    showStatus(resultNode, error.message, "error");
  } finally {
    button.disabled = false;
    button.textContent = "Загрузить решение";
  }
}

function render(data) {
  task = data.task;
  const payload = task.payload || {};
  const isAnswer = task.kind === "answer";
  const isCode = task.kind === "code";
  const isFile = task.kind === "file";
  const input = isAnswer
    ? el("input", { class: "answer-input competition-answer", type: "text", placeholder: "Введи флаг или ответ", autocomplete: "off" })
    : null;
  const editor = isCode
    ? el("textarea", { class: "code-editor competition-editor", spellcheck: false, attrs: { "aria-label": "Код решения" } })
    : null;
  if (editor) editor.value = payload.starter_code || "";
  const fileInput = isFile
    ? el("input", { class: "competition-file", type: "file", accept: payload.accept || ".zip,.py,.md,.txt" })
    : null;
  resultNode = el("div", { class: "competition-result-slot" });

  const submit = el(
    "button",
    {
      class: "button button-primary",
      type: "button",
      id: "submitSolution",
      on: {
        click: () => {
          if (isAnswer) submitJson("answer", { answer: input.value });
          else if (isCode) submitJson("code", { code: editor.value });
          else if (isFile) {
            if (!fileInput.files[0]) {
              showStatus(resultNode, "Выбери файл решения.", "error");
              return;
            }
            submitFile(fileInput.files[0]);
          }
        },
      },
    },
    isCode ? "Отправить код" : isFile ? "Загрузить решение" : "Отправить ответ",
  );

  mount(
    root,
    el(
      "section",
      { class: "competition-task-page" },
      el("a", { class: "text-link", href: `competition.html?slug=${encodeURIComponent(task.competition.slug)}` }, `← ${task.competition.title}`),
      el("div", { class: "competition-task-head" }, el("span", { class: `competition-category competition-${task.competition.category}` }, task.competition.category_label || task.competition.category), el("span", { class: "mono" }, `${task.points} миль`)),
      el("h1", {}, task.title),
      el("p", { class: "competition-description" }, task.description),
      isAnswer ? el("label", { class: "field-label" }, "Ответ", input) : null,
      isCode
        ? el("div", { class: "lesson-editor competition-code" }, el("div", { class: "lesson-code-bar" }, el("span", { class: "mono" }, "python"), el("span", { class: "mono" }, "серверная песочница")), editor)
        : null,
      isFile
        ? el("div", { class: "competition-upload" }, el("div", { class: "eyebrow" }, "ФАЙЛ РЕШЕНИЯ"), fileInput, el("p", { class: "muted" }, `Форматы: ${payload.accept || "любой"}. До ${payload.max_mb || 10} МБ.`))
        : null,
      el("div", { class: "competition-submit" }, submit, !getToken() ? el("span", { class: "muted" }, "Нужен вход, чтобы отправить решение.") : null),
      resultNode,
      el(
        "div",
        { class: "competition-history" },
        el("div", { class: "eyebrow" }, "МОИ ПОПЫТКИ"),
        ...(data.my_submissions.length
          ? data.my_submissions.map((item) =>
              el("div", { class: "competition-history-row" }, el("span", { class: "mono" }, item.status), el("span", {}, new Date(item.created_at).toLocaleString("ru-RU")), el("span", {}, `${Math.round(item.score * 100)}%`)),
            )
          : [el("p", { class: "muted" }, "Пока нет попыток.")]),
      ),
    ),
  );
}

async function load() {
  try {
    const data = await apiLearning(`/competitions/tasks/${encodeURIComponent(slug)}`);
    render(data);
  } catch (error) {
    mount(root, el("div", { class: "learning-card" }, el("h1", {}, "Задание не найдено"), el("p", { class: "muted" }, error.message), el("a", { class: "button button-primary", href: "competitions.html" }, "Все соревнования")));
  }
}

load();
