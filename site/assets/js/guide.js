/* FOD Prevention Guide: reading progress, particle explorer, checklist, FAQ. Ported unchanged from the WordPress guide block. */

(function () {
  'use strict';

  function run(name, fn) {
    try { fn(); } catch (e) {
      if (window.console && console.warn) console.warn('[tck ' + name + ']', e);
    }
  }

  function init() {
    var root = document.querySelector('.tck-guide');
    if (!root) return;

    var reduce = window.matchMedia &&
      window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    /* ---------------------------------------------------------------
       1. reading progress + sticky section bar
       --------------------------------------------------------------- */
    run('progress', function () {
      var bar    = document.getElementById('tck-bar');
      var sticky = document.getElementById('tck-sticky');
      var nowEl  = document.getElementById('tck-now');
      var main   = document.getElementById('guide-start');
      var parts  = [].slice.call(root.querySelectorAll('section.tck-part[id]'));
      var links  = [].slice.call(root.querySelectorAll('.tck-toc a[href^="#s"]'));
      if (!main || !parts.length) return;

      var ticking = false;

      function onScroll() {
        var start = main.offsetTop;
        var total = main.offsetHeight - window.innerHeight;
        var done  = Math.min(Math.max(window.pageYOffset - start, 0), Math.max(total, 1));
        if (bar) bar.style.width = (total > 0 ? (done / total) * 100 : 0) + '%';

        var past = window.pageYOffset > start - 120;
        if (sticky) sticky.hidden = !past;

        var current = null;
        for (var i = 0; i < parts.length; i++) {
          if (parts[i].getBoundingClientRect().top <= 130) current = parts[i];
        }
        if (current && nowEl) {
          var head = current.querySelector('h3');
          if (head) nowEl.textContent = head.textContent;
        } else if (nowEl) {
          nowEl.textContent = 'The FOD Prevention Guide';
        }
        for (var j = 0; j < links.length; j++) {
          if (current && links[j].getAttribute('href') === '#' + current.id) {
            links[j].setAttribute('aria-current', 'true');
          } else {
            links[j].removeAttribute('aria-current');
          }
        }
        ticking = false;
      }

      window.addEventListener('scroll', function () {
        if (!ticking) { ticking = true; window.requestAnimationFrame(onScroll); }
      }, { passive: true });
      window.addEventListener('resize', onScroll, { passive: true });
      onScroll();
    });

    /* ---------------------------------------------------------------
       2. particle explorer
       --------------------------------------------------------------- */
    run('explorer', function () {
      var range  = document.getElementById('exp-range');
      var valEl  = document.getElementById('exp-val');
      var hairEl = document.getElementById('exp-hair');
      var filEl  = document.getElementById('exp-filter');
      var filmEl = document.getElementById('exp-film');
      var noteEl = document.getElementById('exp-note');
      if (!range || !valEl || !hairEl || !filEl || !filmEl || !noteEl) return;

      var MIN = 0.05, MAX = 70;
      var lmin = Math.log(MIN), lmax = Math.log(MAX);

      function fmt(v) {
        if (v < 1)  return v.toFixed(2).replace(/0$/, '');
        if (v < 10) return v.toFixed(1);
        return String(Math.round(v));
      }
      function set(el, cls, text) { el.className = cls; el.textContent = text; }

      function update() {
        var v = Math.exp(lmin + (range.value / 100) * (lmax - lmin));
        var s = fmt(v);
        valEl.textContent = s;
        range.setAttribute('aria-valuetext', s + ' microns');

        if (v >= 40) {
          set(hairEl, 'tck-ok', 'Just about visible if you know where to look. A human hair is about 70 µm.');
        } else {
          set(hairEl, 'tck-bad', 'Invisible to the naked eye. A human hair is about 70 µm.');
        }

        if (v >= 15) {
          set(filEl, 'tck-ok', 'Captured by a standard 15 µm oil filter in normal operation.');
        } else {
          set(filEl, 'tck-bad', 'Passes straight through a standard 15 µm oil filter.');
        }

        if (v > 0.5) {
          var times = Math.max(1, Math.round(v / 0.5));
          set(filmEl, 'tck-bad', 'Larger than the 0.05 to 0.5 µm oil film, by up to ' + times + ' times at its thickest.');
        } else if (v > 0.05) {
          set(filmEl, 'tck-bad', 'Comparable to the oil film, which is 0.05 to 0.5 µm. It can still bridge the gap.');
        } else {
          set(filmEl, 'tck-ok', 'Smaller than the thinnest part of the oil film.');
        }

        if (v >= 40) {
          noteEl.textContent = 'Caught by the filter, and in the size range people picture when they think of FOD.';
        } else if (v >= 15) {
          noteEl.textContent = 'Caught in normal operation. During a filter bypass event, particles up to about 40 µm pass instead, and this one would reach the bearing.';
        } else if (v > 0.5) {
          noteEl.textContent = 'This is the dangerous range. Too small for the filter, too big for the oil film. It reaches the bearing surface and indents it.';
        } else {
          noteEl.textContent = 'Below the size at which a particle can bridge the oil film. The concern here is the volume of fine debris, not a single particle.';
        }
      }

      range.addEventListener('input', update);
      range.addEventListener('change', update);
      update();
    });

    /* ---------------------------------------------------------------
       3. tickable checklist, remembered on this device
       --------------------------------------------------------------- */
    run('checklist', function () {
      var chk = document.getElementById('tck-chk');
      if (!chk) return;
      var boxes = [].slice.call(chk.querySelectorAll('input[type=checkbox]'));
      var count = document.getElementById('chk-count');
      var reset = document.getElementById('chk-reset');
      if (!boxes.length) return;
      var KEY = 'tck-fod-checklist';

      function save() {
        try {
          var on = [];
          for (var i = 0; i < boxes.length; i++) if (boxes[i].checked) on.push(boxes[i].id);
          window.localStorage.setItem(KEY, JSON.stringify(on));
        } catch (e) {}
      }
      function load() {
        try {
          var on = JSON.parse(window.localStorage.getItem(KEY) || '[]');
          for (var i = 0; i < boxes.length; i++) boxes[i].checked = on.indexOf(boxes[i].id) > -1;
        } catch (e) {}
      }
      function tally() {
        if (!count) return;
        var n = 0;
        for (var i = 0; i < boxes.length; i++) if (boxes[i].checked) n++;
        count.textContent = n + ' of ' + boxes.length + ' ticked';
      }

      load(); tally();
      for (var i = 0; i < boxes.length; i++) {
        boxes[i].addEventListener('change', function () { save(); tally(); });
      }
      if (reset) {
        reset.addEventListener('click', function () {
          for (var j = 0; j < boxes.length; j++) boxes[j].checked = false;
          save(); tally(); boxes[0].focus();
        });
      }
    });

    /* ---------------------------------------------------------------
       4. FAQ accordion
       --------------------------------------------------------------- */
    run('faq', function () {
      var items = [].slice.call(root.querySelectorAll('.tck-faq-item'));
      if (!items.length) return;
      for (var i = 0; i < items.length; i++) {
        (function (item) {
          var btn = item.querySelector('.tck-faq-q');
          if (!btn) return;
          btn.addEventListener('click', function () {
            var open = item.classList.contains('tck-open');
            item.classList.toggle('tck-open', !open);
            btn.setAttribute('aria-expanded', open ? 'false' : 'true');
          });
        })(items[i]);
      }
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
