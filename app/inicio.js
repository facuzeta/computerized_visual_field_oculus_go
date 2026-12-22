// Pantalla del sujeto: el examen se carga desde la Mac y acá solo se comienza.
(function () {
  var css = document.createElement('style');
  css.textContent = 'body.simple main > *:not(#inicio) { display: none !important; }' +
    '#inicio { text-align: center; padding: 40px 16px; } #inicio h1 { font-size: 2rem; margin: 0 0 12px; justify-content: center; } #inicio p { font-size: 1.25rem; margin: 10px 0; }' +
    '#iniComenzar { font-size: 2rem; font-weight: 700; padding: 28px 56px; margin: 26px 0; } #iniComenzar:disabled { opacity: .35; }' +
    '#iniManual { background: none; border: none; color: var(--dim); text-decoration: underline; font-size: .9rem; margin-top: 30px; }' +
    'body:not(.simple) #inicio > *:not(#iniManual) { display: none; } body:not(.simple) #inicio { padding: 0; }';
  document.head.appendChild(css);
  var box = document.createElement('section'); box.id = 'inicio';
  box.innerHTML = '<h1 id="iniTitulo"></h1><p id="iniDetalle"></p><button id="iniComenzar" class="primary" disabled>Comenzar el test</button><div id="iniAvisos"></div><button id="iniManual"></button>';
  document.querySelector('main').insertBefore(box, document.querySelector('main').firstChild);
  $('iniAvisos').appendChild($('err')); $('iniAvisos').appendChild($('syncState'));

  var cfg = null, conectado = false, terminado = false, usado = 0;
  var OJO = function (e) { return e === 'R' ? L('Ojo derecho', 'Right eye') : e === 'L' ? L('Ojo izquierdo', 'Left eye') : L('Los dos ojos', 'Both eyes'); };
  function idioma(l) {
    window.VF_LANG = l === 'en' ? 'en' : 'es'; window.VF_AUDIO_BASE = window.VF_LANG === 'es' ? 'es/' : ''; document.documentElement.lang = window.VF_LANG;
    syncResults();
  }
  function pintar() {
    var hay = cfg && cfg.v, otra = terminado && hay && cfg.v === usado;
    $('iniTitulo').textContent = otra ? L('Examen terminado', 'Test finished') : hay ? L('Todo listo', 'All set') : L('Esperando el examen', 'Waiting for the test');
    $('iniDetalle').textContent = otra ? L('Ya podés sacarte el visor.', 'You can take the headset off.') : hay ? cfg.person + ' · ' + OJO(cfg.eyes) : L('Se carga desde la computadora.', 'It is set up from the computer.');
    if (!conectado) $('iniDetalle').textContent = L('Sin conexión con la computadora.', 'Not connected to the computer.');
    $('iniComenzar').textContent = otra ? L('Repetir el test', 'Repeat the test') : L('Comenzar el test', 'Start the test');
    $('iniComenzar').disabled = !hay || !conectado || !navigator.xr;
    $('iniManual').textContent = document.body.classList.contains('simple') ? L('Modo manual (en inglés)', 'Manual mode') : L('Volver a la pantalla simple', 'Back to the simple screen');
  }
  function marcar(nombre, valor) { var el = document.querySelector('input[name=' + nombre + '][value="' + valor + '"]'); if (el) el.checked = true; }

  $('iniComenzar').onclick = function () {
    addPerson(cfg.person); fillPeople(cfg.person);
    ['eyes', 'pattern', 'size', 'strategy'].forEach(function (k) { marcar(k, cfg[k]); });
    ['practice', 'fixLarge', 'audio'].forEach(function (k) { $(k).checked = cfg[k]; });
    $('priorFromLast').checked = false; $('fixBinocular').checked = false;
    usado = cfg.v; terminado = false;
    $('go').onclick();   // mismo camino que el botón original, dentro del toque del usuario
  };
  var original = window.finishRun;
  window.finishRun = function (results, info, scroll) {
    original(results, info, false);
    terminado = results.length > 0 && results.every(function (r) { return r.complete; }) && results.length === cfg_ojos();
    if (!terminado) $('err').textContent = L('El examen se cortó antes de terminar. ', 'The test ended early. ') + $('err').textContent;
    pintar();
  };
  function cfg_ojos() { return radio('eyes') === 'auto' ? 2 : radio('eyes').split(',').length; }
  $('iniManual').onclick = function () { document.body.classList.toggle('simple'); pintar(); };

  function consultar() {
    fetch('config?v=' + (cfg && cfg.v || 0)).then(function (r) { if (!r.ok) throw new Error(); return r.json(); })
      .then(function (c) { var nuevo = !cfg || c.v !== cfg.v; cfg = c; conectado = true; if (nuevo) { idioma(c.lang); terminado = false; pintar(); return true; } pintar(); }, function () { conectado = false; pintar(); })
      .then(function (ya) { setTimeout(consultar, ya ? 50 : 2000); });   // si cambió, confirmar enseguida que ya lo tiene
  }
  document.body.classList.add('simple'); idioma('es'); pintar(); consultar();
})();
