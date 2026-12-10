import { apiLearning, getToken } from "./api.js";
import { el, mount, progressBar, renderAuthNav, showStatus } from "./ui.js";
import { runPython } from "./runner.js";

const root = document.querySelector("#lessonApp");
renderAuthNav(document.querySelector("#authNav"));
const returnTo = encodeURIComponent(`lesson.html?key=${new URLSearchParams(location.search).get("key") || ""}`);

if (!getToken()) {
  location.href = `login.html?return_to=${returnTo}`;
}

let lesson;
let sessionId;
let steps = [];
let index = 0;
let completed = false;
let hintsUsed = 0;
let currentGetAnswer = null;
let currentExercise = null;
let enableCheck = () => {};

function rich(value) {
  const fragment = document.createDocumentFragment();
  const parts = String(value).split(/(`[^`]+`)/g);
  for (const part of parts) {
    if (!part) continue;
    if (part.startsWith("`") && part.endsWith("`")) {
      fragment.append(el("code", { class: "inline-code" }, part.slice(1, -1)));
    } else {
      fragment.append(document.createTextNode(part));
    }
  }
  return fragment;
}

function codeBlock(source, output = "", runnable = false, stdin = []) {
  const node = el(
    "div",
    { class: "lesson-code" },
    el("div", { class: "lesson-code-bar" }, el("span", { class: "mono" }, "python"), runnable ? null : el("span", { class: "mono muted" }, "пример")),
    el("pre", { class: "code-view" }, el("code", {}, source)),
  );
  if (runnable) {
    const outputNode = el("pre", { class: "code-output", hidden: true });
    const button = el(
      "button",
      {
        class: "text-link code-run",
        type: "button",
        on: {
          click: async () => {
            button.disabled = true;
            button.textContent = "Запускаем…";
            const result = await runPython(source, stdin);
            outputNode.hidden = false;
            outputNode.classList.toggle("error", !result.ok);
            outputNode.textContent = result.ok
              ? (result.stdout || result.stderr || "Готово — программа выполнилась без вывода.")
              : (result.error || "Ошибка выполнения.");
            button.disabled = false;
            button.textContent = "▶ Запустить";
          },
        },
      },
      "▶ Запустить",
    );
    node.append(el("div", { class: "code-actions" }, button, outputNode));
    if (output) node.append(el("div", { class: "expected-output" }, el("span", { class: "mono" }, "ожидаемый вывод"), el("pre", {}, output)));
  }
  return node;
}

function theoryStep(block) {
  const payload = block.payload || {};
  if (block.type === "text") {
    return el("section", { class: "lesson-step lesson-step-theory" }, el("p", { class: "lesson-text" }, rich(payload.text || "")));
  }
  if (block.type === "heading") {
    return el("section", { class: "lesson-step" }, el("h2", {}, payload.text || ""));
  }
  if (block.type === "callout") {
    return el(
      "section",
      { class: `lesson-step lesson-callout lesson-callout-${payload.variant || "info"}` },
      el("div", { class: "eyebrow" }, payload.title || "ВАЖНО"),
      el("p", {}, rich(payload.text || "")),
    );
  }
  if (block.type === "code_example") {
    return el(
      "section",
      { class: "lesson-step" },
      el("div", { class: "eyebrow" }, "ПРИМЕР"),
      codeBlock(payload.code || "", payload.output || "", Boolean(payload.runnable), payload.stdin || []),
    );
  }
  if (block.type === "summary") {
    return el(
      "section",
      { class: "lesson-step" },
      el("div", { class: "eyebrow" }, "ИТОГ"),
      el("ul", { class: "lesson-summary" }, ...(payload.items || []).map((item) => el("li", {}, rich(item)))),
    );
  }
  return el("section", { class: "lesson-step" }, el("p", { class: "muted" }, "Этот блок пока не отображается."));
}

function exercisePrompt(exercise) {
  return el(
    "section",
    { class: "lesson-step lesson-step-exercise" },
    el("div", { class: "eyebrow" }, "ПРОВЕРЬ СЕБЯ"),
    el("h2", { class: "exercise-title" }, rich(exercise.prompt?.text || "Задание")),
  );
}

function choiceExercise(exercise) {
  const node = exercisePrompt(exercise);
  const options = exercise.payload?.options || [];
  let selected = null;
  const list = el("div", { class: "choice-list" });
  options.forEach((option) => {
    const input = el("input", { type: "radio", name: `choice-${exercise.key}`, value: option.key });
    input.addEventListener("change", () => {
      selected = option.key;
      enableCheck();
    });
    list.append(el("label", { class: "choice-item" }, input, el("span", {}, option.text)));
  });
  node.append(list);
  currentGetAnswer = () => (selected ? { option_key: selected } : null);
  return node;
}

function predictExercise(exercise) {
  const node = exercisePrompt(exercise);
  node.append(codeBlock(exercise.payload?.code || "", "", false));
  const input = el("input", { class: "answer-input", type: "text", placeholder: "Введи результат", autocomplete: "off" });
  input.addEventListener("input", () => enableCheck());
  node.append(el("label", { class: "field-label" }, "Результат", input));
  currentGetAnswer = () => (input.value.trim() ? { value: input.value } : null);
  return node;
}

function fillExercise(exercise) {
  const node = exercisePrompt(exercise);
  const blank = exercise.payload?.blanks?.[0] || { key: "value", options: [] };
  const template = exercise.payload?.template || "";
  const parts = template.split("___");
  const select = el("select", { class: "answer-select", attrs: { "aria-label": "Заполни пропуск" } }, el("option", { value: "" }, "выбери…"), ...blank.options.map((option) => el("option", { value: option }, option)));
  select.addEventListener("change", () => enableCheck());
  const pre = el("pre", { class: "code-view fill-view" });
  pre.append(document.createTextNode(parts[0] || ""));
  pre.append(select);
  pre.append(document.createTextNode(parts[1] || ""));
  node.append(pre);
  currentGetAnswer = () => (select.value ? { value: select.value } : null);
  return node;
}

function findErrorExercise(exercise) {
  const node = exercisePrompt(exercise);
  const lines = String(exercise.payload?.code || "").split("\n");
  let selected = null;
  const list = el("div", { class: "line-list" });
  lines.forEach((line, i) => {
    const button = el(
      "button",
      {
        class: "code-line",
        type: "button",
        on: {
          click: () => {
            selected = i + 1;
            list.querySelectorAll(".code-line").forEach((item) => item.classList.remove("is-selected", "is-wrong", "is-correct"));
            button.classList.add("is-selected");
            enableCheck();
          },
        },
      },
      el("span", { class: "mono line-number" }, String(i + 1)),
      el("code", {}, line || " "),
    );
    list.append(button);
  });
  node.append(list);
  currentGetAnswer = () => (selected ? { line: selected } : null);
  return node;
}


function orderExercise(exercise) {
  const node = exercisePrompt(exercise);
  const lines = exercise.payload?.lines || [];
  let selected = [];
  let dragKey = null;
  let dragIndex = null;
  const bank = el("div", { class: "order-bank" });
  const program = el("div", { class: "order-program" });
  const reset = el("button", { class: "text-link order-reset", type: "button" }, "Сбросить");

  const findLine = (key) => lines.find((line) => line.key === key);

  const addLine = (line, at = selected.length) => {
    if (!line || selected.includes(line)) return;
    selected.splice(at, 0, line);
    draw();
  };

  const moveLine = (from, to) => {
    if (from === to || from < 0 || to < 0 || from >= selected.length) return;
    const [line] = selected.splice(from, 1);
    selected.splice(to, 0, line);
    draw();
  };

  const draw = () => {
    bank.replaceChildren(
      ...lines.map((line) =>
        el(
          "button",
          {
            class: `order-chip ${selected.includes(line) ? "is-used" : ""}`,
            type: "button",
            disabled: selected.includes(line),
            draggable: !selected.includes(line),
            on: {
              click: () => addLine(line),
              dragstart: (event) => {
                dragKey = line.key;
                dragIndex = null;
                event.dataTransfer?.setData("text/plain", line.key);
                event.dataTransfer.effectAllowed = "copy";
              },
              dragend: () => {
                dragKey = null;
                dragIndex = null;
                program.classList.remove("is-dragover");
              },
            },
          },
          el("span", { class: "mono" }, "line"),
          el("code", {}, line.text),
        ),
      ),
    );

    program.replaceChildren();
    program.classList.remove("is-dragover");
    if (!selected.length) {
      program.append(el("p", { class: "muted" }, "Перетащи сюда строки или нажми на них слева."));
    } else {
      selected.forEach((line, index) => {
        program.append(
          el(
            "div",
            {
              class: "order-line",
              draggable: true,
              on: {
                dragstart: (event) => {
                  dragKey = line.key;
                  dragIndex = index;
                  event.dataTransfer?.setData("text/plain", line.key);
                  event.dataTransfer.effectAllowed = "move";
                },
                dragend: () => {
                  dragKey = null;
                  dragIndex = null;
                },
                dragover: (event) => {
                  event.preventDefault();
                  event.stopPropagation();
                },
                drop: (event) => {
                  event.preventDefault();
                  event.stopPropagation();
                  if (dragIndex !== null) moveLine(dragIndex, index);
                  else addLine(findLine(dragKey), index);
                  dragKey = null;
                  dragIndex = null;
                },
              },
            },
            el("span", { class: "order-index" }, String(index + 1)),
            el("code", {}, line.text),
            el(
              "div",
              { class: "order-controls" },
              el("button", { class: "order-move", type: "button", attrs: { "aria-label": "Выше" }, on: { click: () => moveLine(index, index - 1) } }, "↑"),
              el("button", { class: "order-move", type: "button", attrs: { "aria-label": "Ниже" }, on: { click: () => moveLine(index, index + 1) } }, "↓"),
              el("button", { class: "order-remove", type: "button", attrs: { "aria-label": `Убрать строку ${index + 1}` }, on: { click: () => { selected.splice(index, 1); draw(); } } }, "×"),
            ),
          ),
        );
      });
    }
    reset.disabled = selected.length === 0;
    enableCheck();
  };

  program.addEventListener("dragover", (event) => {
    event.preventDefault();
    program.classList.add("is-dragover");
  });
  program.addEventListener("dragleave", () => program.classList.remove("is-dragover"));
  program.addEventListener("drop", (event) => {
    event.preventDefault();
    program.classList.remove("is-dragover");
    if (dragIndex !== null) {
      moveLine(dragIndex, selected.length - 1);
    } else {
      addLine(findLine(dragKey));
    }
    dragKey = null;
    dragIndex = null;
  });

  reset.onclick = () => {
    selected = [];
    draw();
  };
  currentGetAnswer = () => (selected.length === lines.length ? { order: selected.map((line) => line.key) } : null);
  draw();
  node.append(
    el("p", { class: "order-hint" }, "Перетаскивай строки в программу или нажимай на них. Порядок можно менять стрелками."),
    el("div", { class: "order-grid" }, el("div", {}, el("div", { class: "eyebrow" }, "БЛОКИ"), bank), el("div", {}, el("div", { class: "eyebrow" }, "ПРОГРАММА"), program)),
    reset,
  );
  return node;
}

function codeExercise(exercise) {
  const node = exercisePrompt(exercise);
  if (exercise.payload?.instructions) node.append(el("p", { class: "lesson-text" }, rich(exercise.payload.instructions)));
  const editor = el("textarea", { class: "code-editor", spellcheck: false, attrs: { "aria-label": "Редактор кода" } });
  editor.value = exercise.payload?.starter_code || "";
  const output = el("pre", { class: "code-output", hidden: true });
  const run = el(
    "button",
    {
      class: "text-link",
      type: "button",
      on: {
        click: async () => {
          run.disabled = true;
          run.textContent = "Запускаем…";
          const result = await runPython(editor.value, exercise.payload?.stdin || []);
          output.hidden = false;
          output.classList.toggle("error", !result.ok);
          output.textContent = result.ok
            ? (result.stdout || result.stderr || "Готово — без вывода.")
            : (result.error || "Ошибка выполнения.");
          run.disabled = false;
          run.textContent = "▶ Запустить";
          enableCheck();
        },
      },
    },
    "▶ Запустить",
  );
  editor.addEventListener("input", () => enableCheck());
  node.append(
    el("div", { class: "lesson-editor" }, el("div", { class: "lesson-code-bar" }, el("span", { class: "mono" }, "python"), run), editor, output),
  );
  currentGetAnswer = () => (output.textContent ? { code: editor.value, output: output.textContent } : null);
  return node;
}

function renderExercise(exercise) {
  currentExercise = exercise;
  hintsUsed = 0;
  if (exercise.type === "single_choice") return choiceExercise(exercise);
  if (exercise.type === "predict_output") return predictExercise(exercise);
  if (exercise.type === "fill_blanks") return fillExercise(exercise);
  if (exercise.type === "find_error") return findErrorExercise(exercise);
  if (exercise.type === "order_lines") return orderExercise(exercise);
  if (exercise.type === "code") return codeExercise(exercise);
  return el("section", { class: "lesson-step" }, el("p", { class: "muted" }, "Этот тип упражнения пока не поддерживается."));
}

function buildSteps() {
  const byKey = new Map((lesson.exercises || []).map((exercise) => [exercise.key, exercise]));
  const result = [];
  for (const block of lesson.blocks || []) {
    if (block.type === "exercise") {
      const exercise = byKey.get(block.payload?.exercise_key);
      if (exercise) result.push({ type: "exercise", exercise });
    } else {
      result.push({ type: "block", block });
    }
  }
  return result;
}

function topBar() {
  return el(
    "header",
    { class: "lesson-top" },
    el("a", { class: "text-link", href: `course.html?slug=${encodeURIComponent(lesson.course.slug)}` }, "← На фарватер"),
    el("div", { class: "lesson-progress-wrap" }, progressBar((index + 1) / Math.max(steps.length, 1)), el("span", { class: "mono" }, `Вахта ${index + 1} из ${steps.length}`)),
    el("span", { class: "mono muted" }, lesson.title),
  );
}

function setActions(primaryLabel, onPrimary, { hint = false, disabled = false } = {}) {
  const actions = el("div", { class: "lesson-actions" });
  if (hint) {
    actions.append(
      el(
        "button",
        {
          class: "text-link",
          type: "button",
          id: "hintButton",
          on: {
            click: async () => {
              const level = hintsUsed + 1;
              try {
                const data = await apiLearning(`/exercises/${encodeURIComponent(currentExercise.key)}/hint`, { method: "POST", body: { level } });
                hintsUsed += 1;
                hintBox.hidden = false;
                hintBox.textContent = data.text;
                if (!data.next_level) document.querySelector("#hintButton").disabled = true;
              } catch (error) {
                hintBox.hidden = false;
                hintBox.textContent = "Подсказок больше нет.";
              }
            },
          },
        },
        "Подсказка",
      ),
    );
  }
  const primary = el("button", { class: "button button-primary", type: "button", disabled }, primaryLabel);
  primary.addEventListener("click", onPrimary);
  actions.append(primary);
  return actions;
}

function askAboutLessonLink() {
  return el(
    "a",
    {
      class: "button button-outline lesson-ask",
      href: "../index.html#feed",
      on: {
        click: (event) => {
          event.preventDefault();
          const prompt = currentExercise?.prompt?.text || "";
          const code = document.querySelector(".lesson-editor .code-editor")?.value
            || currentExercise?.payload?.starter_code
            || (lesson.exercises || []).find((exercise) => exercise.type === "code")?.payload?.starter_code
            || "";
          const params = new URLSearchParams({
            ask: "1",
            title: `Задача: ${lesson.title}`.slice(0, 100),
            body: `Помогите разобраться с задачей «${lesson.title}».${prompt ? `\n\nУсловие: ${prompt}` : ""}`,
            code,
          });
          window.location.href = `../index.html?${params.toString()}#feed`;
        },
      },
    },
    "Спросить по задаче",
  );
}

