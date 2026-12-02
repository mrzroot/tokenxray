// Faithful browser port of tokenxray/parser.py + tokenxray/analyzer.py
// (multi-format JSONL parser, malformed-line skip, script-aware estimator,
// duplicate reads, retry loops, bloated outputs, context-rot curve & compact rules).

const I18N = {
  en: {
    skip: "Skip to content",
    badge: "v1.0.0 · PYTHON 3.9+ · ZERO DEPS",
    eyebrow: "CONTEXT-WINDOW PROFILER & ROT OBSERVATORY",
    heroTitle: "Context-Window Tomography for AI Agent Sessions",
    heroLead: "Long coding sessions degrade silently before hitting the context cap: duplicate file reads, 3+ failing retry loops, and giant lockfile dumps trigger context rot. tokenxray inspects Claude Code, Codex, and Gemini CLI transcripts offline and generates .claudeignore compaction rules.",
    ctaLab: "Profile Transcript",
    ctaRepo: "Source & HTML Report",
    tomoTitle: "CONTEXT UTILIZATION & ROT TOMOGRAPH (WINDOW: 100k DEMO)",
    labTitle: "JSONL Transcript Profiler & Compaction Generator",
    labBadge: "Browser port of parser.py + analyzer.py",
    pSpiral: "Context-Rot Spiral (Duplicates + Retry + Lockfile)",
    pHealthy: "Healthy Compact Session",
    pMalformed: "Bilingual + Malformed JSONL Line",
    btnAnalyze: "Analyze Transcript",
    inLabel: "Transcript Lines (Claude Code / OpenAI Codex / Generic JSONL)",
    outLabel: "Waste Findings & .claudeignore / .cursorignore Rules",
    f1Title: "Script-Aware Accounting",
    f1Desc: "Uses exact API usage fields when present and a deterministic script-aware heuristic (Latin ~4 chars/tok, Persian/CJK ~1.8 chars/tok) when absent.",
    f2Title: "Three Waste Detectors",
    f2Desc: "Flags duplicate file reads with no intervening edit, 3+ consecutive failing tool retries, and bloated outputs (>15% of window or >=12k tokens).",
    f3Title: "Resilient JSONL & HTML Export",
    f3Desc: "Skips malformed JSONL lines while reporting line numbers, emits --json for CI, and writes a self-contained --html flamebar report.",
    honestyNote: "Note: The interactive observatory runs a faithful JS port of parser.py and analyzer.py in your browser using a 100k demo window so presets show clear transitions.",
    footLeft: "tokenxray v1.0.0 · Built by Mohammadreza Zare (mrzroot)",
    footPortfolio: "MRZ Ecosystem",
    footRepo: "GitHub Repository",
    themeLabels: { dark: "Dark", light: "Light", system: "System" }
  },
  fa: {
    skip: "پرش به محتوا",
    badge: "v1.0.0 · پایتون ۳٫۹+ · بدون وابستگی",
    eyebrow: "پروفایلر پنجرهٔ زمینه و رصدخانهٔ فرسایش زمینه",
    heroTitle: "توموگرافی پنجرهٔ زمینه برای نشست‌های ایجنت کدنویسی",
    heroLead: "نشست‌های طولانی پیش از رسیدن به سقف توکن بی‌صدا افت می‌کنند: خواندن تکراری فایل‌ها، چرخهٔ ۳+ خطای پیاپی و خروجی‌های عظیم lockfile باعث فرسایش زمینه (Context Rot) می‌شوند. tokenxray لاگ‌های Claude Code، Codex و Gemini CLI را آفلاین تحلیل می‌کند و قوانین .claudeignore می‌سازد.",
    ctaLab: "تحلیل نشست نمونه",
    ctaRepo: "کد منبع و گزارش HTML",
    tomoTitle: "توموگراف مصرف پنجره و نقطهٔ فرسایش (پنجرهٔ نمونه: ۱۰۰k)",
    labTitle: "تحلیلگر JSONL و مولد قوانین فشرده‌سازی",
    labBadge: "پورت دقیق parser.py + analyzer.py",
    pSpiral: "مارپیچ فرسایش (تکرار + خطای پیاپی + Lockfile)",
    pHealthy: "نشست سالم و فشرده",
    pMalformed: "متن دوزبانه + خط خراب JSONL",
    btnAnalyze: "تحلیل نشست",
    inLabel: "خطوط نشست (Claude Code / OpenAI Codex / JSONL عمومی)",
    outLabel: "یافته‌های اتلاف توکن و قوانین پیشنهادی .claudeignore",
    f1Title: "حسابرسی آگاه از خط و الفبا",
    f1Desc: "در صورت وجود مقدار دقیق usage را می‌خواند و در نبود آن برآوردگر حساس به الفبا (لاتین ~۴ نویسه، فارسی/CJK ~۱٫۸ نویسه به ازای هر توکن) را اعمال می‌کند.",
    f2Title: "سه آشکارساز اتلاف",
    f2Desc: "خواندن تکراری فایل بدون ویرایش میانی، ۳+ تلاش ناموفق پیاپی و خروجی‌های متورم (>۱۵٪ پنجره یا >=۱۲k توکن) را شناسایی می‌کند.",
    f3Title: "خوانش مقاوم JSONL و گزارش HTML",
    f3Desc: "خطوط خراب JSONL را با گزارش شمارهٔ خط رد می‌کند، خروجی --json برای CI می‌دهد و گزارش مستقل --html می‌سازد.",
    honestyNote: "یادداشت: رصدخانهٔ بالا پورت دقیق parser.py و analyzer.py را با پنجرهٔ نمونهٔ ۱۰۰k در مرورگر اجرا می‌کند تا گذار به ناحیهٔ فرسایش شفاف دیده شود.",
    footLeft: "tokenxray v1.0.0 · ساختهٔ محمدرضا زارع (mrzroot)",
    footPortfolio: "اکوسیستم MRZ",
    footRepo: "مخزن گیت‌هاب",
    themeLabels: { dark: "تاریک", light: "روشن", system: "سیستم" }
  }
};

