/* NEXUS360 – látogatói mérés: szakaszmegtekintés, kattintások, GYIK (dataLayer → GTM) */
(function(){
  window.dataLayer = window.dataLayer || [];
  var page = location.pathname;
  function push(action, data){ var o = {event: 'n360_' + action, n360_page: page}; for (var k in data) o[k] = data[k]; window.dataLayer.push(o); }
  function label(s){ var h = s && s.querySelector('h1,h2'); return h ? h.textContent.trim().replace(/\s+/g,' ').slice(0,80) : ''; }
  function ready(fn){ if (document.readyState !== 'loading') fn(); else document.addEventListener('DOMContentLoaded', fn); }
  ready(function(){
    if (!('IntersectionObserver' in window)) return;
    var timers = new Map();
    var io = new IntersectionObserver(function(entries){
      entries.forEach(function(e){
        var s = e.target;
        if (e.isIntersecting && e.intersectionRatio >= 0.4) {
          if (!timers.has(s)) timers.set(s, setTimeout(function(){ io.unobserve(s); timers.delete(s); var l = label(s); if (l) push('szakasz_megtekintve', {n360_label: l}); }, 3000));
        } else if (timers.has(s)) { clearTimeout(timers.get(s)); timers.delete(s); }
      });
    }, {threshold: [0, 0.4]});
    document.querySelectorAll('#main-content .et_pb_section').forEach(function(s){ io.observe(s); });
  });
  document.addEventListener('click', function(e){
    var t = e.target.closest('.et_pb_toggle_title');
    if (t) { push('gyik_megnyitva', {n360_label: t.textContent.trim().slice(0,80)}); return; }
    var a = e.target.closest('a, button, .n360-calc-trigger');
    if (!a) return;
    var cls = (a.className && a.className.toString()) || '';
    var kind = /n360-calc/.test(cls) ? 'dijkalkulator' : (/et_pb_button|btn|wpcf7-submit/.test(cls) ? 'gomb' : 'link');
    var txt = (a.textContent || a.value || a.getAttribute('aria-label') || '').trim().replace(/\s+/g,' ').slice(0,60);
    var sec = a.closest('.et_pb_section');
    var zone = a.closest('.et-l--header') ? 'fejlec' : (a.closest('.et-l--footer') ? 'lablec' : 'tartalom');
    push('kattintas_' + kind, {n360_label: txt, n360_section: label(sec), n360_zone: zone});
  }, true);
})();
