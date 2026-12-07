/**
 * DIODE SHIELD // NTRO SIH26145
 * Minimal Product-Grade Motion:
 * - Light / Dark theme toggle
 * - Top 2px scroll progress hairline
 * - Staggered word reveal (preserving italic <span> on line 2)
 * - IntersectionObserver card entrance stagger
 * - Subtle pointer proximity tint across cards
 */

(() => {
  "use strict";

  document.documentElement.classList.add("js");
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // 1. Light / Dark Theme Toggle
  const themeBtn = document.getElementById("themeToggle");
  const sunIcon = document.getElementById("sunIcon");
  const moonIcon = document.getElementById("moonIcon");
  const STORAGE_KEY = "diode_shield_theme";

  function applyTheme(isDark) {
    document.body.classList.toggle("dark-theme", isDark);
    if (sunIcon && moonIcon) {
      sunIcon.style.display = isDark ? "none" : "block";
      moonIcon.style.display = isDark ? "block" : "none";
    }
    if (themeBtn) {
      themeBtn.setAttribute("aria-label", isDark ? "Switch to light mode" : "Switch to dark mode");
    }
  }

  applyTheme(localStorage.getItem(STORAGE_KEY) === "dark");

  if (themeBtn) {
    themeBtn.addEventListener("click", () => {
      const nextDark = !document.body.classList.contains("dark-theme");
      applyTheme(nextDark);
      localStorage.setItem(STORAGE_KEY, nextDark ? "dark" : "light");
    });
  }

  // 2. Top Scroll Progress Hairline
  const progressBar = document.querySelector(".scroll-progress");
  if (progressBar && !reduceMotion) {
    let scrollTicking = false;
    const updateProgress = () => {
      scrollTicking = false;
      const docHeight = document.documentElement.scrollHeight - window.innerHeight;
      const progress = docHeight > 0 ? Math.min(1, Math.max(0, window.scrollY / docHeight)) : 0;
      progressBar.style.transform = `scaleX(${progress.toFixed(4)})`;
    };
    window.addEventListener(
      "scroll",
      () => {
        if (!scrollTicking) {
          scrollTicking = true;
          requestAnimationFrame(updateProgress);
        }
      },
      { passive: true }
    );
    updateProgress();
  }

  // 3. Staggered Word Reveal (preserves child <br> and <span> styling)
  function splitTextNodes(container, wordCounter) {
    const nodes = Array.from(container.childNodes);
    nodes.forEach((node) => {
      if (node.nodeType === Node.TEXT_NODE) {
        const frag = document.createDocumentFragment();
        const parts = (node.textContent || "").split(/(\s+)/);
        parts.forEach((part) => {
          if (!part.trim()) {
            if (part) frag.appendChild(document.createTextNode(part));
            return;
          }
          const span = document.createElement("span");
          span.className = "word-reveal__word";
          span.setAttribute("aria-hidden", "true");
          span.style.setProperty("--word-index", wordCounter.idx++);
          span.textContent = part;
          frag.appendChild(span);
        });
        node.replaceWith(frag);
      } else if (node.nodeType === Node.ELEMENT_NODE && node.tagName !== "BR") {
        splitTextNodes(node, wordCounter);
      }
    });
  }

  function initWordReveals() {
    const targets = Array.from(document.querySelectorAll("[data-word-reveal]"));
    if (!targets.length) return;

    targets.forEach((el) => {
      const fullText = (el.textContent || "").replace(/\s+/g, " ").trim();
      el.setAttribute("aria-label", fullText);
      splitTextNodes(el, { idx: 0 });
      el.classList.add("is-ready");
    });

    if (reduceMotion || !("IntersectionObserver" in window)) {
      targets.forEach((el) => el.classList.add("is-visible"));
      return;
    }

    const observer = new IntersectionObserver(
      (entries, io) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-visible");
            io.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.15 }
    );
    targets.forEach((el) => observer.observe(el));
  }

  // 4. Staggered Card Reveal on Scroll
  function initCardReveals() {
    const cards = Array.from(document.querySelectorAll("[data-reveal]"));
    if (!cards.length) return;

    if (reduceMotion || !("IntersectionObserver" in window)) {
      cards.forEach((el) => el.classList.add("is-visible"));
      return;
    }

    const observer = new IntersectionObserver(
      (entries, io) => {
        let batchIdx = 0;
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.style.setProperty("--reveal-delay", `${batchIdx * 65}ms`);
            entry.target.classList.add("is-visible");
            batchIdx++;
            io.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.12 }
    );
    cards.forEach((el) => observer.observe(el));
  }

  // 5. Quiet Pointer Tint on Cards
  function initCardPointerTint() {
    if (reduceMotion || window.matchMedia("(pointer: coarse)").matches) return;
    const cards = Array.from(document.querySelectorAll(".statute-card, .feature-card, .scenario-card"));
    if (!cards.length) return;

    cards.forEach((card) => {
      card.addEventListener("pointermove", (e) => {
        const rect = card.getBoundingClientRect();
        card.style.setProperty("--mx", `${e.clientX - rect.left}px`);
        card.style.setProperty("--my", `${e.clientY - rect.top}px`);
        card.style.setProperty("--mo", "1");
      });
      card.addEventListener("pointerleave", () => {
        card.style.setProperty("--mo", "0");
      });
    });
  }

  initWordReveals();
  initCardReveals();
  initCardPointerTint();

  // 7. Custom Minimal Cursor Follower (Desktop Pointer Only)
  if (!reduceMotion && !window.matchMedia("(pointer: coarse)").matches) {
    const dot = document.createElement("div");
    dot.className = "cursor-dot";
    const ring = document.createElement("div");
    ring.className = "cursor-ring";
    document.body.appendChild(dot);
    document.body.appendChild(ring);

    let mx = -100, my = -100;
    let rx = -100, ry = -100;
    let visible = false;

    const tickCursor = () => {
      rx += (mx - rx) * 0.18;
      ry += (my - ry) * 0.18;
      dot.style.transform = `translate3d(${mx}px, ${my}px, 0)`;
      ring.style.transform = `translate3d(${rx.toFixed(1)}px, ${ry.toFixed(1)}px, 0)`;
      requestAnimationFrame(tickCursor);
    };
    requestAnimationFrame(tickCursor);

    document.addEventListener("pointermove", (e) => {
      mx = e.clientX;
      my = e.clientY;
      if (!visible) {
        visible = true;
        dot.style.opacity = "1";
        ring.style.opacity = "1";
      }
      const interactive = e.target.closest("a, button, input, select, textarea, label, tr[data-id], .statute-card, .feature-card");
      ring.classList.toggle("is-hover", Boolean(interactive));
    });

    document.addEventListener("pointerdown", () => ring.classList.add("is-down"));
    document.addEventListener("pointerup", () => ring.classList.remove("is-down"));
    document.addEventListener("pointerleave", () => {
      visible = false;
      dot.style.opacity = "0";
      ring.style.opacity = "0";
    });
  }

  // 6. Contact Us / Raise a Ticket Modal
  const openTicketBtn = document.getElementById("openTicketBtn");
  const closeTicketBtn = document.getElementById("closeTicketBtn");
  const ticketBackdrop = document.getElementById("ticketBackdrop");
  const ticketForm = document.getElementById("ticketForm");
  const ticketStatus = document.getElementById("ticketStatus");

  if (openTicketBtn && ticketBackdrop) {
    const closeModal = () => {
      ticketBackdrop.classList.remove("open");
      ticketBackdrop.setAttribute("aria-hidden", "true");
    };
    openTicketBtn.addEventListener("click", () => {
      if (ticketStatus) ticketStatus.hidden = true;
      ticketBackdrop.classList.add("open");
      ticketBackdrop.setAttribute("aria-hidden", "false");
    });
    if (closeTicketBtn) closeTicketBtn.addEventListener("click", closeModal);
    ticketBackdrop.addEventListener("click", (e) => {
      if (e.target === ticketBackdrop) closeModal();
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && ticketBackdrop.classList.contains("open")) closeModal();
    });
    if (ticketForm) {
      ticketForm.addEventListener("submit", (e) => {
        e.preventDefault();
        if (ticketStatus) ticketStatus.hidden = false;
        ticketForm.reset();
      });
    }
  }
})();
