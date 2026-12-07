// Дополнительные интерактивные улучшения страницы.
(() => {
  const quickTags = document.querySelector("#quickTags");
  const tagNames = ["Python", "Основы", "Алгоритмы", "Веб-разработка", "Учёба ВГУВТ"];
  const search = document.querySelector("#searchInput");
  const clearSearch = document.querySelector("#clearSearch");
  const postList = document.querySelector("#postList");
  const progress = document.querySelector("#scrollProgress");
  const backTop = document.querySelector("#backTop");
  const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  quickTags.innerHTML = tagNames.map(tag => `<button class="quick-tag" type="button" data-tag="${tag}">${tag}</button>`).join("");
  document.documentElement.classList.add("enhanced-ready");

  function updateSearchClear() {
    clearSearch.hidden = search.value.length === 0;
  }
  function syncQuickTags() {
    const selected = document.querySelector(".tag-cloud .tag.selected")?.dataset.tag || "";
    quickTags.querySelectorAll("[data-tag]").forEach(button => button.classList.toggle("selected", button.dataset.tag === selected));
  }
  function enhancePosts() {
    postList.querySelectorAll(".post-card").forEach(card => {
      if (!prefersReducedMotion && !card.dataset.revealObserved) {
        card.dataset.revealObserved = "true";
        revealObserver.observe(card);
      } else if (prefersReducedMotion) {
        card.classList.add("is-visible");
      }

      const runToolbar = card.querySelector(".run-toolbar");
      const editor = card.querySelector(".code-editor");
      if (runToolbar && editor && !runToolbar.querySelector(".copy-code")) {
        const copy = document.createElement("button");
        copy.type = "button";
        copy.className = "copy-code";
        copy.dataset.copyCode = editor.dataset.code;
        copy.textContent = "▢ Копировать";
        copy.setAttribute("aria-label", "Скопировать пример кода");
        runToolbar.insertBefore(copy, runToolbar.querySelector(".run-button"));
      }
    });
  }

  const revealObserver = "IntersectionObserver" in window ? new IntersectionObserver(entries => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.classList.add("is-visible");
        revealObserver.unobserve(entry.target);
      }
    });
  }, {threshold:0.08, rootMargin:"0px 0px -24px 0px"}) : {observe:card => card.classList.add("is-visible"),unobserve:()=>{}};

  updateSearchClear();
  syncQuickTags();
  enhancePosts();

  search.addEventListener("input", updateSearchClear);
  clearSearch.addEventListener("click", () => {
    search.value = "";
    search.dispatchEvent(new Event("input", {bubbles:true}));
    search.focus();
  });

  document.addEventListener("click", event => {
    if (event.target.closest("#quickTags [data-tag]")) {
      requestAnimationFrame(syncQuickTags);
    }
    const copyButton = event.target.closest("[data-copy-code]");
    if (copyButton) {
      const editor = document.querySelector(`[data-code="${copyButton.dataset.copyCode}"]`);
      if (!editor) return;
      const code = editor.value;
      const done = () => {copyButton.textContent = "✓ Скопировано";setTimeout(() => {if(copyButton.isConnected) copyButton.textContent="▢ Копировать";},1600);};
      if (navigator.clipboard?.writeText) {
        navigator.clipboard.writeText(code).then(done).catch(() => fallbackCopy(code, done));
      } else fallbackCopy(code, done);
    }
  });

  function fallbackCopy(text, done) {
    const temporary = document.createElement("textarea");
    temporary.value = text;
    temporary.style.position = "fixed";
    temporary.style.opacity = "0";
    document.body.append(temporary);
    temporary.select();
    try { document.execCommand("copy"); done(); }
    catch { document.querySelector("#toast").textContent = "Не удалось скопировать — выдели код вручную.";document.querySelector("#toast").classList.add("show"); }
    temporary.remove();
  }

  document.querySelector("#clearFilters").addEventListener("click", () => {
    requestAnimationFrame(() => {updateSearchClear();syncQuickTags();});
  });
  document.querySelectorAll("#askHero,#askFeed,#askSide").forEach(button => button.addEventListener("click", () => {
    setTimeout(() => document.querySelector('#questionForm [name="title"]').focus(), 0);
  }));
  document.querySelector("#questionForm").addEventListener("keydown", event => {
    if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
      event.preventDefault();
      document.querySelector('#questionForm button[type="submit"]').click();
    }
  });

  let ticking = false;
  function updateScrollUI() {
    const maxScroll = document.documentElement.scrollHeight - window.innerHeight;
    const percent = maxScroll > 0 ? (window.scrollY / maxScroll) * 100 : 0;
    progress.style.width = `${percent}%`;
    backTop.classList.toggle("visible", window.scrollY > 500);
    ticking = false;
  }
  window.addEventListener("scroll", () => {
    if (!ticking) {window.requestAnimationFrame(updateScrollUI);ticking=true;}
  }, {passive:true});
  backTop.addEventListener("click", () => window.scrollTo({top:0,behavior:prefersReducedMotion?"auto":"smooth"}));
  updateScrollUI();

  const postObserver = new MutationObserver(enhancePosts);
  postObserver.observe(postList, {childList:true});

  if (!prefersReducedMotion && "IntersectionObserver" in window) {
    const sections = ["#feed", "#how", "#community"].map(selector => document.querySelector(selector)).filter(Boolean);
    const navObserver = new IntersectionObserver(entries => {
      const visible = entries.filter(entry => entry.isIntersecting).sort((a,b) => b.intersectionRatio-a.intersectionRatio)[0];
      if (!visible) return;
      document.querySelectorAll(".top-nav a").forEach(link => link.classList.toggle("nav-active", link.hash === `#${visible.target.id}`));
    }, {rootMargin:"-25% 0px -60% 0px",threshold:[0,.2,.5]});
    sections.forEach(section => navObserver.observe(section));
  }
})();
