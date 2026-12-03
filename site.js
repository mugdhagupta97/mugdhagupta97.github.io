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
    function go(k) {
      i = (k + slides.length) % slides.length;
      if (centred) {
        const s = slides[i];
        const x = s.offsetLeft + s.offsetWidth / 2 - root.clientWidth / 2;
        track.style.transform = `translateX(${-x}px)`;
      } else {
        track.style.transform = `translateX(${-i * 100}%)`;
      }
      slides.forEach((s, k) => s.classList.toggle('on', k === i));
      [...dots.children].forEach((d, k) => d.classList.toggle('on', k === i));
    }
    root.querySelector('.prev').addEventListener('click', () => go(i - 1));
    root.querySelector('.next').addEventListener('click', () => go(i + 1));
    let sx = null;
    track.addEventListener('touchstart', e => { sx = e.touches[0].clientX; }, { passive: true });
    track.addEventListener('touchend', e => {
      if (sx === null) return;
      const dx = e.changedTouches[0].clientX - sx;
      if (Math.abs(dx) > 40) go(i + (dx < 0 ? 1 : -1));
      sx = null;
    });
    addEventListener('resize', () => go(i));
    addEventListener('load', () => go(i));
    go(0);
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

  /* home: interactive dot grid (dots darken near the cursor, fast moves and clicks push them) */
  const cv = document.querySelector('.dotgrid');
  if (cv) {
    const ctx = cv.getContext('2d');
    const GAP = 20, R = 1.3, PROX = 130, SHOCK = 220;
    const base = [205, 205, 205], act = [0, 0, 0];
    let dots = [], W = 0, H = 0, dpr = 1, running = false;
    const m = { x: -1e4, y: -1e4, lx: 0, ly: 0, lt: 0 };
    function build() {
      const r = cv.getBoundingClientRect();
      dpr = Math.min(2, devicePixelRatio || 1);
      W = r.width; H = r.height;
      cv.width = W * dpr; cv.height = H * dpr;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      dots = [];
      const cols = Math.floor(W / GAP), rows = Math.floor(H / GAP);
      const ox = (W - (cols - 1) * GAP) / 2, oy = (H - (rows - 1) * GAP) / 2;
      for (let y = 0; y < rows; y++) for (let x = 0; x < cols; x++)
        dots.push({ x: ox + x * GAP, y: oy + y * GAP, dx: 0, dy: 0, vx: 0, vy: 0 });
    }
    function push(px, py, radius, strength) {
      if (reduce) return;
      for (const d of dots) {
        const ex = d.x - px, ey = d.y - py, dist = Math.hypot(ex, ey);
        if (dist < radius && dist > 0) {
          const f = (1 - dist / radius) * strength;
          d.vx += ex / dist * f; d.vy += ey / dist * f;
        }
      }
    }
    function frame() {
      ctx.clearRect(0, 0, W, H);
      for (const d of dots) {
        d.vx += -d.dx * 0.06; d.vy += -d.dy * 0.06;   // spring back home
        d.vx *= 0.82; d.vy *= 0.82;                    // damping
        d.dx += d.vx; d.dy += d.vy;
        const x = d.x + d.dx, y = d.y + d.dy;
        const dist = Math.hypot(x - m.x, y - m.y);
        let c = base;
        if (dist < PROX) {
          const t = 1 - dist / PROX;
          c = base.map((v, k) => Math.round(v + (act[k] - v) * t));
        }
        ctx.fillStyle = `rgb(${c[0]},${c[1]},${c[2]})`;
        ctx.beginPath(); ctx.arc(x, y, R, 0, 6.2832); ctx.fill();
      }
      if (running) requestAnimationFrame(frame);
    }
    const host = cv.parentElement;
    host.addEventListener('pointermove', e => {
      const r = cv.getBoundingClientRect();
      const x = e.clientX - r.left, y = e.clientY - r.top, now = performance.now();
      const dt = Math.max(1, now - m.lt);
      const speed = Math.hypot(x - m.lx, y - m.ly) / dt * 1000;
      if (speed > 900 && m.lt) push(x, y, PROX, Math.min(9, speed / 450));
      m.x = x; m.y = y; m.lx = x; m.ly = y; m.lt = now;
    });
    host.addEventListener('pointerleave', () => { m.x = m.y = -1e4; });
    host.addEventListener('click', e => {
      const r = cv.getBoundingClientRect();
      push(e.clientX - r.left, e.clientY - r.top, SHOCK, 7);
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
