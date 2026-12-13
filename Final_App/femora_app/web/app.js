(function () {
  'use strict';

  var I18N = window.MYO_I18N;
  var T = I18N.T;

  var ALIAS_RE = /^[A-Za-z0-9_-]+$/;
  var PASOS = ['M1', 'M2', 'M3', 'M4', 'M5', 'M6', 'M7', 'M8'];
  var ICO = { ok: '✔', dud: '▲', sd: '○', err: '✖' };
  var VISTAS = ['inicio', 'progreso', 'resultado', 'historial'];
  var BASE = '../../pipeline_completa/ejemplos/';
  var EJEMPLOS = { sma_blocs: 0, dmd_tirm_cames: 20 };

  var carpeta = null, dseg = null, D = null, hist = [], histCargado = false;
  var sondeo = null, vacias = 0, clave = '', ultimoEstado = null, modoClave = null;
  var sinExportar = true;
  var api = null, resolverApi;
  var apiLista = new Promise(function (res) { resolverApi = res; });

  function $(id) { return document.getElementById(id); }

  function esc(s) {
    return String(s == null ? '' : window.MYO_I18N.TP(String(s))).replace(/[&<>"]/g, function (c) {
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

  // ---------- idioma

  function aplicarEstaticos() {
    document.querySelectorAll('[data-i18n]').forEach(function (n) {
      n.textContent = T(n.getAttribute('data-i18n'));
    });
    document.querySelectorAll('[data-i18n-ph]').forEach(function (n) {
      n.setAttribute('placeholder', T(n.getAttribute('data-i18n-ph')));
    });
    document.querySelectorAll('[data-i18n-aria]').forEach(function (n) {
      n.setAttribute('aria-label', T(n.getAttribute('data-i18n-aria')));
    });
  }

  function aplicarIdioma(l) {
    I18N.fijarIdioma(l);
    document.documentElement.lang = I18N.idioma();
    $('idioma').value = I18N.idioma();
    aplicarEstaticos();
    if (modoClave) $('modo').textContent = T(modoClave);
    validarAlias(false);
    if (ultimoEstado) { clave = ''; pintaPasos(ultimoEstado); }
    if (histCargado) pintaHist();
    if (D) { pintaTodo(); }
    if (sinExportar) $('exp-nota').textContent = T('exp.nota');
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
        return { error: (err && err.message) || T('err.comunicacion') };
      });
  }

  function leerEjemplo(ruta) {
    return fetch(BASE + ruta).then(function (r) {
      if (!r.ok) throw new Error(T('stub.leer'));
      return r.json();
    }, function () { throw new Error(T('stub.leer')); });
  }

  window.FEMORA_STUB = {
    elegir_carpeta: function () { return Promise.resolve({ error: T('stub.carpeta') }); },
    elegir_dseg: function () { return Promise.resolve({ error: T('stub.dseg') }); },
    analizar: function () { return Promise.resolve({ error: T('stub.analizar') }); },
    estado: function () { return Promise.resolve({ en_curso: false, pasos: [], codigo: null, salida: null, stderr: '' }); },
    cargar: function (salida) {
      var dir = EJEMPLOS.hasOwnProperty(salida) ? salida : 'sma_blocs';
      return Promise.all(['informe.json', 'ranking.json', 'grados.json'].map(function (f) {
        return leerEjemplo(dir + '/' + f);
      })).then(function (v) {
        return { informe: v[0], ranking: v[1], grados: v[2], codigo: EJEMPLOS[dir], overlay: BASE + dir + '/overlay.png' };
      });
    },
    exportar: function () { return Promise.resolve({ error: T('stub.exportar') }); },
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
    usarApi(window.FEMORA_STUB);
    leerEjemplo('sma_blocs/informe.json').then(function () {
      mostrarModo('modo.stub');
    }, function () {
      mostrarModo('modo.sinapi');
    });
  }, 1000);

  function mostrarModo(clave) {
    modoClave = clave;
    $('modo').textContent = T(clave);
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

  $('idioma').addEventListener('change', function () { aplicarIdioma(this.value); });

  // ---------- inicio

  function validarAlias(obligatorio) {
    var v = $('alias').value, msg = '';
    if (!v) {
      if (obligatorio) msg = T('err.alias.vacio');
    } else if (!ALIAS_RE.test(v)) {
      msg = T('err.alias.invalido');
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
    if (!carpeta) return banda(T('err.carpeta'));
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
    ultimoEstado = e;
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
    var k = JSON.stringify([hechos, sig, e.codigo, I18N.idioma()]);
    if (k === clave) return;
    clave = k;

    $('pasos').innerHTML = PASOS.map(function (p, j) {
      var hecho = j in hechos, enCurso = j === sig;
      var est = hecho ? 'ok' : enCurso ? 'dud' : 'sd';
      var ic = hecho ? '✔' : enCurso ? '◐' : '○';
      var et = hecho ? T('paso.hecho') : enCurso ? T('paso.encurso') : T('paso.pendiente');
      var tiempo = hecho ? hechos[j].toFixed(1) + ' s' : '';
      return '<li><span class="ico ' + est + '" aria-hidden="true">' + ic + '</span><span class="m">' + p +
        '</span><span>' + esc(T('paso.' + p)) + '</span><span class="t">' + esc(tiempo) +
        ' <span class="ins ' + est + '"><span aria-hidden="true">' + ic + '</span>' + et + '</span></span></li>';
    }).join('');

    $('prog-resumen').textContent = T('prog.resumen', n, PASOS.length) +
      (sig >= 0 ? T('prog.encurso', T('paso.' + PASOS[sig])) : '');
    $('barra').setAttribute('aria-valuenow', String(n));
    $('barra-i').style.width = (n / PASOS.length * 100) + '%';
  }

  async function terminar(e) {
    var c = e.codigo;
    if (c === 2) {
      irA('inicio');
      return banda(e.stderr || T('err.entrada'));
    }
    if (c === 0 || c === 10 || c === 20) return abrirResultado(e.salida);
    // Código 1 u otro: error. Si hay salida, se carga el informe de error.
    var msg = e.stderr || T('err.fallo');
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
    if (!ok) banda(T('err.incoherente'));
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
    sinExportar = true;
    pintaTodo();
    $('res-vacio').hidden = true;
    $('res').hidden = false;
    return coherente(D.codigo, D.estado_global || '');
  }

  function htmlConfianza() {
    var c = D.confianza;
    if (!c) return '';
    function una(et, x) {
      var txt = !x || x.valor == null ? T('conf.sin') : x.valor.toFixed(1) + ' / 100 (' + esc(x.nivel) + ')';
      return '<span class="conf conf-' + esc((x && x.nivel) || 'ninguna') + '" title="' + esc(T('conf.def')) + '">' + et + ': <b>' + txt + '</b></span>';
    }
    var k = c.conclusion;
    return '<div class="confianza">' + una(T('conf.medicion'), c.medicion && c.medicion.serie) +
      (k && k.valor != null ? ' · ' + una(T('conf.conclusion'), k) : '') +
      '<div class="nota">' + esc(T('conf.nota')) + '</div></div>';
  }

  function pintaEstado() {
    var c = claseEstado(D.estado_global || ''), cod = D.codigo == null ? '—' : D.codigo;
    $('estado').innerHTML = '<div class="estado e-' + c + '" role="status"><div class="ico" aria-hidden="true">' + ICO[c] + '</div>' +
      '<div><h1>' + esc(T('est.global', I18N.estadoTxt(D.estado_global))) + '</h1><div class="serie">' + esc(T('est.serie', D.alias)) + '</div>' + htmlConfianza() +
      '<ul>' + (D.motivos_global || []).map(li).join('') + '</ul></div>' +
      '<div class="cod">' + esc(T('est.codigo')) + '<b>' + esc(cod) + '</b></div></div>';
  }

  function pintaAviso() {
    $('aviso').textContent = (D.avisos_obligatorios || []).map(window.MYO_I18N.TP).join(' ');
  }

  function pintaCalidad() {
    var q = D.serie_qc || {}, t = D.triaje || {};
    var c = claseEstado(q.estado === 'fiable' ? 'ok' : q.estado === 'sin_datos' ? 'sin datos' : 'dudoso');
    var rows = [
      [T('cal.estado'), ins(c, I18N.estadoTxt(q.estado || '—'))],
      [T('cal.secuencia'), esc(t.secuencia || '—')],
      [T('cal.grasa'), t.grasa_suprimida ? T('si') + ' (' + esc((t.grasa_suprimida_por || []).join(' y ')) + ')' : T('no')],
      [T('cal.evaluables'), esc(q.n_musculos_evaluables)],
      [T('cal.ref'), esc(q.ref_musculo) + ' / ' + esc(q.ref_grasa)],
      [T('cal.separacion'), esc(q.separacion)],
      [T('cal.aceptadas'), esc((q.regiones_aceptadas || []).join(', ') || T('ninguna').toLowerCase())],
      [T('cal.rechazadas'), (q.regiones_rechazadas || []).length
        ? q.regiones_rechazadas.map(function (r) { return esc(r.region) + ' (' + esc(r.motivo) + ')'; }).join('; ')
        : T('ninguna').toLowerCase()],
      [T('cal.segmentacion'), D.dseg_reutilizado ? T('cal.reutilizada') : T('cal.calculada')]
    ];
    var h = '<dl>' + rows.map(function (r) { return '<dt>' + r[0] + '</dt><dd>' + r[1] + '</dd>'; }).join('') + '</dl>';
    var mo = (q.motivos || []).concat(t.motivos || []);
    if (mo.length) h += '<p class="nota">' + esc(T('cal.motivos')) + mo.map(function (m) { return esc(m); }).join(' · ') + '</p>';
    $('calidad').innerHTML = h;
  }

  function ladoTxt(lado) {
    return (lado === 'izquierda' ? 'L' : 'R') + '*';
  }

  function pintaSens() {
    var sr = D.ranking && D.ranking.sensibilidad_ranking;
    if (!sr) {
      $('sens').innerHTML = '<p class="muted">' + esc(T('sens.sin')) + '</p>';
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
      return (x.nivel1 || []).length ? esc(T('sens.nivel1', x.nivel1.join(', '))) : esc(T('sens.nivel1vacio'));
    }
    function ig(x) {
      return x && x.igual_que_base
        ? '<span class="ins ok"><span aria-hidden="true">✔</span>' + esc(T('sens.igual')) + '</span>'
        : '<span class="ins dud"><span aria-hidden="true">▲</span>' + esc(T('sens.cambia')) + '</span>';
    }
    function grados(lista) {
      return lista.length ? esc(T('sens.cambian', lista.length, lista.join(', '))) : esc(T('sens.ninguno'));
    }
    $('sens').innerHTML = '<dl><dt>' + esc(T('sens.menos')) + '</dt><dd>' + grados(m) + '<br>' + esc(T('sens.ranking')) + ' ' + niv(sr.menos10) + ' ' + ig(sr.menos10) + '</dd>' +
      '<dt>' + esc(T('sens.mas')) + '</dt><dd>' + grados(p) + '<br>' + esc(T('sens.ranking')) + ' ' + niv(sr.mas10) + ' ' + ig(sr.mas10) + '</dd></dl>';
  }

  function pintaFigura() {
    var f = $('figura'), n = $('figura-nota');
    if (D.figura) {
      f.src = D.figura;
      f.alt = T('fig.alt', D.alias || '');
      f.hidden = false;
      n.textContent = T('fig.nota');
    } else {
      f.removeAttribute('src');
      f.alt = '';
      f.hidden = true;
      n.textContent = T('fig.none');
    }
  }

  function pintaOverlay() {
    var o = $('overlay'), n = $('overlay-nota');
    if (D.overlay) {
      o.src = D.overlay;
      o.alt = T('ov.alt', D.alias || '');
      o.hidden = false;
      n.textContent = T('ov.nota');
    } else {
      o.removeAttribute('src');
      o.alt = '';
      o.hidden = true;
      n.textContent = T('ov.none');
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
    s.innerHTML = '<option value="">' + esc(T('f.todas')) + '</option>' + Object.keys(rs).map(function (r) { return '<option>' + esc(r) + '</option>'; }).join('');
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
      var et = g.estado === 'evaluable' ? T('f.evaluable') : g.estado === 'dudoso' ? T('f.dudoso') : T('f.noeval');
      var mot = g.estado === 'no_evaluable' && g.motivo ? ' <span class="muted">(' + esc(g.motivo) + ')</span>' : '';
      h += '<tr><td class="sigla">' + esc(g.sigla || '—') + '</td><td>' + esc(f.nombre) + '</td><td>' + esc(f.lado) +
        '</td><td>' + esc(g.region) + '</td><td class="n">' + (g.valor_pct == null ? '—' : Number(g.valor_pct).toFixed(2)) +
        '</td><td>' + (g.grado_provisional == null ? '—' : '<span class="grado">' + esc(g.grado_provisional) + '</span>') +
        '</td><td>' + ins(c, et) + mot + '</td></tr>';
    });
    $('tbody').innerHTML = h || '<tr><td colspan="7" class="muted">' + esc(T('tabla.vacia')) + '</td></tr>';
    $('f-cuenta').textContent = T('tabla.cuenta', n, todas.length);
  }

  function reglas(ids, rk) {
    if (!ids || !ids.length) return T('ninguno');
    var f = rk.fuentes_por_regla || {};
    return ids.map(function (i) {
      return esc(i) + ' <span class="muted">(' + esc(T('rank.fuentepref')) + ' ' + esc((f[i] || ['—']).join('/')) + ')</span>';
    }).join(', ');
  }

  function pintaCandidata(c, rk) {
    var fuente = (rk.fuente_por_candidata || {})[c.enfermedad] || '—';
    return '<article class="cand"><p><b>' + esc(c.enfermedad) + '</b>' +
      (c.subtipo ? ' <span class="muted">[' + esc(c.subtipo) + ']</span>' : '') +
      ' · ' + esc(T('rank.fuentepref')) + ' <b>' + esc(fuente) + '</b></p>' +
      '<p>' + esc(c.valoracion || '—') + '</p>' +
      '<dl><dt>' + esc(T('rank.afavor')) + '</dt><dd>' + reglas(c.a_favor, rk) + '</dd>' +
      '<dt>' + esc(T('rank.encontra')) + '</dt><dd>' + reglas(c.en_contra, rk) + '</dd>' +
      (c.no_evaluables && c.no_evaluables.length ? '<dt>' + esc(T('rank.noevaluables')) + '</dt><dd>' + reglas(c.no_evaluables, rk) + '</dd>' : '') +
      '</dl></article>';
  }

  function pintaNivel(n, rk) {
    return '<section class="nivel"><h3>' + esc(T('rank.nivel', n.nivel)) + (n.empate ? ' ' + esc(T('rank.empate')) : '') + '</h3>' +
      (n.candidatos || []).map(function (c) { return pintaCandidata(c, rk); }).join('') + '</section>';
  }

  function tags(lista, rk) {
    var fc = rk.fuente_por_candidata || {};
    return lista.length
      ? lista.map(function (c) { return '<span class="tag">' + esc(c) + ' · <b>' + esc(fc[c] || '') + '</b></span>'; }).join('')
      : T('ninguna');
  }

  function pintaRanking() {
    var rk = D.ranking, r = rk && rk.resultado;
    if (!r) {
      $('ranking').innerHTML = '<div class="vacio">' + esc(T('rank.sin')) + '</div>';
      return;
    }
    var h = '<p style="margin:0 0 var(--e3)"><b>' + esc(T('rank.conclusion')) + ':</b> ' + esc(r.conclusion) +
      '. ' + esc(T('rank.orden')) + '</p>';
    if (r.ranking && r.ranking.length) {
      h += r.ranking.map(function (n) { return pintaNivel(n, rk); }).join('');
    } else {
      h += '<div class="vacio">' + esc(T('rank.sincand')) + '</div>';
    }
    h += '<h3 style="margin-top:var(--e4)">' + esc(T('rank.porque')) + '</h3><ul class="lim">' + (rk.explicacion || []).map(li).join('') + '</ul>';
    if (r.avisos && r.avisos.length) h += '<p class="nota">' + esc(T('rank.avisos')) + r.avisos.map(function (a) { return esc(a); }).join(' ') + '</p>';
    h += '<h3 style="margin-top:var(--e4)">' + esc(T('rank.incomp')) + '</h3><p style="margin:4px 0">' +
      ((r.incompatibles_con_los_datos || []).length ? esc(r.incompatibles_con_los_datos.join(', ')) : T('ninguna')) + '</p>';
    h += '<h3 style="margin-top:var(--e3)">' + esc(T('rank.noeval')) + '</h3><div class="tags">' +
      tags(r.no_evaluables_con_estos_datos || [], rk) + '</div>';
    h += '<h3 style="margin-top:var(--e3)">' + esc(T('rank.sincrit')) + '</h3><div class="tags">' +
      tags(r.sin_criterios_suficientes || [], rk) + '</div>';
    h += '<p class="nota">' + esc(T('rank.fuente')) + '</p>';
    h += '<p class="nota">' + esc(T('rank.inaplic')) + esc((rk.reglas_inaplicables_por_signos || []).join(', ')) + '.</p>';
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

  $('b-exportar').addEventListener('click', async function () {
    var b = this;
    b.disabled = true;
    banda('');
    $('exp-nota').textContent = T('exp.exportando');
    var r = await llamar('exportar', D.salida);
    b.disabled = false;
    sinExportar = false;
    $('exp-nota').textContent = r.rutas && r.rutas.length ? T('exp.guardado') + '\n' + r.rutas.join('\n') : T('exp.nota');
    if (r.error) banda(T('exp.error') + r.error);
  });

  // ---------- historial

  function filaHist(h, i) {
    var est = h.estado_global
      ? ins(claseEstado(h.estado_global), I18N.estadoTxt(h.estado_global))
      : '—';
    return '<tr data-i="' + i + '"><td class="sigla">' + esc(h.alias) + '</td><td>' + est +
      '</td><td class="n">' + esc(h.codigo == null ? '—' : h.codigo) +
      '</td><td class="n"><button class="btn" type="button">' + esc(T('hist.abrir')) + '</button></td></tr>';
  }

  function pintaHist() {
    $('hist').innerHTML = hist.length
      ? hist.map(filaHist).join('')
      : '<tr><td colspan="4" class="muted">' + esc(T('hist.vacio')) + '</td></tr>';
  }

  async function cargarHistorial() {
    var r = await llamar('historial');
    if (r.error) return banda(r.error);
    hist = Array.isArray(r) ? r : [];
    histCargado = true;
    pintaHist();
  }

  $('hist').addEventListener('click', function (e) {
    var tr = e.target.closest('tr[data-i]');
    if (!tr) return;
    abrirSalida(hist[Number(tr.dataset.i)]);
  });

  async function abrirSalida(h) {
    banda('');
    if (!h || !h.salida) return banda(T('hist.sinsalida'));
    await abrirResultado(h.salida);
  }

  // ---------- arranque

  aplicarIdioma('ca');
  ver('inicio');
})();