const NON_LATIN_RE = /[\u0600-\u06FF\u0750-\u077F\u4E00-\u9FFF\u3040-\u30FF]/g;
const DEMO_WINDOW = 100_000;

function estimateTokens(text) {
  if (!text) return 0;
  const nonLatin = (text.match(NON_LATIN_RE) || []).length;
  const latin = Math.max(0, text.length - nonLatin);
  return Math.max(1, Math.round(latin / 4 + nonLatin / 1.8));
}

function isWriteTool(name) {
  const low = (name || "").toLowerCase();
  return ["write", "edit", "patch", "replace", "create"].some((k) => low.includes(k));
}

function analyzeJsonlText(rawText, windowSize = DEMO_WINDOW) {
  const lines = rawText.split(/\r?\n/);
  const events = [];
  const skippedLines = [];

  lines.forEach((rawLine, idx) => {
    const trimmed = rawLine.trim();
    if (!trimmed) return;
    let obj;
    try {
      obj = JSON.parse(trimmed);
    } catch {
      skippedLines.push(idx + 1);
      return;
    }
    const msg = obj.message && typeof obj.message === "object" ? obj.message : obj;
    const role = String(msg.role || obj.type || "user").toLowerCase();
    const text = typeof msg.content === "string" ? msg.content : JSON.stringify(msg.content ?? msg);
    const usage = msg.usage || obj.usage;
    let exactTok = null;
    if (usage && typeof usage.total_tokens === "number") exactTok = usage.total_tokens;
    const tok = exactTok !== null ? exactTok : (typeof obj.tokens === "number" ? obj.tokens : estimateTokens(text));
    const cat = obj.category || (role === "system" ? "system" : (obj.tool_name && /read|view/i.test(obj.tool_name) ? "file_reads" : (role === "tool" ? "tool_outputs" : (role === "assistant" ? "assistant_code" : "user_prompts"))));
    events.push({
      index: events.length + 1,
      role,
      category: cat,
      tokens: tok,
      estimated: exactTok === null && typeof obj.tokens !== "number",
      tool: obj.tool_name || null,
      path: obj.path || null,
      is_error: Boolean(obj.is_error) || /error:|traceback|exit code 1/i.test(text),
      is_correction: role === "user" && /wrong|instead|still broken|failed|اشتباه|نشد/i.test(text)
    });
  });

  const byCat = { system: 0, tool_schemas: 0, file_reads: 0, tool_outputs: 0, assistant_code: 0, assistant_prose: 0, user_prompts: 0 };
  const readsSinceEdit = new Map();
  const bloated = [];
  const retryLoops = [];
  let consecutiveErr = [];
  let totalTokens = 0;
  let exactEvents = 0;
  let rotOnset = null;
  const timeline = [];

  for (const ev of events) {
    totalTokens += ev.tokens;
    if (!ev.estimated) exactEvents++;
    byCat[ev.category] = (byCat[ev.category] || 0) + ev.tokens;

    if (ev.category === "file_reads" && ev.path) {
      if (!readsSinceEdit.has(ev.path)) readsSinceEdit.set(ev.path, []);
      readsSinceEdit.get(ev.path).push(ev);
    } else if (ev.path && isWriteTool(ev.tool)) {
      readsSinceEdit.delete(ev.path);
    }

    if ((ev.category === "tool_outputs" || ev.category === "file_reads") && (ev.tokens >= windowSize * 0.15 || ev.tokens >= 12000)) {
      bloated.push({ turn: ev.index, tool: ev.tool || "tool", path: ev.path, tokens: ev.tokens });
    }

    if (ev.is_error) {
      consecutiveErr.push(ev);
    } else if (ev.role === "tool" || ev.category === "user_prompts") {
      if (consecutiveErr.length >= 3) {
        retryLoops.push({
          start: consecutiveErr[0].index,
          end: consecutiveErr[consecutiveErr.length - 1].index,
          count: consecutiveErr.length,
          wasted: consecutiveErr.reduce((s, e) => s + e.tokens, 0)
        });
      }
      consecutiveErr = [];
    }

    const util = (totalTokens / windowSize) * 100;
    if (rotOnset === null && util >= 60 && (ev.is_error || ev.is_correction)) rotOnset = ev.index;
    timeline.push({ turn: ev.index, tokens: ev.tokens, cumulative: totalTokens, utilPct: util, isError: ev.is_error, isRotOnset: rotOnset === ev.index });
  }
  if (consecutiveErr.length >= 3) {
    retryLoops.push({
      start: consecutiveErr[0].index,
      end: consecutiveErr[consecutiveErr.length - 1].index,
      count: consecutiveErr.length,
      wasted: consecutiveErr.reduce((s, e) => s + e.tokens, 0)
    });
  }

  const dupReads = [];
  for (const [p, list] of readsSinceEdit.entries()) {
    if (list.length >= 2) {
      dupReads.push({ path: p, count: list.length, wasted: list.slice(1).reduce((s, e) => s + e.tokens, 0) });
    }
  }

  const wastedTokens =
    dupReads.reduce((s, d) => s + d.wasted, 0) +
    retryLoops.reduce((s, r) => s + r.wasted, 0) +
    bloated.reduce((s, b) => s + Math.floor(b.tokens * 0.5), 0);

  const utilPct = Math.round((totalTokens / windowSize) * 1000) / 10;
  const lateErr = timeline.filter((t) => t.utilPct >= 60 && t.isError).length;
  const rotScore = Math.min(100, Math.floor(Math.max(0, utilPct - 50) * 0.9 + retryLoops.length * 22 + dupReads.length * 10 + lateErr * 7));
  const rotStatus = (rotScore >= 60 || utilPct >= 85) ? "severe" : ((rotScore >= 30 || utilPct >= 60) ? "warning" : "healthy");

  const ignorePatterns = bloated.map((b) => b.path).filter((p) => p && /(lock\.json|yarn\.lock|pnpm-lock|dist\/|node_modules\/)/.test(p));

  return {
    turns: events.length,
    skippedLines,
    totalTokens,
    utilPct,
    exactEvents,
    estimatedEvents: events.length - exactEvents,
    byCat,
    dupReads,
    retryLoops,
    bloated,
    wastedTokens,
    rotScore,
    rotStatus,
    rotOnset,
    timeline,
    ignorePatterns
  };
}

