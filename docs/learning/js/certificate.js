import { apiLearning, getToken, getUser } from "./api.js";
import { el, mount, renderAuthNav } from "./ui.js";

renderAuthNav(document.querySelector("#authNav"));

const root = document.querySelector("#certificateRoot");
const slug = new URLSearchParams(location.search).get("slug") || "python-fundamentals";
const user = getUser();

function download(certificate) {
  const canvas = document.createElement("canvas");
  const width = 1200;
  const height = 800;
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext("2d");
  ctx.fillStyle = "#f5f4ef";
  ctx.fillRect(0, 0, width, height);
  ctx.strokeStyle = "#0b5f66";
  ctx.lineWidth = 4;
  ctx.strokeRect(36, 36, width - 72, height - 72);
  ctx.strokeStyle = "#d9b06b";
  ctx.lineWidth = 1;
  ctx.strokeRect(52, 52, width - 104, height - 104);
  ctx.fillStyle = "#0b5f66";
  ctx.font = "500 20px 'DM Mono', monospace";
  ctx.fillText("КИТ / УЧЕБНАЯ ГАВАНЬ", 84, 110);
  ctx.fillStyle = "#0c2a35";
  ctx.font = "700 54px Manrope, sans-serif";
  ctx.fillText(certificate.preview ? "ПРЕДПРОСМОТР" : "СУДОВОЙ ДИПЛОМ", 84, 210);
  ctx.fillStyle = "#64716b";
  ctx.font = "400 26px Manrope, sans-serif";
  ctx.fillText("подтверждает, что", 84, 270);
  ctx.fillStyle = "#0c2a35";
  ctx.font = "700 48px Manrope, sans-serif";
  ctx.fillText(certificate.name, 84, 345);
  ctx.fillStyle = "#64716b";
  ctx.font = "400 26px Manrope, sans-serif";
  ctx.fillText("успешно прошёл рейс", 84, 405);
  ctx.fillStyle = "#0b5f66";
  ctx.font = certificate.course.length > 42 ? "700 26px Manrope, sans-serif" : "700 34px Manrope, sans-serif";
  ctx.fillText(certificate.course, 84, 465);
  ctx.fillStyle = "#0c2a35";
  ctx.font = "500 26px 'DM Mono', monospace";
  ctx.fillText(`${certificate.completed} из ${certificate.total} шагов`, 84, 540);
  ctx.fillStyle = "#64716b";
  ctx.font = "400 22px Manrope, sans-serif";
  ctx.fillText(`Навыков: ${certificate.skills}. Дата: ${certificate.date}`, 84, 590);
  ctx.fillStyle = "#e77c4d";
  ctx.beginPath();
  ctx.arc(1000, 660, 70, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = "#f5f4ef";
  ctx.font = "700 28px 'DM Mono', monospace";
  ctx.font = "700 22px 'DM Mono', monospace";
  ctx.textAlign = "center";
  ctx.fillText("КИТ", 1000, 672);
  ctx.textAlign = "left";
  canvas.toBlob((blob) => {
    if (!blob) return;
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = `kit-certificate-${slug}.png`;
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 2000);
  }, "image/png");
}

async function load() {
  if (!getToken()) {
    mount(root, el("div", { class: "learning-card" }, el("h3", {}, "Войди, чтобы открыть сертификат"), el("a", { class: "button button-primary", href: "login.html" }, "Войти")));
    return;
  }
  try {
    const [course, progress, gamification] = await Promise.all([
      apiLearning(`/courses/${encodeURIComponent(slug)}`),
      apiLearning(`/courses/${encodeURIComponent(slug)}/progress`),
      apiLearning("/users/me/gamification"),
    ]);
    const percent = Math.round((progress.percent || 0) * 100);
    const certificate = {
      name: user?.display_name || "Студент",
      course: course.title,
      completed: progress.completed,
      total: progress.total,
      skills: (gamification.skills || []).filter((skill) => skill.evidence_count > 0).length,
      date: new Date().toLocaleDateString("ru-RU", { day: "numeric", month: "long", year: "numeric" }),
      preview: percent < 100,
    };
    mount(
      root,
      el(
        "section",
        { class: `certificate ${certificate.preview ? "is-preview" : ""}` },
        el("div", { class: "certificate-top" }, el("span", { class: "mono" }, "КИТ / УЧЕБНАЯ ГАВАНЬ"), el("span", { class: "mono" }, certificate.preview ? "ПРЕДПРОСМОТР" : "ЗАВЕРШЕНО")),
        el("div", { class: "certificate-eyebrow" }, "СУДОВОЙ ДИПЛОМ"),
        el("h1", {}, certificate.name),
        el("p", { class: "certificate-sub" }, "успешно прошёл рейс"),
        el("h2", {}, certificate.course),
        el("div", { class: "certificate-meta" }, el("span", {}, `${certificate.completed} из ${certificate.total} шагов`), el("span", {}, `${percent}%`), el("span", {}, `${certificate.skills} ${certificate.skills % 10 === 1 && certificate.skills % 100 !== 11 ? "навык" : certificate.skills % 10 >= 2 && certificate.skills % 10 <= 4 && (certificate.skills % 100 < 10 || certificate.skills % 100 >= 20) ? "навыка" : "навыков"}`)),
        el("div", { class: "certificate-line" }),
        el("div", { class: "certificate-bottom" }, el("span", {}, certificate.date), el("span", { class: "certificate-buoy" }, "КИТ")),
        certificate.preview
          ? el("a", { class: "button button-primary certificate-cta", href: `course.html?slug=${encodeURIComponent(slug)}` }, "Продолжить курс")
          : null,
      ),
      el(
        "div",
        { class: "certificate-actions" },
        el("button", { class: "button button-primary", type: "button", on: { click: () => download(certificate) } }, "Скачать PNG"),
        el("a", { class: "text-link", href: `stats.html` }, "← Прогресс"),
      ),
    );
  } catch (error) {
    mount(root, el("div", { class: "learning-card" }, el("h3", {}, "Сертификат пока недоступен"), el("p", { class: "muted" }, error.message), el("a", { class: "button button-outline", href: `course.html?slug=${encodeURIComponent(slug)}` }, "К курсу")));
  }
}

load();
