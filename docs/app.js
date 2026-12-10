const posts = [
  {id:1,name:"Аня Крылова",avatar:"А",tone:"mint",course:"1 курс · ИВТ",date:"12 мин назад",title:"Почему функция возвращает None, хотя я вывожу результат?",body:"Пишу функцию для суммы чисел. В консоли значение правильное, но когда пытаюсь сохранить результат в переменную — получаю None. В чём разница между print и return?",tags:["Python","Основы"],votes:18,answers:3,solved:true,teacher:false,code:"def sum_numbers(a, b):\n    print(a + b)\n\nresult = sum_numbers(3, 5)\nprint('В переменной:', result)"},
  {id:2,name:"Миша Орлов",avatar:"М",tone:"coral",course:"1 курс · ИВТ",date:"34 мин назад",title:"Как проверить, что число простое? Не понимаю идею цикла",body:"Начал решать задачу из практики. Понимаю, что надо делить число, но не понимаю, до какого момента проверять и как остановить цикл, если нашёл делитель.",tags:["Алгоритмы","Python"],votes:12,answers:0,solved:false,teacher:false},
  {id:3,name:"Ирина Павлова",avatar:"И",tone:"lilac",course:"Преподаватель · Программирование",date:"1 ч назад",title:"Списки в Python: почему изменение внутри функции сохраняется?",body:"Коротко разобрала на примере разницу между изменяемыми и неизменяемыми типами. Попробуйте запустить код и поменять список — так проще увидеть, что происходит.",tags:["Python","Основы"],votes:31,answers:6,solved:true,teacher:true,code:"def add_item(items):\n    items.append('ВГУВТ')\n\nmy_list = ['Нижний Новгород']\nadd_item(my_list)\nprint(my_list)"},
  {id:4,name:"Данил Соколов",avatar:"Д",tone:"sky",course:"2 курс · ИВТ",date:"2 ч назад",title:"С чего начать сайт для курсового проекта?",body:"Нужно сделать небольшой сайт для учебного проекта. Пока знаю основы HTML и CSS. Подскажите, как лучше организовать файлы и добавить форму обратной связи?",tags:["Веб-разработка","Учёба ВГУВТ"],votes:9,answers:2,solved:false,teacher:false},
  {id:5,name:"Саша Белова",avatar:"С",tone:"gold",course:"1 курс · ИВТ",date:"Вчера",title:"Цикл for и range — как не запутаться с последним числом?",body:"В range(1, 5) получается 1, 2, 3, 4. Почему пятёрка не входит? Есть простой способ это запомнить?",tags:["Python","Основы"],votes:7,answers:1,solved:true,teacher:false,code:"for number in range(1, 5):\n    print(number)"}
];

const tagNames = ["Python", "Основы", "Алгоритмы", "Веб-разработка", "Учёба ВГУВТ"];
const state = {filter:"all", tag:"", query:"", sort:"new", expanded:false, votes:new Set(), saved:new Set()};
const postList = document.querySelector("#postList");
const emptyState = document.querySelector("#emptyState");
const searchInput = document.querySelector("#searchInput");
const toastNode = document.querySelector("#toast");
let toastTimer;
const host = window.location.hostname;
const isLocal = host === "localhost" || host === "127.0.0.1";
const API_BASE_URL = window.P52_API_ORIGIN || (isLocal ? "http://127.0.0.1:8001" : "https://port52.freesrv.com");
const API_POST_ID_OFFSET = 1_000_000_000;

const menuToggle = document.querySelector("#menuToggle");
const topNav = document.querySelector("#siteNav");
if (menuToggle && topNav) {
  const setMenuOpen = (open) => {
    topNav.classList.toggle("is-open", open);
    menuToggle.setAttribute("aria-expanded", String(open));
    menuToggle.textContent = open ? "×" : "☰";
  };
  menuToggle.addEventListener("click", () => setMenuOpen(!topNav.classList.contains("is-open")));
  topNav.querySelectorAll("a").forEach((link) => link.addEventListener("click", () => setMenuOpen(false)));
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") setMenuOpen(false);
  });
  document.addEventListener("click", (event) => {
    if (!topNav.contains(event.target) && !menuToggle.contains(event.target)) setMenuOpen(false);
  });
}

