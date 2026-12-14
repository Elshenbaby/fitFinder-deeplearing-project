/* FitFinder UI behaviour: text-flip buttons, scroll reveals, counters, score rings, chart tooltips, embedding map. */
(function () {
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // ---- text flip on buttons/links marked data-flip
  function flip(root) {
    root.querySelectorAll("[data-flip]:not([data-flipped])").forEach((el) => {
      const t = el.textContent.trim();
      if (!t) return;
      el.setAttribute("data-flipped", "");
      el.innerHTML = "";
      const w = document.createElement("span");
      w.className = "flip-t";
      const a = document.createElement("span"); a.textContent = t;
      const b = document.createElement("span"); b.textContent = t; b.setAttribute("aria-hidden", "true");
      w.append(a, b); el.append(w);
    });
  }

  // ---- reveal on scroll (+ score rings + counters start when visible)
  const io = "IntersectionObserver" in window ? new IntersectionObserver((entries) => {
    entries.forEach((e) => {
      if (!e.isIntersecting) return;
      e.target.classList.add("is-in");
      e.target.querySelectorAll && e.target.querySelectorAll("[data-count]").forEach(count);
      if (e.target.matches("[data-count]")) count(e.target);
      io.unobserve(e.target);
    });
  }, { rootMargin: "0px 0px -8% 0px", threshold: 0.08 }) : null;

  function reveal(root) {
    root.querySelectorAll("[data-reveal], .split-line, [data-count]").forEach((el) => {
      if (io && !reduce) io.observe(el); else { el.classList.add("is-in"); if (el.matches("[data-count]")) count(el); }
    });
  }

  function count(el) {
    if (el.dataset.counted) return;
    el.dataset.counted = "1";
    const end = parseFloat(el.dataset.count), dec = parseInt(el.dataset.dec || "0", 10);
    const fmt = (v) => v.toLocaleString("en-US", { minimumFractionDigits: dec, maximumFractionDigits: dec });
    if (reduce || !isFinite(end)) { el.textContent = fmt(end); return; }
    const t0 = performance.now(), dur = 1400;
    const step = (t) => {
      const p = Math.min(1, (t - t0) / dur), e = 1 - Math.pow(1 - p, 3);
      el.textContent = fmt(end * e);
      if (p < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  }

  function rings(root) {
    root.querySelectorAll(".score-ring .val:not([data-ringed])").forEach((c) => {
      c.setAttribute("data-ringed", "");
      if (reduce) return;
      const target = c.getAttribute("stroke-dashoffset");
      c.style.strokeDashoffset = c.getAttribute("stroke-dasharray");
      requestAnimationFrame(() => requestAnimationFrame(() => { c.style.strokeDashoffset = target; }));
    });
  }

  // ---- hover glow follows the pointer
  document.addEventListener("pointermove", (e) => {
    const g = e.target.closest && e.target.closest(".glow");
    if (!g) return;
    const r = g.getBoundingClientRect();
    g.style.setProperty("--mx", `${e.clientX - r.left}px`);
    g.style.setProperty("--my", `${e.clientY - r.top}px`);
  });

  // ---- tooltips for chart marks: [data-tip]
  const tip = document.createElement("div");
  tip.className = "tip"; tip.setAttribute("role", "tooltip");
  document.addEventListener("DOMContentLoaded", () => document.body.appendChild(tip));
  document.addEventListener("pointerover", (e) => {
    const t = e.target.closest && e.target.closest("[data-tip]");
    if (!t) return;
    tip.textContent = t.dataset.tip; tip.classList.add("on");
  });
  document.addEventListener("pointerout", (e) => {
    const t = e.target.closest && e.target.closest("[data-tip]");
    if (t && !t.contains(e.relatedTarget)) tip.classList.remove("on");
  });
  document.addEventListener("pointermove", (e) => {
    if (!tip.classList.contains("on")) return;
    const x = Math.min(e.clientX + 14, window.innerWidth - tip.offsetWidth - 8);
    tip.style.left = `${x}px`; tip.style.top = `${e.clientY + 16}px`;
  });

  // ---- live slider value
  document.addEventListener("input", (e) => {
    if (e.target.matches("[data-out]")) {
      const o = document.getElementById(e.target.dataset.out);
      if (o) o.textContent = e.target.value;
    }
  });

  // ---- the embedding map on the landing page: real CVs projected to 2-D with PCA
  function initMap() {
    const canvas = document.getElementById("map");
    if (!canvas || canvas.dataset.ready) return;
    canvas.dataset.ready = "1";
    const ctx = canvas.getContext("2d");
    let pts = [], cats = [], hot = -1, W = 0, H = 0, dpr = 1, mouse = { x: -1e4, y: -1e4 };
    const legend = document.getElementById("map-legend");
    const label = document.getElementById("map-label");

    function size() {
      dpr = Math.min(2, window.devicePixelRatio || 1);
      const r = canvas.getBoundingClientRect();
      W = r.width; H = r.height;
      canvas.width = W * dpr; canvas.height = H * dpr;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }
    window.addEventListener("resize", size);
    canvas.addEventListener("pointermove", (e) => {
      const r = canvas.getBoundingClientRect(); mouse = { x: e.clientX - r.left, y: e.clientY - r.top };
    });
    canvas.addEventListener("pointerleave", () => { mouse = { x: -1e4, y: -1e4 }; });

    fetch(canvas.dataset.src).then((r) => r.json()).then((d) => {
      cats = d.categories || [];
      pts = (d.points || []).map((p, i) => ({ x: p[0], y: p[1], c: p[2], ph: (i * 2.399) % (Math.PI * 2) }));
      if (label && d.points && d.points.length) {
        label.textContent = `${d.points.length} CVs · PCA of 384-d embeddings · ${(d.explained * 100).toFixed(1)}% of variance shown`;
      }
      if (legend) {
        const counts = new Map();
        pts.forEach((p) => counts.set(p.c, (counts.get(p.c) || 0) + 1));
        const top = [...counts.entries()].filter(([c]) => c >= 0).sort((a, b) => b[1] - a[1]).slice(0, 10);
        legend.innerHTML = "";
        top.forEach(([c]) => {
          const b = document.createElement("button");
          b.type = "button"; b.className = "pill legend-item";
          b.textContent = cats[c].replace(/-/g, " ").toLowerCase();
          b.addEventListener("pointerenter", () => { hot = c; legend.querySelectorAll(".legend-item").forEach((x) => x.classList.toggle("is-on", x === b)); });
          b.addEventListener("focus", () => { hot = c; });
          legend.appendChild(b);
        });
        legend.addEventListener("pointerleave", () => { hot = -1; legend.querySelectorAll(".legend-item").forEach((x) => x.classList.remove("is-on")); });
      }
      size();
      requestAnimationFrame(draw);
    }).catch(() => {});

    function draw(t) {
      ctx.clearRect(0, 0, W, H);
      const s = Math.min(W, H) * 0.42, cx = W * 0.5, cy = H * 0.52, time = reduce ? 0 : t / 1000;
      for (const p of pts) {
        const x = cx + p.x * s * (W / H > 1.4 ? 1.5 : 1) + Math.sin(time * 0.35 + p.ph) * 3;
        const y = cy - p.y * s + Math.cos(time * 0.3 + p.ph) * 3;
        const d = Math.hypot(x - mouse.x, y - mouse.y);
        const near = d < 90 ? 1 - d / 90 : 0;
        const on = hot >= 0 && p.c === hot;
        ctx.beginPath();
        ctx.arc(x, y, on ? 2.6 : 1.5 + near * 1.6, 0, Math.PI * 2);
        if (on) ctx.fillStyle = "rgba(242,92,30,0.95)";
        else if (hot >= 0) ctx.fillStyle = "rgba(255,237,214,0.12)";
        else ctx.fillStyle = `rgba(255,237,214,${0.32 + near * 0.6})`;
        ctx.fill();
      }
      requestAnimationFrame(draw);
    }
  }

  // ---- forms marked data-busy: one submit only, and a visible "working" state on the button.
  // A second click used to cancel the upload in flight (the server then saw an empty, unreadable request).
  document.addEventListener("submit", (e) => {
    const form = e.target;
    if (!form.matches("form[data-busy]")) return;
    if (form.dataset.sending) { e.preventDefault(); return; }
    if (form.querySelector("[data-file-state='reading'], [data-file-state='bad']")) {
      e.preventDefault();
      const msg = form.querySelector("[data-file-msg]");
      if (msg) msg.classList.add("shake");
      return;
    }
    form.dataset.sending = "1";
    const btn = form.querySelector("button[type=submit], button:not([type])");
    if (btn) {
      btn.disabled = true;
      btn.setAttribute("aria-busy", "true");
      btn.innerHTML = '<span class="spin" aria-hidden="true"></span><span>' + (form.dataset.busy || "Working…") + "</span>";
    }
  });
  // Coming back with the browser's Back button restores the page as it was: re-enable it.
  window.addEventListener("pageshow", (e) => {
    if (e.persisted && document.querySelector("form[data-sending]")) location.reload();
  });

  // ---- PDF picker: check size and that the file can actually be read *before* uploading.
  document.addEventListener("change", async (e) => {
    const input = e.target;
    if (!input.matches("input[type=file][data-max-mb]")) return;
    const box = input.closest("[data-file-box]") || input.parentElement;
    const msg = box.querySelector("[data-file-msg]");
    const set = (state, text) => { input.dataset.fileState = state; if (msg) { msg.dataset.state = state; msg.textContent = text; msg.classList.remove("shake"); } };
    const f = input.files && input.files[0];
    if (!f) { set("", ""); return; }
    const kb = (n) => n > 1048576 ? (n / 1048576).toFixed(1) + " MB" : Math.max(1, Math.round(n / 1024)) + " KB";
    if (f.size > parseFloat(input.dataset.maxMb) * 1048576) {
      set("bad", `${f.name} is ${kb(f.size)}. The limit is ${input.dataset.maxMb} MB.`); input.value = ""; return;
    }
    set("reading", `Opening ${f.name}…`);
    const slow = setTimeout(() => set("reading", `Still opening ${f.name}… if it's stored in iCloud, macOS is downloading it first.`), 2500);
    try {
      const buf = await f.arrayBuffer();                 // forces the whole file to be readable now
      clearTimeout(slow);
      const head = new TextDecoder().decode(new Uint8Array(buf.slice(0, 5)));
      if (head !== "%PDF-") { set("bad", `${f.name} doesn't look like a PDF. Pick a .pdf or paste the text below.`); input.value = ""; return; }
      set("ok", `✓ ${f.name} · ${kb(f.size)} · ready`);
    } catch (err) {
      clearTimeout(slow);
      set("bad", `Couldn't read ${f.name}. If it's in iCloud, open it once (or choose "Download Now" in Finder) and pick it again, or paste the CV text below.`);
      input.value = "";
    }
  });

  function init(root) { flip(root); reveal(root); rings(root); initMap(); }
  document.addEventListener("DOMContentLoaded", () => init(document));
  document.addEventListener("htmx:afterSwap", (e) => init(e.target));
  document.addEventListener("htmx:afterSettle", (e) => init(e.target));
})();
