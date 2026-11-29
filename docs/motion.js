// Hero motion for tokenxray: a context window filling up with token blocks; the pointer x-rays a column and sets the fill rate, a click scans for rotted tokens and compacts them out.
(() => {
  const hero = document.querySelector('.hero');
  if (!hero) return;
  const canvas = document.createElement('canvas');
  canvas.className = 'site-motion';
  canvas.setAttribute('aria-hidden', 'true');
  canvas.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;z-index:-1;pointer-events:none;border-radius:inherit';
  hero.style.position = 'relative';
  hero.style.isolation = 'isolate';
  hero.prepend(canvas);
  const ctx = canvas.getContext('2d');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const pointer = { x: 0.5, y: 0.5, inside: false };
  let w = 0, h = 0, raf = 0, visible = true, t = 0;
  const color = (name, fb) => getComputedStyle(document.documentElement).getPropertyValue(name).trim() || fb;

  function resize() {
    const dpr = Math.min(devicePixelRatio || 1, 2);
    w = hero.clientWidth; h = hero.clientHeight;
    canvas.width = w * dpr; canvas.height = h * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    draw();
  }

  // --- subject-specific state and drawing ---
  const COLS = 14, ROWS = 8, CAP = COLS * ROWS, SCAN = 90;
  const kind = () => { const r = Math.random(); return r < 0.3 ? 0 : r < 0.8 ? 1 : 2; }; // 0 prompt, 1 tool output, 2 rotted (duplicate read / retry / log dump)
  let tokens = Array.from({ length: CAP / 2 }, () => ({ k: kind(), a: 1 })), scan = 0, acc = 0;

  function draw() {
    const accent = color('--accent', '#f2b84b'), alt = color('--accent2', '#d9822b'), bad = color('--bad', '#f87171'), muted = color('--muted', '#b6a897');
    ctx.clearRect(0, 0, w, h);
    const s = Math.max(5, Math.min(h * 0.08, (w * 0.42) / COLS)), gap = s * 0.25, step = s + gap;
    const gw = COLS * step, gh = ROWS * step, x0 = w - gw - 18, y0 = (h - gh) / 2;
    acc += pointer.inside ? 0.05 + pointer.x * 0.4 : 0.12; // pointer further right streams tokens in faster
    while (acc >= 1) { acc--; if (tokens.length < CAP) tokens.push({ k: kind(), a: 0 }); }
    if (tokens.length >= CAP && !scan) scan = SCAN; // window full: auto-detect rot
    if (scan > 0 && --scan === 0) tokens = tokens.filter(tk => tk.k !== 2).slice(-Math.floor(CAP * 0.55));
    ctx.lineWidth = 1; ctx.strokeStyle = muted; ctx.globalAlpha = 0.16;
    ctx.strokeRect(x0 - gap, y0 - gap, gw + gap, gh + gap);
    const col = pointer.inside ? Math.floor((pointer.x * w - x0) / step) : -1;
    tokens.forEach((tk, i) => {
      tk.a = Math.min(1, tk.a + 0.08);
      const c = i % COLS, r = Math.floor(i / COLS), flagged = scan && tk.k === 2;
      ctx.fillStyle = flagged ? bad : tk.k === 0 ? accent : alt;
      ctx.globalAlpha = tk.a * (flagged ? 0.5 : c === col ? 0.38 : 0.17);
      ctx.fillRect(x0 + c * step, y0 + r * step, s, s);
    });
    const fill = tokens.length / CAP; // window usage meter, turns red near the limit
    ctx.globalAlpha = 0.28; ctx.fillStyle = fill > 0.85 ? bad : accent;
    ctx.fillRect(x0, y0 + gh + 4, (gw - gap) * fill, 3);
    if (scan) { ctx.globalAlpha = 0.35; ctx.fillStyle = accent; ctx.fillRect(x0 - gap + (1 - scan / SCAN) * gw, y0 - gap * 2, 2, gh + gap * 3); }
    ctx.globalAlpha = 1;
  }

  function loop() {
    raf = 0;
    if (!visible || document.hidden || reduced.matches) return;
    t++; draw();
    raf = requestAnimationFrame(loop);
  }
  const start = () => { if (!raf) raf = requestAnimationFrame(loop); };

  hero.addEventListener('pointermove', e => {
    const b = hero.getBoundingClientRect();
    pointer.x = (e.clientX - b.left) / b.width; pointer.y = (e.clientY - b.top) / b.height; pointer.inside = true;
  });
  hero.addEventListener('pointerleave', () => { pointer.inside = false; });
  hero.addEventListener('pointerdown', () => { if (!scan) scan = SCAN; if (reduced.matches) draw(); });
  new ResizeObserver(resize).observe(hero);
  new IntersectionObserver(([e]) => { visible = e.isIntersecting; start(); }).observe(hero);
  document.addEventListener('visibilitychange', start);
  reduced.addEventListener('change', () => { draw(); start(); });
  resize(); start();
})();
