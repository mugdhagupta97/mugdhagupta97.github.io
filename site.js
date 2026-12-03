(function () {
  // nav border on scroll + reading progress
  var nav = document.querySelector('.nav');
  var bar = document.querySelector('.progress span');
  var isCase = !!document.querySelector('.case-hero');
  function onScroll() {
    var y = window.scrollY;
    if (nav) nav.classList.toggle('scrolled', y > 8);
    if (bar && isCase) {
      var max = document.documentElement.scrollHeight - innerHeight;
      bar.style.transform = 'scaleX(' + (max > 0 ? y / max : 0) + ')';
    }
  }
  addEventListener('scroll', onScroll, { passive: true });
  onScroll();

  // active nav item
  var path = location.pathname;
  document.querySelectorAll('[data-nav]').forEach(function (a) {
    var key = a.getAttribute('data-nav');
    if ((key === 'about' && /about/.test(path)) || (key === 'work' && /\/work\//.test(path))) a.classList.add('active');
  });

  // reveal on scroll
  var els = document.querySelectorAll('.reveal');
  if ('IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); }
      });
    }, { rootMargin: '0px 0px -8% 0px' });
    els.forEach(function (el) { io.observe(el); });
  } else {
    els.forEach(function (el) { el.classList.add('in'); });
  }

  // lightbox
  var lb = document.querySelector('.lightbox');
  if (lb) {
    var lbImg = lb.querySelector('img');
    var last = null;
    function close() { lb.hidden = true; document.body.style.overflow = ''; if (last) last.focus(); }
    document.addEventListener('click', function (e) {
      var t = e.target.closest('img[data-zoom]');
      if (t && innerWidth > 640) {
        last = t; lbImg.src = t.currentSrc || t.src; lbImg.alt = t.alt;
        lb.hidden = false; document.body.style.overflow = 'hidden';
        lb.querySelector('.lb-close').focus();
      }
    });
    lb.addEventListener('click', close);
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && !lb.hidden) close(); });
  }

  // carousels
  document.querySelectorAll('[data-carousel]').forEach(function (c) {
    var track = c.querySelector('.carousel-track');
    var slides = track.children;
    var count = c.querySelector('[data-count]');
    function idx() {
      var mid = track.scrollLeft + track.clientWidth / 2, best = 0, d = 1e9;
      for (var i = 0; i < slides.length; i++) {
        var s = slides[i], m = s.offsetLeft + s.clientWidth / 2 - track.offsetLeft;
        if (Math.abs(m - mid) < d) { d = Math.abs(m - mid); best = i; }
      }
      return best;
    }
    function go(i) {
      i = Math.max(0, Math.min(slides.length - 1, i));
      var s = slides[i];
      track.scrollTo({ left: s.offsetLeft - track.offsetLeft - (track.clientWidth - s.clientWidth) / 2, behavior: 'smooth' });
    }
    function upd() { if (count) count.textContent = (idx() + 1) + ' / ' + slides.length; }
    c.querySelector('[data-prev]').addEventListener('click', function () { go(idx() - 1); });
    c.querySelector('[data-next]').addEventListener('click', function () { go(idx() + 1); });
    track.addEventListener('scroll', function () { clearTimeout(track._t); track._t = setTimeout(upd, 60); }, { passive: true });
    upd();
  });
})();
