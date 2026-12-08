import { apiLearning } from "./api.js";
import {
  courseCard,
  el,
  mount,
  renderAuthNav,
  showStatus,
} from "./ui.js";

const authNav = document.querySelector("#authNav");
renderAuthNav(authNav);

const grid = document.querySelector("#courseGrid");
const statusNode = document.querySelector("#catalogStatus");
const search = document.querySelector("#searchInput");
const trackSelect = document.querySelector("#trackSelect");
const levelSelect = document.querySelector("#levelSelect");

let timer;

async function loadTracks() {
  try {
    const data = await apiLearning("/tracks");
    for (const track of data.items || []) {
      trackSelect.append(el("option", { value: track.slug }, track.title));
    }
  } catch {
    // catalog still works without the track filter
  }
}

async function loadCourses() {
  const params = new URLSearchParams();
  if (search.value.trim()) params.set("q", search.value.trim());
  if (trackSelect.value) params.set("track", trackSelect.value);
  if (levelSelect.value) params.set("level", levelSelect.value);
  grid.replaceChildren(el("p", { class: "muted" }, "Загружаем…"));
  try {
    const data = await apiLearning(`/courses?${params.toString()}`);
    const items = data.items || [];
    if (!items.length) {
      mount(
        grid,
        el("div", { class: "learning-card" }, el("h3", {}, "Ничего не нашлось"), el("p", { class: "muted" }, "Попробуй другой запрос или сбрось фильтры.")),
      );
      return;
    }
    mount(grid, ...items.map((course) => courseCard(course)));
  } catch (error) {
    showStatus(statusNode, error.message, "error");
  }
}

search.addEventListener("input", () => {
  clearTimeout(timer);
  timer = setTimeout(loadCourses, 250);
});
trackSelect.addEventListener("change", loadCourses);
levelSelect.addEventListener("change", loadCourses);

loadTracks();
loadCourses();
