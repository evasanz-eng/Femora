(function () {
  'use strict';

  var ALIAS_RE = /^[A-Za-z0-9_-]+$/;
  var PASOS = [
    ['M1', 'DICOM a NIfTI'], ['M2', 'Triaje de la secuencia'], ['M3', 'Segmentación (MuscleMap)'],
    ['M4', 'Porcentajes por músculo'], ['M5', 'Grados (Perry 2023)'], ['M6', 'Entrada del árbol'],
    ['M7', 'Ranking'], ['M8', 'Informe']
  ];
  var ICO = { ok: '✔', dud: '▲', sd: '○', err: '✖' };
  var VISTAS = ['inicio', 'progreso', 'resultado', 'historial'];
  var INCOHERENTE = 'El código de salida y el estado del informe no coinciden. Se trata como error.';
  var BASE = '../../pipeline_completa/ejemplos/';
  var EJEMPLOS = { sma_blocs: 0, dmd_tirm_cames: 20 };

  var carpeta = null, dseg = null, D = null, hist = [];
  var sondeo = null, vacias = 0, clave = '';
  var api = null, resolverApi;
  var apiLista = new Promise(function (res) { resolverApi = res; });

  function $(id) { return document.getElementById(id); }

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c];
    });
  }

  function li(s) { return '<li>' + esc(s) + '</li>'; }

  function claseEstado(e) {
    return e === 'ok' ? 'ok' : e.indexOf('sin datos') >= 0 ? 'sd' : e.indexOf('error') >= 0 ? 'err' : 'dud';
  }

  function ins(c, t) {
    return '<span class="ins ' + c + '"><span aria-hidden="true">' + ICO[c] + '</span>' + esc(t) + '</span>';
  }

  function coherente(c, est) {
    if (c == null) return true;
    if (c === 0) return est === 'ok';
    if (c === 10) return est.indexOf('dudoso') === 0 && est.indexOf('sin datos') < 0;
    if (c === 20) return est.indexOf('sin datos') >= 0;
    return true;
  }

  // ---------- comunicación con la API (pywebview o stub de navegador)

  function usarApi(a) {
    if (api) return;
    api = a;
    resolverApi(a);
  }

  function llamar(nombre) {
    var args = [].slice.call(arguments, 1);
    return apiLista.then(function (a) { return a[nombre].apply(a, args); })
      .then(function (r) { return r || {}; }, function (err) {
        return { error: (err && err.message) || 'Error de comunicación con la app.' };
      });
  }

  function leerEjemplo(ruta) {
    var msg = 'Abre la app con pywebview para leer los ejemplos.';
    return fetch(BASE + ruta).then(function (r) {
      if (!r.ok) throw new Error(msg);
      return r.json();
    }, function () { throw new Error(msg); });
  }

  window.MIOSCAN_STUB = {
    elegir_carpeta: function () { return Promise.resolve({ error: 'Abre la app con pywebview para elegir una carpeta.' }); },
    elegir_dseg: function () { return Promise.resolve({ error: 'Abre la app con pywebview para elegir una segmentación.' }); },
    analizar: function () { return Promise.resolve({ error: 'Abre la app con pywebview para analizar una serie.' }); },
    estado: function () { return Promise.resolve({ en_curso: false, pasos: [], codigo: null, salida: null, stderr: '' }); },
    cargar: function (salida) {
      var dir = EJEMPLOS.hasOwnProperty(salida) ? salida : 'sma_blocs';
      return Promise.all(['informe.json', 'ranking.json', 'grados.json'].map(function (f) {
        return leerEjemplo(dir + '/' + f);
      })).then(function (v) {
        return { informe: v[0], ranking: v[1], grados: v[2], codigo: EJEMPLOS[dir], overlay: BASE + dir + '/overlay.png' };
      });
    },
    exportar: function () { return Promise.resolve({ error: 'Abre la app con pywebview para exportar.' }); },
    historial: function () {
      var claves = Object.keys(EJEMPLOS);
      return Promise.all(claves.map(function (k) { return leerEjemplo(k + '/informe.json'); })).then(function (v) {
        return v.map(function (inf, i) {
          return { alias: inf.alias, estado_global: inf.estado_global, codigo: EJEMPLOS[claves[i]], salida: claves[i] };
        });
      }, function () { return []; });
    }
  };

  if (window.pywebview && window.pywebview.api) usarApi(window.pywebview.api);
  window.addEventListener('pywebviewready', function () { usarApi(window.pywebview.api); });
  setTimeout(function () {
    if (api || window.pywebview) return;
    usarApi(window.MIOSCAN_STUB);
    leerEjemplo('sma_blocs/informe.json').then(function () {
      mostrarModo('Modo navegador, sin pywebview: solo se pueden ver los ejemplos. Para analizar series, abre la app con pywebview.');
    }, function () {
      mostrarModo('Abre la app con pywebview. En el navegador no se pueden leer los ejemplos.');
    });
  }, 1000);

  function mostrarModo(t) {
    $('modo').textContent = t;
    $('modo').hidden = false;
  }

  // ---------- vistas y banda de error

  function banda(texto) {
    $('banda').hidden = !texto;
    $('banda-t').textContent = texto || '';
  }

  function ver(v) {
    VISTAS.forEach(function (x) {
      $('v-' + x).hidden = x !== v;
      var t = $('t-' + x);
      t.setAttribute('aria-selected', x === v ? 'true' : 'false');
      t.tabIndex = x === v ? 0 : -1;
    });
    $('aviso-pie').hidden = !(v === 'resultado' && D);
  }

  function irA(v) {
    ver(v);
    $('v-' + v).focus({ preventScroll: true });
    window.scrollTo(0, 0);
  }

  $('tabs').addEventListener('click', function (e) {
    var b = e.target.closest('[data-vista]');
    if (!b) return;
    banda('');
    if (b.dataset.vista === 'historial') cargarHistorial();
    ver(b.dataset.vista);
  });

  $('tabs').addEventListener('keydown', function (e) {
    var ts = [].slice.call(document.querySelectorAll('#tabs [role=tab]'));
    var i = ts.indexOf(document.activeElement);
    if (i < 0) return;
    var n = -1;
    if (e.key === 'ArrowRight') n = (i + 1) % ts.length;
    else if (e.key === 'ArrowLeft') n = (i + ts.length - 1) % ts.length;
    else if (e.key === 'Home') n = 0;
    else if (e.key === 'End') n = ts.length - 1;
    if (n < 0) return;
    e.preventDefault();
    ts[n].focus();
    ts[n].click();
  });

  // ---------- inicio

  function validarAlias(obligatorio) {
    var v = $('alias').value, msg = '';
    if (!v) {
      if (obligatorio) msg = 'Escribe un alias para la serie.';
    } else if (!ALIAS_RE.test(v)) {
      msg = 'Alias no válido: usa solo letras sin acentos, números, _ y -.';
    }
    $('alias-err').innerHTML = msg ? '<span aria-hidden="true">✖</span> ' + esc(msg) : '';
    $('alias').setAttribute('aria-invalid', msg ? 'true' : 'false');
    return msg;
  }

  function pintaDseg() {
    $('dseg').value = dseg || '';
    $('b-quitar-dseg').hidden = !dseg;
  }

  async function elegirCarpeta() {
    banda('');
    var r = await llamar('elegir_carpeta');
    if (r.error) return banda(r.error);
    if (r.ruta) {
      carpeta = r.ruta;
      $('carpeta').value = carpeta;
    }
  }

  async function elegirDseg() {
    banda('');
    var r = await llamar('elegir_dseg');
    if (r.error) return banda(r.error);
    if (r.ruta) {
      dseg = r.ruta;
      pintaDseg();
    }
  }

  function quitarDseg() {
    dseg = null;
    pintaDseg();
    $('b-dseg').focus();
  }

  async function analizarSerie() {
    banda('');
    var msg = validarAlias(true);
    if (msg) {
      $('alias').focus();
      return;
    }
    if (!carpeta) return banda('Elige una carpeta DICOM antes de analizar.');
    var alias = $('alias').value;
    var r = await llamar('analizar', carpeta, alias, dseg);
    if (r.error) return banda(r.error);
    iniciarProgreso(alias);
  }

  $('b-carpeta').addEventListener('click', elegirCarpeta);
  $('b-dseg').addEventListener('click', elegirDseg);
  $('b-quitar-dseg').addEventListener('click', quitarDseg);
  $('form').addEventListener('submit', function (e) { e.preventDefault(); analizarSerie(); });
  $('alias').addEventListener('input', function () { validarAlias(false); });

  // ---------- progreso

  function iniciarProgreso(alias) {
    clearTimeout(sondeo);
    vacias = 0;
    clave = '';
    $('prog-alias').textContent = alias;
    $('prog-vacio').hidden = true;
    $('prog-cuerpo').hidden = false;
    irA('progreso');
    sondear();
  }

  function programar() {
    sondeo = setTimeout(sondear, 500);
  }

  async function sondear() {
    var e = await llamar('estado');
    if (e.error) return banda(e.error);
    if (e.en_curso) {
      pintaPasos(e);
      return programar();
    }
    // Tras lanzar el análisis, el estado puede tardar un momento en reflejarlo.
    if (e.codigo == null && ++vacias < 10) return programar();
    pintaPasos(e);
    return terminar(e);
  }

  function pintaPasos(e) {
    var hechos = {}, n = 0, sig = -1, i, m;
    (e.pasos || []).forEach(function (p) {
      m = /^m(\d)/.exec(p.paso || '');
      if (m) hechos[Number(m[1]) - 1] = Number(p.segundos);
    });
    n = Object.keys(hechos).length;
    if (e.en_curso) {
      for (i = 0; i < PASOS.length; i++) {
        if (!(i in hechos)) { sig = i; break; }
      }
    }
    var k = JSON.stringify([hechos, sig, e.codigo]);
    if (k === clave) return;
    clave = k;

    $('pasos').innerHTML = PASOS.map(function (p, j) {
      var hecho = j in hechos, enCurso = j === sig;
      var est = hecho ? 'ok' : enCurso ? 'dud' : 'sd';
      var ic = hecho ? '✔' : enCurso ? '◐' : '○';
      var et = hecho ? 'Hecho' : enCurso ? 'En curso' : 'Pendiente';
      var tiempo = hecho ? hechos[j].toFixed(1) + ' s' : '';
      return '<li><span class="ico ' + est + '" aria-hidden="true">' + ic + '</span><span class="m">' + p[0] +
        '</span><span>' + esc(p[1]) + '</span><span class="t">' + esc(tiempo) +
        ' <span class="ins ' + est + '"><span aria-hidden="true">' + ic + '</span>' + et + '</span></span></li>';
    }).join('');

    $('prog-resumen').textContent = n + ' de ' + PASOS.length + ' pasos terminados.' +
      (sig >= 0 ? ' En curso: ' + PASOS[sig][1] + '.' : '');
    $('barra').setAttribute('aria-valuenow', String(n));
    $('barra-i').style.width = (n / PASOS.length * 100) + '%';
  }

  async function terminar(e) {
    var c = e.codigo;
    if (c === 2) {
      irA('inicio');
      return banda(e.stderr || 'La entrada no es válida (código 2).');
    }
    if (c === 0 || c === 10 || c === 20) return abrirResultado(e.salida);
    // Código 1 u otro: error. Si hay salida, se carga el informe de error.
    var msg = e.stderr || 'Fallo inesperado (código 1).';
    if (e.salida) {
      var r = await llamar('cargar', e.salida);
      if (!r.error && r.informe) {
        mostrar(r);
        irA('resultado');
        return banda(msg);
      }
    }
    ver('progreso');
    banda(msg);
  }

  // ---------- resultado

  async function abrirResultado(salida) {
    var r = await llamar('cargar', salida);
    if (r.error) return banda(r.error);
    var ok = mostrar(r);
    irA('resultado');
    if (!ok) banda(INCOHERENTE);
  }

  function mostrar(r) {
    var inf = r.informe || {};
    var gr = (r.grados && r.grados.musculos) || inf.grados || [];
    D = Object.assign({}, inf, {
      codigo: r.codigo == null ? null : r.codigo,
      ranking: r.ranking || inf.ranking || null,
      grados: gr,
      overlay: r.overlay || null,
      figura: r.figura || null,
      salida: r.salida || null
    });
    $('exp-nota').textContent = EXP_NOTA;
    pintaTodo();
    $('res-vacio').hidden = true;
    $('res').hidden = false;
    return coherente(D.codigo, D.estado_global || '');
  }

  var DEF_CONFIANZA = 'Índice de fiabilidad de la medición o de la conclusión, no probabilidad de enfermedad. No calibrado. ' +
    'Va de 0 a 100 con techo en 90; se calcula con factores comprobables del informe (estado de la serie, separación grasa–músculo, ' +
    'tamaño de los músculos, margen a los umbrales, estabilidad ±10 %). Ver la sección Confianza del informe.';

  function htmlConfianza() {
    var c = D.confianza;
    if (!c) return '';
    function una(et, x) {
      var txt = !x || x.valor == null ? 'sin índice' : x.valor.toFixed(1) + ' / 100 (' + esc(x.nivel) + ')';
      return '<span class="conf conf-' + esc((x && x.nivel) || 'ninguna') + '" title="' + esc(DEF_CONFIANZA) + '">' + et + ': <b>' + txt + '</b></span>';
    }
    var k = c.conclusion;
    return '<div class="confianza">' + una('Fiabilidad de la medición', c.medicion && c.medicion.serie) +
      (k && k.valor != null ? ' · ' + una('Fiabilidad de la conclusión (nivel 1)', k) : '') +
      '<div class="nota">Índice de fiabilidad de la medición o de la conclusión, no probabilidad de enfermedad. No calibrado.</div></div>';
  }

  function pintaEstado() {
    var c = claseEstado(D.estado_global || ''), cod = D.codigo == null ? '—' : D.codigo;
    $('estado').innerHTML = '<div class="estado e-' + c + '" role="status"><div class="ico" aria-hidden="true">' + ICO[c] + '</div>' +
      '<div><h1>Estado global: ' + esc(D.estado_global) + '</h1><div class="serie">Serie: ' + esc(D.alias) + '</div>' + htmlConfianza() +
      '<ul>' + (D.motivos_global || []).map(li).join('') + '</ul></div>' +
      '<div class="cod">Código de salida de la CLI: <b>' + esc(cod) + '</b></div></div>';
  }

  function pintaAviso() {
    $('aviso').textContent = (D.avisos_obligatorios || []).join(' ');
  }

  function pintaCalidad() {
    var q = D.serie_qc || {}, t = D.triaje || {};
    var c = claseEstado(q.estado === 'fiable' ? 'ok' : q.estado === 'sin_datos' ? 'sin datos' : 'dudoso');
    var rows = [
      ['Estado de la serie', ins(c, q.estado || '—')],
      ['Secuencia detectada', esc(t.secuencia || '—')],
      ['Grasa suprimida', t.grasa_suprimida ? 'Sí (' + esc((t.grasa_suprimida_por || []).join(' y ')) + ')' : 'No'],
      ['Músculos evaluables', esc(q.n_musculos_evaluables)],
      ['Referencia músculo / grasa', esc(q.ref_musculo) + ' / ' + esc(q.ref_grasa)],
      ['Separación', esc(q.separacion)],
      ['Regiones aceptadas', esc((q.regiones_aceptadas || []).join(', ') || 'ninguna')],
      ['Regiones rechazadas', (q.regiones_rechazadas || []).length
        ? q.regiones_rechazadas.map(function (r) { return esc(r.region) + ' (' + esc(r.motivo) + ')'; }).join('; ')
        : 'ninguna'],
      ['Segmentación', D.dseg_reutilizado ? 'reutilizada' : 'calculada en esta ejecución']
    ];
    var h = '<dl>' + rows.map(function (r) { return '<dt>' + r[0] + '</dt><dd>' + r[1] + '</dd>'; }).join('') + '</dl>';
    var mo = (q.motivos || []).concat(t.motivos || []);
    if (mo.length) h += '<p class="nota">Motivos: ' + mo.map(function (m) { return esc(m); }).join(' · ') + '</p>';
    $('calidad').innerHTML = h;
  }

  function ladoTxt(lado) {
    return (lado === 'izquierda' ? 'L' : 'R') + '*';
  }

  function pintaSens() {
    var sr = D.ranking && D.ranking.sensibilidad_ranking;
    if (!sr) {
      $('sens').innerHTML = '<p class="muted">Sin datos de sensibilidad en esta salida.</p>';
      return;
    }
    var m = [], p = [];
    D.grados.forEach(function (g) {
      if (g.grado_provisional == null) return;
      var nombre = (g.sigla || g.codigo) + ' ' + ladoTxt(g.lado);
      if (g.grado_menos10 !== g.grado_provisional) m.push(nombre);
      if (g.grado_mas10 !== g.grado_provisional) p.push(nombre);
    });
    function niv(x) {
      x = x || {};
      return (x.nivel1 || []).length ? 'nivel 1 = ' + esc(x.nivel1.join(', ')) : 'nivel 1 vacío';
    }
    function ig(x) {
      return x && x.igual_que_base
        ? '<span class="ins ok"><span aria-hidden="true">✔</span>igual que el base</span>'
        : '<span class="ins dud"><span aria-hidden="true">▲</span>cambia respecto al base</span>';
    }
    function grados(lista) {
      return lista.length ? lista.length + ' músculo(s) cambian de grado: ' + esc(lista.join(', ')) : 'ningún cambio de grado';
    }
    $('sens').innerHTML = '<dl><dt>Umbrales −10 %</dt><dd>' + grados(m) + '<br>Ranking: ' + niv(sr.menos10) + ' ' + ig(sr.menos10) + '</dd>' +
      '<dt>Umbrales +10 %</dt><dd>' + grados(p) + '<br>Ranking: ' + niv(sr.mas10) + ' ' + ig(sr.mas10) + '</dd></dl>';
  }

  function pintaFigura() {
    var f = $('figura'), n = $('figura-nota');
    if (D.figura) {
      f.src = D.figura;
      f.alt = 'Figura de informe de la serie ' + (D.alias || '') + ': músculos resaltados por grado provisional, con tramas en los dudosos.';
      f.hidden = false;
      n.textContent = 'Cortes representativos con los músculos resaltados por grado provisional (escala no calibrada). Las tramas marcan los valores dudosos.';
    } else {
      f.removeAttribute('src');
      f.alt = '';
      f.hidden = true;
      n.textContent = 'No hay figura para el médico en esta salida.';
    }
  }

  function pintaOverlay() {
    var o = $('overlay'), n = $('overlay-nota');
    if (D.overlay) {
      o.src = D.overlay;
      o.alt = 'Segmentación superpuesta en tres cortes de la serie ' + (D.alias || '');
      o.hidden = false;
      n.textContent = 'Tres cortes con la máscara superpuesta. Sirve para comprobar a ojo que cada músculo cae donde toca.';
    } else {
      o.removeAttribute('src');
      o.alt = '';
      o.hidden = true;
      n.textContent = 'No hay imagen de control en esta salida.';
    }
  }

  function filas() {
    var pm = {};
    (D.porcentajes || []).forEach(function (p) { pm[p.codigo_musclemap] = p; });
    return D.grados.map(function (g) {
      var p = pm[String(g.codigo)] || {};
      return { g: g, nombre: p.musculo || '', lado: p.lado || (g.lado === 'izquierda' ? 'L' : 'R') };
    });
  }

  function pintaRegiones() {
    var s = $('f-reg'), v = s.value, rs = {};
    filas().forEach(function (f) { rs[f.g.region] = 1; });
    s.innerHTML = '<option value="">Todas</option>' + Object.keys(rs).map(function (r) { return '<option>' + esc(r) + '</option>'; }).join('');
    s.value = rs[v] ? v : '';
  }

  function pintaTabla() {
    var fr = $('f-reg').value, fe = $('f-est').value, fg = $('f-gra').value, fl = $('f-lad').value;
    var ft = $('f-txt').value.trim().toLowerCase();
    var todas = filas(), n = 0, h = '';
    todas.forEach(function (f) {
      var g = f.g;
      if (fr && g.region !== fr) return;
      if (fe && g.estado !== fe) return;
      if (fg !== '' && String(g.grado_provisional) !== fg) return;
      if (fl && f.lado !== fl) return;
      if (ft && (f.nombre + ' ' + (g.sigla || '')).toLowerCase().indexOf(ft) < 0) return;
      n++;
      var c = g.estado === 'evaluable' ? 'ok' : g.estado === 'dudoso' ? 'dud' : 'sd';
      var et = g.estado === 'evaluable' ? 'Evaluable' : g.estado === 'dudoso' ? 'Dudoso' : 'No evaluable';
      var mot = g.estado === 'no_evaluable' && g.motivo ? ' <span class="muted">(' + esc(g.motivo) + ')</span>' : '';
      h += '<tr><td class="sigla">' + esc(g.sigla || '—') + '</td><td>' + esc(f.nombre) + '</td><td>' + esc(f.lado) +
        '</td><td>' + esc(g.region) + '</td><td class="n">' + (g.valor_pct == null ? '—' : Number(g.valor_pct).toFixed(2)) +
        '</td><td>' + (g.grado_provisional == null ? '—' : '<span class="grado">' + esc(g.grado_provisional) + '</span>') +
        '</td><td>' + ins(c, et) + mot + '</td></tr>';
    });
    $('tbody').innerHTML = h || '<tr><td colspan="7" class="muted">Ningún músculo cumple los filtros.</td></tr>';
    $('f-cuenta').textContent = n + ' de ' + todas.length + ' músculos';
  }

  function reglas(ids, rk) {
    if (!ids || !ids.length) return 'ninguno';
    var f = rk.fuentes_por_regla || {};
    return ids.map(function (i) {
      return esc(i) + ' <span class="muted">(fuente: ' + esc((f[i] || ['—']).join('/')) + ')</span>';
    }).join(', ');
  }

  function pintaCandidata(c, rk) {
    var fuente = (rk.fuente_por_candidata || {})[c.enfermedad] || '—';
    return '<article class="cand"><p><b>' + esc(c.enfermedad) + '</b>' +
      (c.subtipo ? ' <span class="muted">[' + esc(c.subtipo) + ']</span>' : '') +
      ' · fuente: <b>' + esc(fuente) + '</b></p>' +
      '<p>' + esc(c.valoracion || '—') + '</p>' +
      '<dl><dt>A favor</dt><dd>' + reglas(c.a_favor, rk) + '</dd>' +
      '<dt>En contra</dt><dd>' + reglas(c.en_contra, rk) + '</dd>' +
      (c.no_evaluables && c.no_evaluables.length ? '<dt>No evaluables</dt><dd>' + reglas(c.no_evaluables, rk) + '</dd>' : '') +
      '</dl></article>';
  }

  function pintaNivel(n, rk) {
    return '<section class="nivel"><h3>Nivel ' + esc(n.nivel) + (n.empate ? ' (empate)' : '') + '</h3>' +
      (n.candidatos || []).map(function (c) { return pintaCandidata(c, rk); }).join('') + '</section>';
  }

  function tags(lista, rk) {
    var fc = rk.fuente_por_candidata || {};
    return lista.length
      ? lista.map(function (c) { return '<span class="tag">' + esc(c) + ' · <b>' + esc(fc[c] || '') + '</b></span>'; }).join('')
      : 'Ninguna';
  }

  function pintaRanking() {
    var rk = D.ranking, r = rk && rk.resultado;
    if (!r) {
      $('ranking').innerHTML = '<div class="vacio">No hay ranking en esta salida.</div>';
      return;
    }
    var h = '<p style="margin:0 0 var(--e3)"><b>Conclusión:</b> ' + esc(r.conclusion) +
      '. Ordenación por concordancia con el patrón publicado.</p>';
    if (r.ranking && r.ranking.length) {
      h += r.ranking.map(function (n) { return pintaNivel(n, rk); }).join('');
    } else {
      h += '<div class="vacio">No hay candidatas ordenables con estos datos. No se muestra ningún nivel.</div>';
    }
    h += '<h3 style="margin-top:var(--e4)">Por qué</h3><ul class="lim">' + (rk.explicacion || []).map(li).join('') + '</ul>';
    if (r.avisos && r.avisos.length) h += '<p class="nota">Avisos del árbol: ' + r.avisos.map(function (a) { return esc(a); }).join(' ') + '</p>';
    h += '<h3 style="margin-top:var(--e4)">Incompatibles con los datos</h3><p style="margin:4px 0">' +
      ((r.incompatibles_con_los_datos || []).length ? esc(r.incompatibles_con_los_datos.join(', ')) : 'Ninguna') + '</p>';
    h += '<h3 style="margin-top:var(--e3)">No evaluables con estos datos y fuente de sus criterios</h3><div class="tags">' +
      tags(r.no_evaluables_con_estos_datos || [], rk) + '</div>';
    h += '<h3 style="margin-top:var(--e3)">Sin criterios suficientes en las fuentes</h3><div class="tags">' +
      tags(r.sin_criterios_suficientes || [], rk) + '</div>';
    h += '<p class="nota">Fuente: T2 = Tabla 2 de Quijano-Roy 2012 (revisada por pares). TC = resumen secundario del equipo.</p>';
    h += '<p class="nota">Reglas no aplicables porque los signos no se miden: ' + esc((rk.reglas_inaplicables_por_signos || []).join(', ')) + '.</p>';
    h += '<p class="nota">' + esc(r.descargo) + '</p>';
    $('ranking').innerHTML = h;
  }

  function pintaLim() {
    $('lim').innerHTML = (D.limitaciones || []).map(li).join('');
  }

  function pintaTodo() {
    pintaEstado();
    pintaAviso();
    pintaCalidad();
    pintaSens();
    pintaFigura();
    pintaOverlay();
    pintaRegiones();
    pintaTabla();
    pintaRanking();
    pintaLim();
  }

  ['f-reg', 'f-est', 'f-gra', 'f-lad'].forEach(function (i) { $(i).addEventListener('change', pintaTabla); });
  $('f-txt').addEventListener('input', pintaTabla);

  // ---------- exportar

  var EXP_NOTA = 'Genera un PDF y un ZIP (Markdown, JSON e imágenes) para pasar a una IA. ' +
    'Contienen datos del caso: guárdalos solo dentro del entorno autorizado.';

  $('b-exportar').addEventListener('click', async function () {
    var b = this;
    b.disabled = true;
    banda('');
    $('exp-nota').textContent = 'Exportando…';
    var r = await llamar('exportar', D.salida);
    b.disabled = false;
    $('exp-nota').textContent = r.rutas && r.rutas.length ? 'Guardado:\n' + r.rutas.join('\n') : EXP_NOTA;
    if (r.error) banda('No se pudo exportar. ' + r.error);
  });

  // ---------- historial

  function filaHist(h, i) {
    var est = h.estado_global
      ? ins(claseEstado(h.estado_global), h.estado_global)
      : '—';
    return '<tr data-i="' + i + '"><td class="sigla">' + esc(h.alias) + '</td><td>' + est +
      '</td><td class="n">' + esc(h.codigo == null ? '—' : h.codigo) +
      '</td><td class="n"><button class="btn" type="button">Abrir</button></td></tr>';
  }

  async function cargarHistorial() {
    var r = await llamar('historial');
    if (r.error) return banda(r.error);
    hist = Array.isArray(r) ? r : [];
    $('hist').innerHTML = hist.length
      ? hist.map(filaHist).join('')
      : '<tr><td colspan="4" class="muted">Todavía no hay análisis guardados.</td></tr>';
  }

  $('hist').addEventListener('click', function (e) {
    var tr = e.target.closest('tr[data-i]');
    if (!tr) return;
    abrirSalida(hist[Number(tr.dataset.i)]);
  });

  async function abrirSalida(h) {
    banda('');
    if (!h || !h.salida) return banda('Esta serie no tiene carpeta de salida.');
    await abrirResultado(h.salida);
  }

  // ---------- arranque

  ver('inicio');
})();