const PRESETS = {
  spiral: [
    { role: "system", category: "system", content: "You are a senior repository engineer.", tokens: 4200 },
    { role: "user", content: "Fix checkout totals and update the pricing test.", tokens: 1800 },
    { role: "tool", category: "file_reads", tool_name: "read_file", path: "src/pricing.ts", content: "export function total() ...", tokens: 8500 },
    { role: "tool", category: "file_reads", tool_name: "read_file", path: "package-lock.json", content: "{ \"lockfileVersion\": 3 ... }", tokens: 24000 },
    { role: "tool", category: "file_reads", tool_name: "read_file", path: "src/pricing.ts", content: "export function total() ...", tokens: 8500 },
    { role: "tool", category: "tool_outputs", tool_name: "run_tests", is_error: true, content: "Error: expected 120 received 118", tokens: 6500 },
    { role: "tool", category: "tool_outputs", tool_name: "run_tests", is_error: true, content: "Error: expected 120 received 119", tokens: 6800 },
    { role: "tool", category: "tool_outputs", tool_name: "run_tests", is_error: true, content: "Error: timeout after 5000ms", tokens: 7100 },
    { role: "user", content: "That is wrong, it is still broken — please check lines 10-40 only.", tokens: 1900 }
  ].map((o) => JSON.stringify(o)).join("\n"),

  healthy: [
    { role: "system", category: "system", content: "Follow AGENTS.md", tokens: 1200 },
    { role: "user", content: "Add validation to parseDate()", tokens: 350 },
    { role: "tool", category: "file_reads", tool_name: "read_file", path: "src/date.ts", content: "export function parseDate() {}", tokens: 2100 },
    { role: "assistant", category: "assistant_code", tool_name: "edit_file", path: "src/date.ts", content: "Applied targeted edit", tokens: 1400 },
    { role: "tool", category: "tool_outputs", tool_name: "run_tests", content: "12/12 tests passed", tokens: 900 }
  ].map((o) => JSON.stringify(o)).join("\n"),

  malformed: [
    JSON.stringify({ role: "user", content: "لطفاً تابع محاسبه مالیات در فایل src/tax.py را بررسی کن." }),
    "{broken json line here without closing brace",
    JSON.stringify({ role: "tool", category: "file_reads", tool_name: "read_file", path: "src/tax.py", content: "def calc_tax(amount): return amount * 0.09", usage: { total_tokens: 1850 } }),
    JSON.stringify({ role: "tool", category: "file_reads", tool_name: "read_file", path: "src/tax.py", content: "def calc_tax(amount): return amount * 0.09" })
  ].join("\n")
};