function renderForumAuth() {
  const container = document.querySelector("#authNav");
  if (!container) return;
  let user = null;
  try { user = JSON.parse(sessionStorage.getItem("p52_user") || "null"); } catch {}
  if (!user) {
    container.innerHTML = '<a class="profile-button" id="authControl" href="learning/login.html"><span class="avatar avatar-you">Я</span><span>Войти</span></a>';
    return;
  }
  const name = String(user.display_name || user.email || "Пользователь");
  container.innerHTML = `<span class="forum-user-name">${escapeHTML(name)}</span><button class="profile-button forum-logout" id="authControl" type="button"><span>Выйти</span></button>`;
  container.querySelector("#authControl").addEventListener("click", async () => {
    const token = sessionStorage.getItem("p52_token");
    if (token) {
      try {
        await fetch(`${API_BASE_URL}/api/auth/logout`, {
          method: "POST", headers: { Authorization: `Bearer ${token}` }, credentials: "omit",
        });
      } catch {}
    }
    sessionStorage.removeItem("p52_token");
    sessionStorage.removeItem("p52_user");
    renderForumAuth();
  });
}
renderForumAuth();

function addApiPost(apiPost) {
  const post = {...apiPost, id:API_POST_ID_OFFSET + Number(apiPost.id)};
  const existing = posts.find(item => item.id === post.id);
  if (existing) return existing;
  posts.push(post);
  return post;
}

async function loadServerPosts() {
  try {
    const response = await fetch(`${API_BASE_URL}/posts`);
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const serverPosts = await response.json();
    serverPosts.forEach(addApiPost);
    render();
  } catch (error) {
    console.warn("Не удалось загрузить вопросы с API:", error);
    showToast("API недоступен — пока показаны демо-вопросы.");
  }
}

