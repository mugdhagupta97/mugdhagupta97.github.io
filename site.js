(() => {
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  document.documentElement.classList.add('js');

  /* mobile menu */
  const nav = document.querySelector('.nav');
  const burger = document.querySelector('.burger');
  if (burger) burger.addEventListener('click', () => {
    const open = nav.classList.toggle('open');
    burger.setAttribute('aria-expanded', open);
    burger.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
  });

  /* entrance fade, like UXfolio's */
  const targets = document.querySelectorAll('.col, .card, .gal-grid > *, .gal-phones > *, .p-img, .rel, .footer .wrap > *, .acc, .divider');
  if ('IntersectionObserver' in window && !reduce) {
    const io = new IntersectionObserver(es => es.forEach(e => {
      if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); }
    }), { rootMargin: '0px 0px -8% 0px' });
    targets.forEach(t => { t.classList.add('rv'); io.observe(t); });
  }

  /* project cards: subtle tilt following the pointer */
  const fine = matchMedia('(hover: hover) and (pointer: fine)').matches;
  if (fine && !reduce) {
    document.querySelectorAll('.pgrid .project, .rel').forEach(card => {
      const img = card.querySelector('.p-img, .rel-img');
      card.addEventListener('pointerleave', () => { if (img) { img.style.setProperty('--rx', '0deg'); img.style.setProperty('--ry', '0deg'); } });
      card.addEventListener('pointermove', e => {
        if (img && img.classList.contains('p-img')) {
          const r = img.getBoundingClientRect();
          const px = (e.clientX - r.left) / r.width - 0.5, py = (e.clientY - r.top) / r.height - 0.5;
          img.style.setProperty('--ry', (px * 5).toFixed(2) + 'deg');
          img.style.setProperty('--rx', (-py * 5).toFixed(2) + 'deg');
        }
      });
    });
  }

  /* sliders & carousels */
  document.querySelectorAll('[data-slider]').forEach(root => {
    const track = root.querySelector('.track');
    const slides = [...track.children];
    const dots = root.querySelector('.dots');
    const centred = root.classList.contains('carousel');
    let i = 0;
    slides.forEach((_, k) => {
      const b = document.createElement('button');
      b.type = 'button'; b.setAttribute('aria-label', 'Show image ' + (k + 1));
      b.addEventListener('click', () => go(k));
      dots.appendChild(b);
    });
    let x = 0;
    const offset = k => {
      const s = slides[k];
      return centred ? s.offsetLeft + s.offsetWidth / 2 - root.clientWidth / 2 : s.offsetLeft;
    };
    const setX = v => { track.style.transform = `translate3d(${-v}px,0,0)`; };
    function go(k, wrap = true) {
      const n = slides.length;
      i = wrap ? (k + n) % n : Math.max(0, Math.min(n - 1, k));
      x = offset(i);
      track.style.transition = '';
      setX(x);
      slides.forEach((s, k) => s.classList.toggle('on', k === i));
      [...dots.children].forEach((d, k) => d.classList.toggle('on', k === i));
    }
    root.querySelector('.prev')?.addEventListener('click', () => go(i - 1));
    root.querySelector('.next')?.addEventListener('click', () => go(i + 1));

    /* swipe / drag: the slides follow the finger, then settle on the nearest slide.
       Touch uses touch events (iPhone Safari cancels pointer events mid-swipe); mouse uses pointer events. */
    let p = null, dragged = false;
    const start = (cx, cy, t) => { p = { x0: cx, y0: cy, axis: null, hist: [[t, cx]], last: cx }; dragged = false; };
    const move = (cx, cy, t, e) => {
      if (!p) return;
      const dx = cx - p.x0, dy = cy - p.y0;
      if (!p.axis) {
        if (Math.abs(dx) < 6 && Math.abs(dy) < 6) return;
        p.axis = Math.abs(dx) > Math.abs(dy) ? 'x' : 'y';
        if (p.axis === 'y') { p = null; return; }
        dragged = true;
        track.style.transition = 'none';
      }
      if (e.cancelable) e.preventDefault();
      let d = dx;
      /* resist at the first and last slide */
      if ((i === 0 && d > 0) || (i === slides.length - 1 && d < 0)) d *= 0.35;
      setX(x - d);
      p.last = cx;
      p.hist.push([t, cx]);
      if (p.hist.length > 6) p.hist.shift();
    };
    const end = t => {
      if (!p) return;
      const st = p; p = null;
      if (st.axis !== 'x') return;
      const dx = st.last - st.x0;
      const [t0, x0] = st.hist[0];
      const v = (st.last - x0) / Math.max(1, t - t0); /* px per ms */
      const w = slides[i].offsetWidth;
      let k = i;
      if (Math.abs(v) > 0.3 || Math.abs(dx) > w * 0.18) k = i + (dx < 0 ? 1 : -1);
      go(k, false);
    };
    const cancel = () => { if (p) { const was = p.axis; p = null; if (was === 'x') go(i, false); } };
    /* touch */
    track.addEventListener('touchstart', e => { if (e.touches.length === 1) start(e.touches[0].clientX, e.touches[0].clientY, e.timeStamp); else cancel(); }, { passive: true });
    track.addEventListener('touchmove', e => { if (e.touches.length === 1) move(e.touches[0].clientX, e.touches[0].clientY, e.timeStamp, e); }, { passive: false });
    track.addEventListener('touchend', e => end(e.timeStamp));
    track.addEventListener('touchcancel', cancel);
    /* mouse / pen */
    let pid = null;
    track.addEventListener('pointerdown', e => {
      if (e.pointerType === 'touch' || (e.pointerType === 'mouse' && e.button !== 0)) return;
      pid = e.pointerId; start(e.clientX, e.clientY, e.timeStamp);
    });
    track.addEventListener('pointermove', e => {
      if (e.pointerId !== pid || !p) return;
      const was = p.axis;
      move(e.clientX, e.clientY, e.timeStamp, e);
      if (!was && p && p.axis === 'x') { try { track.setPointerCapture(e.pointerId); } catch (_) {} }
    });
    track.addEventListener('pointerup', e => { if (e.pointerId === pid) { pid = null; end(e.timeStamp); } });
    track.addEventListener('pointercancel', e => { if (e.pointerId === pid) { pid = null; cancel(); } });
    track.addEventListener('dragstart', e => e.preventDefault());
    /* a drag should never also count as a click */
    track.addEventListener('click', e => { if (dragged) { e.stopPropagation(); e.preventDefault(); dragged = false; } }, true);

    /* trackpad sideways swipe */
    let lock = 0;
    root.addEventListener('wheel', e => {
      if (Math.abs(e.deltaX) < Math.abs(e.deltaY) || Math.abs(e.deltaX) < 12) return;
      e.preventDefault();
      const now = Date.now(); if (now < lock) return;
      lock = now + 650; go(i + (e.deltaX > 0 ? 1 : -1), false);
    }, { passive: false });
    /* clicking a peeking slide brings it to the centre */
    slides.forEach((s, k) => s.addEventListener('click', () => { if (k !== i) go(k); }));
    /* only re-centre when the width really changes (phone address bars fire resize while scrolling) */
    let lastW = root.clientWidth;
    addEventListener('resize', () => { if (root.clientWidth !== lastW && !p) { lastW = root.clientWidth; go(i); } });
    addEventListener('load', () => go(i));
    slides.forEach(s => s.querySelectorAll('img').forEach(im => { if (!im.complete) im.addEventListener('load', () => { if (!p) go(i); }, { once: true }); }));
    go(0);
  });

  /* phone rows that scroll sideways on small screens get a dot indicator underneath */
  document.querySelectorAll('.gal-phones').forEach(row => {
    const items = [...row.children];
    const bar = document.createElement('div');
    bar.className = 'scroll-dots';
    const dots = document.createElement('div');
    dots.className = 'dots';
    bar.appendChild(dots);
    row.after(bar);
    items.forEach((it, k) => {
      const b = document.createElement('button');
      b.type = 'button'; b.setAttribute('aria-label', 'Show screen ' + (k + 1));
      b.addEventListener('click', () => row.scrollTo({ left: it.offsetLeft - (row.clientWidth - it.offsetWidth) / 2, behavior: 'smooth' }));
      dots.appendChild(b);
    });
    const upd = () => {
      const scrollable = row.scrollWidth > row.clientWidth + 4;
      bar.style.display = scrollable ? '' : 'none';
      if (!scrollable) return;
      const mid = row.scrollLeft + row.clientWidth / 2;
      let best = 0, bd = 1e9;
      items.forEach((it, k) => { const d = Math.abs(it.offsetLeft + it.offsetWidth / 2 - mid); if (d < bd) { bd = d; best = k; } });
      [...dots.children].forEach((d, k) => d.classList.toggle('on', k === best));
    };
    row.addEventListener('scroll', upd, { passive: true });
    addEventListener('resize', upd); addEventListener('load', upd); upd();
  });

  /* Sprout process bar: tick steps off as you scroll through the section range */
  document.querySelectorAll('[data-process]').forEach(wrap => {
    const steps = [...wrap.querySelectorAll('.psteps li')];
    const upd = () => {
      const r = wrap.getBoundingClientRect();
      const p = Math.min(1, Math.max(0, (innerHeight * 0.4 - r.top) / r.height));
      const n = Math.min(steps.length, Math.floor(p * steps.length) + 1);
      steps.forEach((s, k) => s.classList.toggle('on', k < n));
    };
    addEventListener('scroll', upd, { passive: true }); upd();
  });

  /* contact form → opens the visitor's email app */
  document.querySelectorAll('.cform').forEach(f => f.addEventListener('submit', e => {
    e.preventDefault();
    const d = new FormData(f);
    const to = f.dataset.to;
    const body = `${d.get('message')}\n\n— ${d.get('name')} (${d.get('email')})`;
    location.href = `mailto:${to}?subject=${encodeURIComponent('Hello from your portfolio')}&body=${encodeURIComponent(body)}`;
  }));

  /* home: dot grid matched to UXfolio's (2px dots on a 20px grid, #E1E1E1 → black near the cursor,
     fast moves and clicks push dots away, then they spring back over ~1.5s) */
  const cv = document.querySelector('.dotgrid');
  if (cv) {
    const ctx = cv.getContext('2d');
    const GAP = 20, R = 1, PROX = 150, SPEED = 600, SHOCK = 250, SHOCK_K = 5, RET = 900;
    const base = [225, 225, 225], act = [9, 9, 9];
    let dots = [], W = 0, H = 0, running = false;
    const m = { x: -1e4, y: -1e4, lx: 0, ly: 0, lt: 0 };
    const elastic = p => p >= 1 ? 1 : Math.pow(2, -10 * p) * Math.sin((p * 10 - 0.75) * (2 * Math.PI / 3)) + 1;
    function build() {
      const r = cv.getBoundingClientRect(), dpr = Math.min(2, devicePixelRatio || 1);
      W = r.width; H = r.height;
      cv.width = W * dpr; cv.height = H * dpr;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      dots = [];
      const cols = Math.floor((W + GAP) / GAP), rows = Math.floor((H + GAP) / GAP);
      const ox = (W - (cols - 1) * GAP) / 2, oy = (H - (rows - 1) * GAP) / 2;
      for (let y = 0; y < rows; y++) for (let x = 0; x < cols; x++)
        dots.push({ x: ox + x * GAP, y: oy + y * GAP, fx: 0, fy: 0, t0: -1 });
    }
    function kick(d, fx, fy) { if (reduce) return; d.fx = fx; d.fy = fy; d.t0 = performance.now(); }
    function offset(d, now) {
      if (d.t0 < 0) return [0, 0];
      const t = now - d.t0, OUT = 180;
      if (t < OUT) { const k = 1 - Math.pow(1 - t / OUT, 3); return [d.fx * k, d.fy * k]; }
      const p = (t - OUT) / RET;
      if (p >= 1) { d.t0 = -1; return [0, 0]; }
      const k = Math.pow(1 - p, 3); return [d.fx * k, d.fy * k];   // smooth glide back, no wobble
    }
    function frame(now) {
      ctx.clearRect(0, 0, W, H);
      for (const d of dots) {
        const [ox, oy] = offset(d, now);
        const x = d.x + ox, y = d.y + oy;
        const dist = Math.hypot(d.x - m.x, d.y - m.y);
        let c = base;
        if (dist < PROX) { const t = 1 - dist / PROX; c = base.map((v, k) => Math.round(v + (act[k] - v) * t)); }
        ctx.fillStyle = `rgb(${c[0]},${c[1]},${c[2]})`;
        ctx.beginPath(); ctx.arc(x, y, R, 0, 6.2832); ctx.fill();
      }
      if (running) requestAnimationFrame(frame);
    }
    addEventListener('pointermove', e => {
      const r = cv.getBoundingClientRect();
      const x = e.clientX - r.left, y = e.clientY - r.top, now = performance.now();
      const dt = Math.max(1, now - m.lt);
      const vx = (x - m.lx) / dt * 1000, vy = (y - m.ly) / dt * 1000;
      const speed = Math.min(5000, Math.hypot(vx, vy));
      m.lx = x; m.ly = y; m.lt = now;
      if (y < 0 || y > H) { m.x = m.y = -1e4; return; }
      m.x = x; m.y = y;
      if (speed > SPEED) for (const d of dots) {
        const dist = Math.hypot(d.x - x, d.y - y);
        if (dist < PROX && d.t0 < 0) {
          const k = Math.min(1, speed / 5000);
          kick(d, (d.x - x) * 0.12 + vx * 0.006 * k, (d.y - y) * 0.12 + vy * 0.006 * k);
        }
      }
    }, { passive: true });
    cv.parentElement.addEventListener('click', e => {
      const r = cv.getBoundingClientRect(), cx = e.clientX - r.left, cy = e.clientY - r.top;
      for (const d of dots) {
        const dist = Math.hypot(d.x - cx, d.y - cy);
        if (dist < SHOCK) { const f = Math.max(0, 1 - dist / SHOCK); kick(d, (d.x - cx) * SHOCK_K * f * 0.06, (d.y - cy) * SHOCK_K * f * 0.06); }
      }
    });
    build();
    new ResizeObserver(build).observe(cv);
    new IntersectionObserver(es => {
      const vis = es[0].isIntersecting;
      if (vis && !running) { running = true; requestAnimationFrame(frame); }
      else if (!vis) running = false;
    }).observe(cv);
  }
})();