let lastReport = null;
const mqDark = window.matchMedia("(prefers-color-scheme: dark)");
const mqReduced = window.matchMedia("(prefers-reduced-motion: reduce)");
const cssVar = (n, fb) => getComputedStyle(document.documentElement).getPropertyValue(n).trim() || fb;

function getLang() { return document.documentElement.lang === "fa" ? "fa" : "en"; }

function applyTheme(mode) {
  const valid = mode === "dark" || mode === "light" || mode === "system" ? mode : "system";
  try { localStorage.setItem("mrz-theme", valid); } catch {}
  const resolved = valid === "system" ? (mqDark.matches ? "dark" : "light") : valid;
  document.documentElement.dataset.theme = resolved;
  document.documentElement.dataset.themeMode = valid;
  document.querySelectorAll("[data-theme-choice]").forEach((btn) => {
    btn.setAttribute("aria-pressed", String(btn.dataset.themeChoice === valid));
  });
}

function applyLang(lang) {
  const next = lang === "fa" ? "fa" : "en";
  try { localStorage.setItem("mrz-lang", next); } catch {}
  document.documentElement.lang = next;
  document.documentElement.dir = next === "fa" ? "rtl" : "ltr";
  const dict = I18N[next];
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    const k = el.dataset.i18n;
    if (dict[k]) el.textContent = dict[k];
  });
  document.querySelectorAll("[data-theme-choice]").forEach((btn) => {
    btn.textContent = dict.themeLabels[btn.dataset.themeChoice];
  });
  document.querySelectorAll("[data-lang-choice]").forEach((btn) => {
    btn.setAttribute("aria-pressed", String(btn.dataset.langChoice === next));
  });
  document.querySelectorAll("a[data-eco]").forEach((a) => {
    const base = a.dataset.ecoBase || a.getAttribute("href").split("?")[0];
    a.dataset.ecoBase = base;
    a.setAttribute("href", `${base}?lang=${next}`);
  });
  try {
    const u = new URL(location.href);
    u.searchParams.set("lang", next);
    history.replaceState(null, "", u.toString());
  } catch {}
}

