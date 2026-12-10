import { apiAuth, setSession } from "./api.js";
import { renderAuthNav, showStatus } from "./ui.js";

renderAuthNav(document.querySelector("#authNav"));

const form = document.querySelector("#authForm");
const statusNode = document.querySelector("#authStatus");
const submit = document.querySelector("#authSubmit");
const nameField = document.querySelector("#nameField");
const loginTab = document.querySelector("#loginTab");
const registerTab = document.querySelector("#registerTab");
const returnToRaw = new URLSearchParams(location.search).get("return_to") || "course.html?slug=python-fundamentals";
// Защита от open redirect: разрешаем только относительные URL и внутренние страницы
const returnTo = returnToRaw.startsWith("http")
  ? "course.html?slug=python-fundamentals"
  : returnToRaw;
const demoButton = document.querySelector("#demoLogin");

let mode = "login";

function setMode(next) {
  mode = next;
  const isRegister = mode === "register";
  loginTab.classList.toggle("active", !isRegister);
  registerTab.classList.toggle("active", isRegister);
  nameField.hidden = !isRegister;
  form.querySelector('[name="display_name"]').required = isRegister;
  form.querySelector('[name="password"]').autocomplete = isRegister ? "new-password" : "current-password";
  submit.textContent = isRegister ? "Создать аккаунт" : "Войти";
}

loginTab.addEventListener("click", () => setMode("login"));
registerTab.addEventListener("click", () => setMode("register"));

demoButton.addEventListener("click", async () => {
  demoButton.disabled = true;
  demoButton.textContent = "Готовим демо…";
  try {
    const result = await apiAuth("/demo", { method: "POST" });
    setSession(result);
    location.href = returnTo;
  } catch (error) {
    showStatus(statusNode, error.message, "error");
    demoButton.disabled = false;
    demoButton.textContent = "▶ Подняться на борт (демо)";
  }
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const data = new FormData(form);
  const payload = {
    email: String(data.get("email") || "").trim(),
    password: String(data.get("password") || ""),
  };
  if (mode === "register") payload.display_name = String(data.get("display_name") || "").trim();

  submit.disabled = true;
  try {
    const result = await apiAuth(mode === "register" ? "/register" : "/login", {
      method: "POST",
      body: payload,
    });
    setSession(result);
    location.href = returnTo;
  } catch (error) {
    showStatus(statusNode, error.message, "error");
  } finally {
    submit.disabled = false;
  }
});
