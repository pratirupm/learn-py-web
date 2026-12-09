(() => {
  const root = document.documentElement;
  const toggles = document.querySelectorAll("[data-theme-toggle]");
  const meta = document.querySelector('meta[name="theme-color"]');

  const syncTheme = () => {
    const dark = root.dataset.bsTheme === "dark";
    toggles.forEach((button) => {
      button.setAttribute("aria-pressed", String(dark));
    });
    if (meta) meta.content = dark ? "#09090b" : "#fafafa";
  };

  toggles.forEach((button) => {
    button.addEventListener("click", () => {
      const dark = root.dataset.bsTheme !== "dark";
      root.dataset.bsTheme = dark ? "dark" : "light";
      try {
        localStorage.setItem("theme", dark ? "dark" : "light");
      } catch (_) {
        /* storage unavailable */
      }
      syncTheme();
    });
  });

  root.classList.add("js");
  syncTheme();

  document.querySelectorAll("[data-toggle-password]").forEach((button) => {
    const input = document.getElementById(button.dataset.togglePassword);
    if (!input) return;
    button.addEventListener("click", () => {
      const show = input.type === "password";
      input.type = show ? "text" : "password";
      button.setAttribute("aria-pressed", String(show));
    });
  });

  document.querySelectorAll("[data-copy]").forEach((button) => {
    const target = document.getElementById(button.dataset.copy);
    if (!target || !navigator.clipboard) return;
    const status = document.getElementById(button.dataset.copyStatus || "");
    let timer;
    button.hidden = false;
    button.addEventListener("click", async () => {
      clearTimeout(timer);
      try {
        await navigator.clipboard.writeText(target.textContent.trim());
        if (status) {
          status.textContent = "Request ID copied.";
        }
        timer = setTimeout(() => {
          if (status) status.textContent = "";
        }, 2500);
      } catch (_) {
        if (status) {
          status.textContent = "Copy failed. Select the request ID instead.";
        }
        timer = setTimeout(() => {
          if (status) status.textContent = "";
        }, 3500);
      }
    });
  });

  const composer = document.querySelector("#title");
  document.querySelectorAll("[data-focus-composer]").forEach((link) => {
    link.addEventListener("click", (event) => {
      if (!composer) return;
      event.preventDefault();
      composer.focus({ preventScroll: true });
      composer.scrollIntoView({
        behavior: matchMedia("(prefers-reduced-motion: reduce)").matches
          ? "auto"
          : "smooth",
        block: "center",
      });
    });
  });
})();