function initTomographCanvas() {
  const canvas = document.getElementById("tomoCanvas");
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  let w = 0, h = 0, t = 0, raf = 0, visible = true;

  function resize() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const rect = canvas.getBoundingClientRect();
    w = Math.max(280, rect.width);
    h = 240;
    canvas.width = Math.round(w * dpr);
    canvas.height = Math.round(h * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    draw();
  }

  function draw() {
    const accent = cssVar("--accent", "#38bdf8");
    const fuchsia = cssVar("--fuchsia", "#e879f9");
    const rot = cssVar("--rot", "#f43f5e");
    const ok = cssVar("--ok", "#34d399");
    const muted = cssVar("--muted", "#93add1");
    const border = cssVar("--border-strong", "#32528a");

    ctx.clearRect(0, 0, w, h);
    const padL = 44, padR = 20, padT = 22, padB = 28;
    const gw = w - padL - padR;
    const gh = h - padT - padB;

    // 60% and 85% rot threshold bands
    const y60 = padT + gh * (1 - 0.6);
    const y85 = padT + gh * (1 - 0.85);
    ctx.fillStyle = rot;
    ctx.globalAlpha = 0.08;
    ctx.fillRect(padL, padT, gw, y85 - padT);
    ctx.fillStyle = fuchsia;
    ctx.globalAlpha = 0.06;
    ctx.fillRect(padL, y85, gw, y60 - y85);
    ctx.globalAlpha = 1;

    ctx.strokeStyle = border;
    ctx.setLineDash([4, 4]);
    ctx.lineWidth = 1;
    [y60, y85].forEach((yy, idx) => {
      ctx.beginPath(); ctx.moveTo(padL, yy); ctx.lineTo(padL + gw, yy); ctx.stroke();
      ctx.fillStyle = idx === 0 ? fuchsia : rot;
      ctx.font = '600 9.5px "JetBrains Mono", monospace';
      ctx.textAlign = "left";
      ctx.fillText(idx === 0 ? "60% ROT ZONE" : "85% SEVERE", padL + 6, yy - 4);
    });
    ctx.setLineDash([]);

    if (!lastReport || !lastReport.timeline.length) return;
    const tl = lastReport.timeline;
    const n = tl.length;
    const stepX = n > 1 ? gw / (n - 1) : gw;

    // Cumulative token curve
    ctx.strokeStyle = accent;
    ctx.lineWidth = 2.4;
    ctx.beginPath();
    tl.forEach((pt, idx) => {
      const x = padL + (n === 1 ? gw * 0.5 : idx * stepX);
      const y = padT + gh * (1 - Math.min(1, pt.utilPct / 100));
      if (idx === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    });
    ctx.stroke();

    // Points + rot onset marker
    tl.forEach((pt, idx) => {
      const x = padL + (n === 1 ? gw * 0.5 : idx * stepX);
      const y = padT + gh * (1 - Math.min(1, pt.utilPct / 100));
      ctx.fillStyle = pt.isRotOnset ? rot : (pt.isError ? fuchsia : ok);
      ctx.beginPath();
      ctx.arc(x, y, pt.isRotOnset ? 6 : 4, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = muted;
      ctx.font = '400 9px "JetBrains Mono", monospace';
      ctx.fillText(`T${pt.turn}`, x - 7, h - 10);
    });

    // Scanning X-ray sweep beam
    const sweepRatio = mqReduced.matches ? 0.65 : ((t * 0.005) % 1);
    const sx = padL + sweepRatio * gw;
    ctx.strokeStyle = accent;
    ctx.globalAlpha = 0.35;
    ctx.lineWidth = 1.5;
    ctx.beginPath(); ctx.moveTo(sx, padT); ctx.lineTo(sx, padT + gh); ctx.stroke();
    ctx.globalAlpha = 1;
  }

  function loop() {
    raf = 0;
    if (!visible || document.hidden || mqReduced.matches) return;
    t++;
    draw();
    raf = requestAnimationFrame(loop);
  }
  const start = () => { if (!raf) raf = requestAnimationFrame(loop); };

  new ResizeObserver(resize).observe(canvas);
  new IntersectionObserver(([e]) => { visible = e.isIntersecting; if (visible) start(); }).observe(canvas);
  document.addEventListener("visibilitychange", start);
  mqReduced.addEventListener("change", () => { draw(); start(); });
  mqDark.addEventListener("change", () => { if (document.documentElement.dataset.themeMode === "system") applyTheme("system"); draw(); });
  resize();
  start();
}

function esc(s) {
  return String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
}

function runAnalysis() {
  const txt = document.getElementById("jsonlIn").value;
  const r = analyzeJsonlText(txt, DEMO_WINDOW);
  lastReport = r;

  document.getElementById("kpiTotal").textContent = `${r.totalTokens.toLocaleString()} tok (${r.utilPct}%)`;
  const rotEl = document.getElementById("kpiRot");
  rotEl.className = `kpi-pill ${r.rotStatus}`;
  rotEl.textContent = `ROT: ${r.rotStatus.toUpperCase()} (${r.rotScore}/100${r.rotOnset ? `, onset T${r.rotOnset}` : ""})`;
  document.getElementById("kpiEst").textContent = `exact=${r.exactEvents} · est=${r.estimatedEvents}`;

  // Flamebar
  const total = Math.max(1, r.totalTokens);
  const colors = {
    system: "#64748b",
    file_reads: "var(--accent)",
    tool_outputs: "var(--fuchsia)",
    assistant_code: "var(--ok)",
    user_prompts: "#f59e0b"
  };
  document.getElementById("flamebar").innerHTML = Object.entries(colors).map(([cat, col]) => {
    const pct = ((r.byCat[cat] || 0) / total) * 100;
    return pct > 0 ? `<div style="width:${pct.toFixed(1)}%;background:${col}" title="${cat}: ${r.byCat[cat]}"></div>` : "";
  }).join("");

  const items = [];
  if (r.skippedLines.length) {
    items.push(`<div class="waste-item"><strong>Skipped malformed JSONL line(s):</strong> ${r.skippedLines.join(", ")}</div>`);
  }
  r.dupReads.forEach((d) => {
    items.push(`<div class="waste-item"><strong>Duplicate Read:</strong> <code>${esc(d.path)}</code> read ${d.count}x (~${d.wasted.toLocaleString()} wasted tok)</div>`);
  });
  r.retryLoops.forEach((l) => {
    items.push(`<div class="waste-item rot"><strong>Retry Loop:</strong> turns ${l.start}-${l.end} (${l.count} consecutive failures, ~${l.wasted.toLocaleString()} tok)</div>`);
  });
  r.bloated.forEach((b) => {
    items.push(`<div class="waste-item rot"><strong>Bloated Output:</strong> turn ${b.turn} <code>${esc(b.path || b.tool)}</code> (${b.tokens.toLocaleString()} tok)</div>`);
  });
  if (r.ignorePatterns.length) {
    items.push(`<div class="waste-item ok"><strong>Add to .claudeignore / .cursorignore:</strong> <code>${r.ignorePatterns.map(esc).join(", ")}</code></div>`);
  }
  if (!items.length) {
    items.push(`<div class="waste-item ok"><strong>Clean Session:</strong> 0 duplicate reads, 0 retry loops, 0 bloated outputs (~${r.wastedTokens} wasted tok).</div>`);
  }
  document.getElementById("reportOut").innerHTML = items.join("");
}

document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("jsonlIn").value = PRESETS.spiral;
  document.querySelectorAll("[data-theme-choice]").forEach((btn) => {
    btn.addEventListener("click", () => applyTheme(btn.dataset.themeChoice));
  });
  document.querySelectorAll("[data-lang-choice]").forEach((btn) => {
    btn.addEventListener("click", () => applyLang(btn.dataset.langChoice));
  });
  document.querySelectorAll("[data-preset]").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.getElementById("jsonlIn").value = PRESETS[btn.dataset.preset];
      runAnalysis();
    });
  });
  document.getElementById("analyzeBtn").addEventListener("click", runAnalysis);

  applyTheme(document.documentElement.dataset.themeMode || "system");
  applyLang(getLang());
  runAnalysis();
  initTomographCanvas();
});