let hintBox;

function renderStep() {
  const step = steps[index];
  if (!step) return finish();
  enableCheck = () => {};
  root.replaceChildren(topBar());
  const stage = el("section", { class: "lesson-stage" });
  hintBox = el("div", { class: "hint-box", hidden: true });
  currentGetAnswer = null;
  currentExercise = null;

  if (step.type === "block") {
    stage.append(theoryStep(step.block));
    stage.append(hintBox);
    const actions = setActions(index === steps.length - 1 ? "Завершить" : "Дальше", () => {
      index += 1;
      renderStep();
    });
    actions.prepend(askAboutLessonLink());
    root.append(stage, actions);
  } else {
    stage.append(renderExercise(step.exercise));
    stage.append(hintBox);
    const feedback = el("div", { class: "lesson-feedback", hidden: true, attrs: { "aria-live": "polite" } });
    stage.append(feedback);
    const primary = el("button", { class: "button button-primary", type: "button", disabled: true }, "Проверить");
    const hint = el("button", { class: "text-link", type: "button" }, "Подсказка");
    hint.addEventListener("click", async () => {
      const level = hintsUsed + 1;
      try {
        const data = await apiLearning(`/exercises/${encodeURIComponent(step.exercise.key)}/hint`, { method: "POST", body: { level } });
        hintsUsed += 1;
        hintBox.hidden = false;
        hintBox.textContent = data.text;
        if (!data.next_level) hint.disabled = true;
      } catch {
        hintBox.hidden = false;
        hintBox.textContent = "Подсказок больше нет.";
      }
    });
    const actions = el("div", { class: "lesson-actions" }, askAboutLessonLink(), hint, primary);
    const check = async () => {
      const answer = currentGetAnswer?.();
      if (!answer) return;
      primary.disabled = true;
      primary.textContent = "Проверяем…";
      try {
        const result = await apiLearning(`/exercises/${encodeURIComponent(step.exercise.key)}/attempt`, {
          method: "POST",
          body: { session_id: sessionId, answer, client: { hints_used: hintsUsed } },
        });
        if (step.exercise.type === "find_error") {
          const chosen = stage.querySelector(".code-line.is-selected");
          if (chosen) chosen.classList.add(result.is_correct ? "is-correct" : "is-wrong");
        }
        feedback.hidden = false;
        feedback.className = `lesson-feedback ${result.is_correct ? "is-correct" : "is-wrong"}`;
        const xpNote = result.xp_awarded ? ` +${result.xp_awarded} миль` : "";
        feedback.textContent = (result.feedback?.message || (result.is_correct ? "Верно." : "Пока не так.")) + xpNote;
        if (result.is_correct) {
          primary.textContent = index === steps.length - 1 ? "Завершить" : "Дальше";
          primary.disabled = false;
          primary.onclick = async () => {
            if (index === steps.length - 1) {
              await finishLesson();
            } else {
              index += 1;
              renderStep();
            }
          };
        } else {
          primary.textContent = "Проверить ещё";
          primary.disabled = false;
          primary.onclick = check;
        }
      } catch (error) {
        feedback.hidden = false;
        feedback.className = "lesson-feedback is-wrong";
        feedback.textContent = error.message;
        primary.textContent = "Проверить";
        primary.disabled = false;
      }
    };
    primary.onclick = check;
    root.append(stage, actions);
    enableCheck = () => {
      primary.disabled = !currentGetAnswer?.();
    };
  }
}