function escapeHTML(value="") {
  return String(value).replace(/[&<>"']/g, char => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[char]));
}
function showToast(message) {
  toastNode.textContent = message;
  toastNode.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toastNode.classList.remove("show"), 2600);
}
function matchingPosts() {
  let result = posts.filter(post => {
    const text = `${post.title} ${post.body} ${post.name} ${post.tags.join(" ")}`.toLocaleLowerCase("ru");
    return (state.filter === "all" || (state.filter === "solved" ? post.solved : !post.solved)) &&
      (!state.tag || post.tags.includes(state.tag)) && (!state.query || text.includes(state.query.toLocaleLowerCase("ru")));
  });
  if (state.sort === "votes") result = result.sort((a,b) => b.votes - a.votes);
  else result = result.sort((a,b) => b.id - a.id);
  return state.expanded ? result : result.slice(0,4);
}
function renderPost(post) {
  const hasVoted = state.votes.has(post.id);
  const saved = state.saved.has(post.id);
  const tags = post.tags.map(tag => `<button class="tag ${state.tag===tag?"selected":""}" data-tag="${escapeHTML(tag)}">${escapeHTML(tag)}</button>`).join("");
  const badge = post.teacher ? `<span class="teacher-badge">ПРЕПОДАВАТЕЛЬ</span>` : "";
  const snippet = post.code ? `<div class="run-card"><div class="run-toolbar"><span>Python 3 · можно менять</span><button class="run-button" data-run="${post.id}">▶ Запустить</button></div><textarea class="code-editor" spellcheck="false" aria-label="Редактируемый пример Python" data-code="${post.id}">${escapeHTML(post.code)}</textarea><div class="run-output" id="output-${post.id}" aria-live="polite"></div></div>` : "";
  const status = post.solved ? `<span class="solved-label">✓ РЕШЕНО</span>` : "";
  const markSolved = !post.solved ? `<button class="post-action" data-solve="${post.id}">✓ Отметить решённым</button>` : "";
  return `<article class="post-card ${post.solved?"solved":""}" data-post="${post.id}">
    <div class="post-head"><div class="author"><span class="avatar avatar-small avatar-${post.tone}">${escapeHTML(post.avatar)}</span><div class="author-info"><b>${escapeHTML(post.name)}</b> ${badge}<br><span>${escapeHTML(post.course)}</span></div></div>${status || `<span class="post-date">${escapeHTML(post.date)}</span>`}</div>
    <h3 class="post-title">${escapeHTML(post.title)}</h3><p class="post-body">${escapeHTML(post.body)}</p>${snippet}
    <div class="post-tags">${tags}</div><div class="post-footer"><div class="post-actions"><div class="vote-control"><button class="${hasVoted?"voted":""}" data-vote="${post.id}" aria-label="Поддержать вопрос">↑</button><span>${post.votes + (hasVoted?1:0)}</span></div><button class="post-action" data-answer="${post.id}">↳ Ответить</button><button class="post-action" data-save="${post.id}">${saved?"★ Сохранено":"☆ Сохранить"}</button>${markSolved}</div><span class="answer-count"><b>${post.answers}</b> ${post.answers===1?"ответ":post.answers>1&&post.answers<5?"ответа":"ответов"}</span></div>
  </article>`;
}
function render() {
  const found = matchingPosts();
  postList.innerHTML = found.map(renderPost).join("");
  emptyState.hidden = found.length !== 0;
  document.querySelector(".feed-layout").hidden = found.length === 0;
  document.querySelector("#loadMore").hidden = state.expanded || posts.length <= 4 || state.tag || state.query || state.filter !== "all";
  document.querySelectorAll(".feed-tab").forEach(tab => {
    const active = tab.dataset.filter === state.filter;
    tab.classList.toggle("active", active);
    tab.setAttribute("aria-selected", String(active));
  });
  document.querySelectorAll(".tag-cloud .tag").forEach(tag => tag.classList.toggle("selected", tag.dataset.tag === state.tag));
}

document.querySelector("#tagCloud").innerHTML = tagNames.map(tag => `<button class="tag" data-tag="${escapeHTML(tag)}"># ${escapeHTML(tag)}</button>`).join("");
render();
loadServerPosts();
document.querySelectorAll(".feed-tab").forEach(tab => tab.addEventListener("click", () => {state.filter=tab.dataset.filter;state.expanded=true;render();}));
searchInput.addEventListener("input", () => {state.query=searchInput.value.trim();state.expanded=true;render();});
document.querySelector("#sortSelect").addEventListener("change", event => {state.sort=event.target.value;render();});
document.querySelector("#focusSearch").addEventListener("click", () => {document.querySelector("#feed").scrollIntoView({behavior:"smooth"});setTimeout(()=>searchInput.focus(),350);});
document.addEventListener("keydown", event => {if(event.key==="/" && !["INPUT","TEXTAREA"].includes(document.activeElement.tagName)){event.preventDefault();document.querySelector("#feed").scrollIntoView({behavior:"smooth"});setTimeout(()=>searchInput.focus(),350);}});
document.querySelector("#clearFilters").addEventListener("click", () => {state.filter="all";state.tag="";state.query="";state.expanded=false;searchInput.value="";render();});
document.querySelector("#loadMore").addEventListener("click", () => {state.expanded=true;render();});

const askDialog = document.querySelector("#askDialog");
function openAsk(prefill = {}) {
  const form = document.querySelector("#questionForm");
  form.reset();
  for (const field of ["title", "body", "code"]) {
    if (prefill[field]) form.elements[field].value = prefill[field];
  }
  askDialog.showModal();
  if (prefill.title) form.elements.title.focus();
}
["#askHero","#askFeed","#askSide"].forEach(selector=>document.querySelector(selector).addEventListener("click",openAsk));
document.querySelector("#closeDialog").addEventListener("click",()=>askDialog.close());
askDialog.addEventListener("click",event=>{if(event.target===askDialog)askDialog.close();});
document.querySelector("#questionForm").addEventListener("submit",async event=>{
  event.preventDefault();
  const formElement = event.currentTarget;
  const form = new FormData(formElement);
  const submitButton = formElement.querySelector('[type="submit"]');
  submitButton.disabled = true;

  try {
    const response = await fetch(`${API_BASE_URL}/posts`, {
      method:"POST",
      headers:{"Content-Type":"application/json"},
      body:JSON.stringify({
        title:String(form.get("title")).trim(),
        body:String(form.get("body")).trim(),
        tag:String(form.get("tag")),
        code:String(form.get("code")).trim() || null
      })
    });
    if (!response.ok) {
      let message = `Сервер ответил с кодом ${response.status}`;
      try {
        const error = await response.json();
        if (typeof error.detail === "string") message = error.detail;
      } catch {}
      throw new Error(message);
    }

    addApiPost(await response.json());
    formElement.reset();
    askDialog.close();
    state.filter="all";state.tag="";state.query="";state.sort="new";state.expanded=true;
    searchInput.value="";document.querySelector("#sortSelect").value="new";
    render();showToast("Вопрос сохранён на сервере");
    document.querySelector("#feed").scrollIntoView({behavior:"smooth"});
  } catch (error) {
    console.error("Не удалось отправить вопрос:", error);
    showToast(`Не удалось отправить вопрос: ${error.message}`);
  } finally {
    submitButton.disabled = false;
  }
});

const questionParams = new URLSearchParams(location.search);
if (questionParams.get("ask") === "1") {
  openAsk({ title: questionParams.get("title") || "", body: questionParams.get("body") || "", code: questionParams.get("code") || "" });
  history.replaceState(null, "", `${location.pathname}#feed`);
}

document.addEventListener("click",event=>{
  const tagButton=event.target.closest("[data-tag]");
  if(tagButton){state.tag=state.tag===tagButton.dataset.tag?"":tagButton.dataset.tag;state.expanded=true;render();document.querySelector("#feed").scrollIntoView({behavior:"smooth"});return;}
  const vote=event.target.closest("[data-vote]");
  if(vote){const id=Number(vote.dataset.vote);state.votes.has(id)?state.votes.delete(id):state.votes.add(id);render();return;}
  const save=event.target.closest("[data-save]");
  if(save){const id=Number(save.dataset.save);state.saved.has(id)?state.saved.delete(id):state.saved.add(id);render();showToast(state.saved.has(id)?"Добавлено в сохранённое":"Убрано из сохранённого");return;}
  const solve=event.target.closest("[data-solve]");
  if(solve){const post=posts.find(item=>item.id===Number(solve.dataset.solve));if(post){post.solved=true;post.answers=Math.max(1,post.answers);render();showToast("Тема отмечена решённой");}return;}
  const answer=event.target.closest("[data-answer]");
  if(answer){const post=posts.find(item=>item.id===Number(answer.dataset.answer));showToast(post?.answers?`В демо у вопроса ${post.answers} ответ(а). Полная ветка появится с сервером.`:"Ответов пока нет — начни обсуждение!");}
});

// Кешированный Worker для Pyodide
let pyodideWorkerUrl = null;
function getPyodideWorkerUrl() {
  if (pyodideWorkerUrl) return pyodideWorkerUrl;
  const workerSource = `
    self.onmessage = async (event) => {
      try {
        importScripts('https://cdn.jsdelivr.net/pyodide/v0.27.7/full/pyodide.js');
        const pyodide = await loadPyodide();
        pyodide.setStdout({batched: (text) => self.postMessage({kind: 'out', text})});
        pyodide.setStderr({batched: (text) => self.postMessage({kind: 'err', text})});
        await pyodide.runPythonAsync(event.data);
        self.postMessage({kind: 'done'});
      } catch (error) {
        self.postMessage({kind: 'error', text: String(error)});
      }
    };
  `;
  const blob = new Blob([workerSource], {type: "text/javascript"});
  pyodideWorkerUrl = URL.createObjectURL(blob);
  return pyodideWorkerUrl;
}

document.addEventListener("click", async event => {
  const button = event.target.closest("[data-run]");
  if (!button) return;
  const id = button.dataset.run;
  const editor = document.querySelector(`[data-code="${id}"]`);
  const output = document.querySelector(`#output-${id}`);
  const code = editor.value;
  output.className = "run-output show";
  output.textContent = "Запускаем Python в браузере… впервые может занять несколько секунд.";
  button.disabled = true;
  button.textContent = "⏳ Запуск…";

  let worker, timeout, printed = "";
  try {
    worker = new Worker(getPyodideWorkerUrl());
    timeout = setTimeout(() => {
      worker.terminate();
      output.textContent = "Время выполнения истекло (8 секунд). Проверь цикл в коде.";
      output.classList.add("error");
      button.disabled = false;
      button.textContent = "▶ Запустить";
    }, 8000);
    worker.onmessage = message => {
      const data = message.data;
      if (data.kind === "out" || data.kind === "err") {
        printed += data.text + "\n";
        output.textContent = printed.trimEnd();
        if (data.kind === "err") output.classList.add("error");
      }
      if (data.kind === "done" || data.kind === "error") {
        clearTimeout(timeout);
        if (data.kind === "error") {
          output.classList.add("error");
          output.textContent = (printed ? printed + "\n" : "") + data.text;
        } else if (!printed) output.textContent = "Готово — программа выполнилась без вывода.";
        button.disabled = false;
        button.textContent = "▶ Запустить";
        worker.terminate();
      }
    };
    worker.onerror = () => {
      clearTimeout(timeout);
      output.classList.add("error");
      output.textContent = "Не удалось загрузить Python. Проверь подключение к интернету и попробуй снова.";
      button.disabled = false;
      button.textContent = "▶ Запустить";
      worker.terminate();
    };
    worker.postMessage(code);
  } catch (error) {
    clearTimeout(timeout);
    output.classList.add("error");
    output.textContent = "Браузер не разрешил запустить изолированный код. Открой сайт через локальный сервер (инструкция в README).";
    button.disabled = false;
    button.textContent = "▶ Запустить";
    if (worker) worker.terminate();
  }
});