function celebrate() {
  const host = document.querySelector(".lesson-finish");
  if (!host) return;
  const colors = ["#0b5f66", "#e77c4d", "#7fc7bd", "#e2ac69", "#3f6f8f"];
  for (let i = 0; i < 26; i += 1) {
    const piece = el("span", {
      class: "confetti",
      style: `left:${8 + Math.random() * 84}%;background:${colors[i % colors.length]};animation-delay:${Math.random() * 220}ms;transform:rotate(${Math.random() * 180}deg)`,
    });
    host.append(piece);
    setTimeout(() => piece.remove(), 1700);
  }
}


function shareText() {
  return `Я прошёл урок «${lesson.title}» в кИТ${lesson.course?.title ? ` · ${lesson.course.title}` : ""}.`;
}

function downloadShareCard() {
  const canvas = document.createElement("canvas");
  const width = 1200;
  const height = 630;
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext("2d");
  ctx.fillStyle = "#0b3b4a";
  ctx.fillRect(0, 0, width, height);
  ctx.fillStyle = "#082a34";
  ctx.fillRect(0, 0, 22, height);
  ctx.fillStyle = "#e77c4d";
  ctx.beginPath();
  ctx.arc(1080, 110, 150, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = "#ffffff12";
  ctx.beginPath();
  ctx.arc(980, 610, 240, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = "#a9d4cd";
  ctx.font = "500 22px 'DM Mono', monospace";
  ctx.fillText("кИТ / УЧЕБНАЯ ГАВАНЬ", 70, 90);
  ctx.fillStyle = "#ffffff";
  ctx.font = "700 62px Manrope, sans-serif";
  const title = lesson.title.length > 34 ? `${lesson.title.slice(0, 31)}…` : lesson.title;
  ctx.fillText(title, 70, 230);
  ctx.fillStyle = "#cfe6e2";
  ctx.font = "400 30px Manrope, sans-serif";
  ctx.fillText("Урок пройден", 70, 290);
  ctx.fillStyle = "#e8b58f";
  ctx.font = "700 42px 'DM Mono', monospace";
  ctx.fillText(`+${lesson.xp_reward || 0} миль`, 70, 380);
  ctx.fillStyle = "#9fc7c1";
  ctx.font = "400 22px 'DM Mono', monospace";
  ctx.fillText(lesson.course?.title || "", 70, 470);
  ctx.fillText(new Date().toLocaleDateString("ru-RU", { day: "numeric", month: "long", year: "numeric" }), 70, 510);
  ctx.fillStyle = "#ffffff";
  ctx.font = "700 34px Manrope, sans-serif";
  ctx.fillText("кИТ", 930, 560);
  canvas.toBlob((blob) => {
    if (!blob) return;
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = "kit-lesson.png";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 2000);
  }, "image/png");
}

function sharePanel() {
  const status = el("span", { class: "share-status", attrs: { "aria-live": "polite" } });
  const copy = el(
    "button",
    {
      class: "button button-outline",
      type: "button",
      on: {
        click: async () => {
          try {
            await navigator.clipboard.writeText(shareText());
            status.textContent = "Текст скопирован";
          } catch {
            status.textContent = "Не удалось скопировать";
          }
        },
      },
    },
    "Скопировать текст",
  );
  const download = el(
    "button",
    { class: "button button-primary", type: "button", on: { click: downloadShareCard } },
    "Скачать карточку",
  );
  const share = el(
    "button",
    {
      class: "text-link",
      type: "button",
      on: {
        click: async () => {
          if (navigator.share) {
            try {
              await navigator.share({ title: "кИТ", text: shareText(), url: location.href });
            } catch {
              // пользователь отменил
            }
          } else {
            try {
              await navigator.clipboard.writeText(shareText());
              status.textContent = "Текст скопирован";
            } catch {
              status.textContent = "Поделиться не удалось";
            }
          }
        },
      },
    },
    "Поделиться",
  );
  return el(
    "div",
    { class: "share-panel" },
    el("div", { class: "eyebrow" }, "РЕЗУЛЬТАТ"),
    el("h3", {}, "Забери карточку с собой"),
    el("p", { class: "muted" }, "PNG 1200×630 для форума, соцсетей или отчёта."),
    el("div", { class: "share-actions" }, copy, download, share),
    status,
  );
}

function animateXp() {
  const node = document.querySelector(".finish-xp");
  if (!node) return;
  const target = Number(node.dataset.target || 0);
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    node.textContent = `+${target} миль`;
    return;
  }
  const started = performance.now();
  const tick = (now) => {
    const progress = Math.min(1, (now - started) / 900);
    const value = Math.round(target * (1 - Math.pow(1 - progress, 3)));
    node.textContent = `+${value} миль`;
    if (progress < 1) requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
}

async function finishLesson() {
  try {
    const result = await apiLearning(`/lessons/${encodeURIComponent(lesson.key)}/complete`, {
      method: "POST",
      body: { session_id: sessionId },
    });
    completed = true;
    mount(
      root,
      el(
        "section",
        { class: "lesson-finish" },
        el("div", { class: "finish-mark" }, "✓"),
        el("div", { class: "eyebrow" }, "УРОК ПРОЙДЕН"),
        el("h1", {}, "Курс верный."),
        result.xp_awarded ? el("div", { class: "finish-xp", dataset: { target: String(result.xp_awarded) } }, "+0 миль") : null,
        el("p", { class: "muted" }, `«${lesson.title}» — готово. ${result.next ? "Следующий шаг уже открыт." : "Это был последний шаг курса."}`),
        el(
          "div",
          { class: "hero-actions" },
          result.next
            ? el("a", { class: "button button-primary", href: `lesson.html?key=${encodeURIComponent(result.next.key)}` }, `Дальше: ${result.next.title}`)
            : el("a", { class: "button button-primary", href: `course.html?slug=${encodeURIComponent(lesson.course.slug)}` }, "К курсу"),
          el("a", { class: "text-link", href: `course.html?slug=${encodeURIComponent(lesson.course.slug)}` }, "На фарватер →"),
        ),
      ),
    );
    document.querySelector(".lesson-finish")?.append(sharePanel());
    animateXp();
    celebrate();
  } catch (error) {
    showStatus(document.querySelector(".lesson-feedback") || root, error.message, "error");
  }
}

function finish() {
  finishLesson();
}

async function load() {
  const key = new URLSearchParams(location.search).get("key");
  if (!key) {
    mount(root, el("div", { class: "learning-card" }, el("h1", {}, "Урок не выбран"), el("a", { class: "button button-primary", href: "catalog.html" }, "В каталог")));
    return;
  }
  try {
    lesson = await apiLearning(`/lessons/${encodeURIComponent(key)}`);
    steps = buildSteps();
    if (!lesson.session) {
      const started = await apiLearning(`/lessons/${encodeURIComponent(key)}/start`, { method: "POST" });
      sessionId = started.session_id;
    } else {
      sessionId = lesson.session.id;
    }
    index = 0;
    renderStep();
    enableCheck();
    if (steps.some((step) => step.type === "exercise" && step.exercise.type === "code")) {
      // Прогреваем Pyodide, пока пользователь читает теорию.
      runPython("", [], 20000);
    }
  } catch (error) {
    if (!getToken()) {
      location.href = `login.html?return_to=${encodeURIComponent(`lesson.html?key=${key}`)}`;
      return;
    }
    mount(
      root,
      el(
        "div",
        { class: "learning-card" },
        el("h1", {}, "Урок пока закрыт"),
        el("p", { class: "muted" }, error.message),
        el("a", { class: "button button-primary", href: `course.html?slug=${encodeURIComponent("python-fundamentals")}` }, "Вернуться к карте"),
      ),
    );
  }
}

load();
