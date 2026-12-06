/* Partitura PWA — frontend em JS puro (sem build). Fala com a API FastAPI. */
(function () {
  'use strict';

  var state = { token: localStorage.getItem('pt_token') || '', user: null, songId: null, scoreId: null };

  function $(id) { return document.getElementById(id); }
  function apiBase() { return ($('api-url').value || 'http://localhost:8000').replace(/\/$/, ''); }
  function headers(json) {
    var h = {};
    if (json) h['Content-Type'] = 'application/json';
    if (state.token) h['Authorization'] = 'Bearer ' + state.token;
    return h;
  }
  function mostrar(id) {
    ['tela-login', 'tela-biblioteca', 'tela-upload', 'tela-detalhe', 'tela-partitura', 'tela-admin'].forEach(function (t) {
      $(t).hidden = (t !== id);
    });
  }
  function erro(msg) { var el = $('login-erro'); el.textContent = msg; el.hidden = false; }

  var CANAIS = [
    { key: 'vocals', nome: 'Vocal' },
    { key: 'drums', nome: 'Bateria' },
    { key: 'bass', nome: 'Baixo' },
    { key: 'other', nome: 'Outros' }
  ];
  function nomeCanal(key) {
    var c = CANAIS.filter(function (x) { return x.key === key; })[0];
    return c ? c.nome : key;
  }

  // ---------- Auth ----------
  async function entrar() {
    var email = $('login-email').value.trim();
    var senha = $('login-senha').value;
    if (!email || !senha) { erro('Preencha e-mail e senha.'); return; }
    var r = await fetch(apiBase() + '/api/auth/login', {
      method: 'POST', headers: headers(true),
      body: JSON.stringify({ email: email, password: senha })
    });
    if (!r.ok) { erro('Login inválido. Verifique e-mail e senha.'); return; }
    var d = await r.json();
    state.token = d.access_token; localStorage.setItem('pt_token', d.access_token);
    await carregarUsuario(); await listarMusicas(); mostrar('tela-biblioteca');
  }

  async function criarConta() {
    var email = $('login-email').value.trim();
    var senha = $('login-senha').value;
    if (!email || senha.length < 6) { erro('Informe um e-mail e uma senha com 6+ caracteres.'); return; }
    var r = await fetch(apiBase() + '/api/auth/register', {
      method: 'POST', headers: headers(true),
      body: JSON.stringify({ email: email, password: senha })
    });
    if (!r.ok) { erro('Não consegui criar a conta (talvez o e-mail já exista).'); return; }
    await entrar();
  }

  async function carregarUsuario() {
    var r = await fetch(apiBase() + '/api/auth/me', { headers: headers(false) });
    if (!r.ok) { state.user = null; return; }
    state.user = await r.json();
    $('usuario-logado').textContent = state.user.email + (state.user.is_admin ? ' (admin)' : '');
    $('btn-sair').hidden = false;
    $('menu-admin').hidden = !state.user.is_admin;
    if (state.user.is_admin) carregarAdmin();
  }

  function sair() {
    state.token = ''; state.user = null; localStorage.removeItem('pt_token');
    $('btn-sair').hidden = true; $('usuario-logado').textContent = '';
    mostrar('tela-login');
  }

  // ---------- Biblioteca / upload ----------
  async function listarMusicas() {
    var r = await fetch(apiBase() + '/api/songs/', { headers: headers(false) });
    if (!r.ok) return;
    var lista = await r.json();
    var el = $('lista-musicas'); el.innerHTML = '';
    $('biblioteca-vazia').hidden = lista.length > 0;
    lista.forEach(function (m) {
      var div = document.createElement('div');
      div.className = 'item';
      div.innerHTML = '<h3></h3><p>Status: ' + m.status + ' · ' + (m.original_filename || '') + '</p>';
      div.querySelector('h3').textContent = m.title;
      var btn = document.createElement('button');
      btn.className = 'btn btn-pequeno'; btn.textContent = 'Abrir';
      btn.onclick = function () { abrirMusica(m.id); };
      div.appendChild(btn);
      el.appendChild(div);
    });
  }

  function prepararUpload() {
    var area = $('area-arrastar'); var input = $('input-arquivo');
    area.onclick = function () { input.click(); };
    area.addEventListener('dragover', function (e) { e.preventDefault(); area.classList.add('destaque'); });
    area.addEventListener('dragleave', function () { area.classList.remove('destaque'); });
    area.addEventListener('drop', function (e) {
      e.preventDefault(); area.classList.remove('destaque');
      if (e.dataTransfer.files.length) enviarArquivo(e.dataTransfer.files[0]);
    });
    input.onchange = function () { if (input.files.length) enviarArquivo(input.files[0]); };
  }

  async function enviarArquivo(file) {
    var ok = /\.(wav|mp3)$/i.test(file.name) || file.type.indexOf('audio') === 0;
    if (!ok) { $('upload-status').textContent = 'Envie um arquivo WAV ou MP3.'; return; }
    if (file.size > 50 * 1024 * 1024) { $('upload-status').textContent = 'Arquivo maior que 50 MB (limite da v1).'; return; }
    var form = new FormData();
    form.append('file', file);
    form.append('title', $('upload-titulo').value.trim() || file.name);
    $('upload-status').textContent = 'Enviando ' + file.name + '…';
    var prog = $('upload-progresso'); prog.hidden = false; prog.value = 30;
    var r = await fetch(apiBase() + '/api/songs/upload', {
      method: 'POST', headers: { Authorization: 'Bearer ' + state.token }, body: form
    });
    prog.value = 100;
    if (!r.ok) { $('upload-status').textContent = 'Falha no envio. Verifique o arquivo e tente de novo.'; return; }
    var d = await r.json();
    $('upload-status').textContent = 'Enviado! Separação em andamento — atualize a biblioteca em alguns minutos.';
    await listarMusicas();
    setTimeout(function () { abrirMusica(d.id); }, 800);
  }

  // ---------- Detalhe / canais ----------
  async function abrirMusica(id) {
    state.songId = id;
    var r = await fetch(apiBase() + '/api/songs/' + id, { headers: headers(false) });
    if (!r.ok) return;
    var m = await r.json();
    $('detalhe-titulo').textContent = m.title;
    $('detalhe-status').textContent = 'Status: ' + m.status + (m.status === 'processing' ? ' — separação em andamento, atualize em alguns minutos.' : '');
    var lista = $('lista-canais'); lista.innerHTML = '';
    CANAIS.forEach(function (c) {
      var stem = (m.stems || []).filter(function (s) { return s.kind === c.key; })[0];
      var div = document.createElement('div');
      div.className = 'item canal';
      var titulo = document.createElement('h3'); titulo.textContent = c.nome; div.appendChild(titulo);
      if (!stem) {
        var p = document.createElement('p'); p.textContent = 'Canal ainda não pronto.'; div.appendChild(p);
      } else {
        var audio = document.createElement('audio');
        audio.controls = true; audio.preload = 'metadata';
        audio.src = apiBase() + '/api/stems/' + stem.id + '/audio';
        div.appendChild(audio);
        var linha = document.createElement('div'); linha.className = 'linha';
        var btnPart = document.createElement('button');
        btnPart.className = 'btn btn-pequeno'; btnPart.textContent = 'Ver partitura';
        btnPart.onclick = function () { gerarPartitura(stem.id, c.nome); };
        var a = document.createElement('a');
        a.className = 'btn btn-pequeno'; a.textContent = 'Baixar WAV'; a.href = audio.src; a.download = '';
        linha.appendChild(btnPart); linha.appendChild(a); div.appendChild(linha);
      }
      lista.appendChild(div);
    });
    mostrar('tela-detalhe');
  }

  // ---------- Partitura ----------
  async function gerarPartitura(stemId, nome) {
    $('partitura-titulo').textContent = 'Partitura — ' + nome;
    $('partitura-info').textContent = 'Gerando a partitura… (a transcrição pode demorar um pouco)';
    $('partitura-view').innerHTML = '';
    mostrar('tela-partitura');
    var r = await fetch(apiBase() + '/api/stems/' + stemId + '/score', { method: 'POST', headers: headers(false) });
    if (!r.ok) { $('partitura-info').textContent = 'Não consegui gerar a partitura deste canal.'; return; }
    var score = await r.json();
    state.scoreId = score.id;
    $('partitura-info').textContent = 'Partitura gerada a partir do canal ' + nome + '. Revise as notas antes de usar.';
    var xml = await (await fetch(apiBase() + '/api/scores/' + score.id + '/musicxml', { headers: headers(false) })).text();
    renderizarPartitura(xml);
  }

  function renderizarPartitura(xmlText) {
    var view = $('partitura-view');
    view.innerHTML = '';
    try {
      var VF = window.VexFlow;
      if (!VF) throw new Error('VexFlow não carregou (precisa de internet para o CDN).');
      // v1: extrai notas (passo, oitava, duração) do MusicXML e desenha com VexFlow.
      var doc = new DOMParser().parseFromString(xmlText, 'text/xml');
      var notes = Array.prototype.map.call(doc.querySelectorAll('note'), function (n) {
        var pitch = n.querySelector('pitch');
        if (!pitch) return null;
        var step = pitch.querySelector('step').textContent.toLowerCase();
        var octave = pitch.querySelector('octave').textContent;
        var type = (n.querySelector('type') || {}).textContent || 'quarter';
        return { key: step + '/' + octave, dur: type === 'whole' ? 'w' : type === 'half' ? 'h' : type === 'eighth' ? '8' : 'q' };
      }).filter(Boolean).slice(0, 64);
      if (!notes.length) { view.textContent = 'Nenhuma nota detectada neste canal.'; return; }
      var div = document.createElement('div'); view.appendChild(div);
      var renderer = new VF.Renderer(div, VF.Renderer.Backends.SVG);
      renderer.resize(680, 160);
      var ctx = renderer.getContext();
      var stave = new VF.Stave(10, 10, 660);
      stave.addClef('treble').setContext(ctx).draw();
      var vfNotes = notes.map(function (n) {
        return new VF.StaveNote({ clef: 'treble', keys: [n.key], duration: n.dur });
      });
      VF.Formatter.FormatAndDraw(ctx, stave, vfNotes);
    } catch (e) {
      view.textContent = 'Não consegui desenhar a partitura aqui, mas você pode baixar o MusicXML/PDF abaixo. (' + e.message + ')';
    }
  }

  $('btn-baixar-musicxml').onclick = function () {
    if (state.scoreId) window.open(apiBase() + '/api/scores/' + state.scoreId + '/musicxml', '_blank');
  };
  $('btn-baixar-pdf').onclick = function () {
    if (state.scoreId) window.open(apiBase() + '/api/scores/' + state.scoreId + '/pdf', '_blank');
  };

  // ---------- Admin ----------
  async function carregarAdmin() {
    var r = await fetch(apiBase() + '/api/admin/users', { headers: headers(false) });
    if (r.ok) {
      var users = await r.json();
      var el = $('lista-usuarios'); el.innerHTML = '';
      users.forEach(function (u) {
        var d = document.createElement('div'); d.className = 'item';
        d.textContent = u.email + (u.is_admin ? ' (admin)' : '');
        el.appendChild(d);
      });
    }
    var r2 = await fetch(apiBase() + '/api/admin/songs', { headers: headers(false) });
    if (r2.ok) {
      var songs = await r2.json();
      var el2 = $('lista-admin-musicas'); el2.innerHTML = '';
      songs.forEach(function (m) {
        var d = document.createElement('div'); d.className = 'item';
        var h = document.createElement('h3'); h.textContent = m.title; d.appendChild(h);
        var btn = document.createElement('button');
        btn.className = 'btn btn-pequeno'; btn.textContent = 'Apagar';
        btn.onclick = async function () {
          if (!confirm('Apagar "' + m.title + '"?')) return;
          await fetch(apiBase() + '/api/admin/songs/' + m.id, { method: 'DELETE', headers: headers(false) });
          carregarAdmin(); listarMusicas();
        };
        d.appendChild(btn); el2.appendChild(d);
      });
    }
  }

  // ---------- Navegação ----------
  function ligar() {
    $('btn-entrar').onclick = entrar;
    $('btn-criar-conta').onclick = criarConta;
    $('btn-sair').onclick = sair;
    $('btn-ir-upload').onclick = function () { mostrar('tela-upload'); };
    $('btn-voltar-biblioteca').onclick = function () { mostrar('tela-biblioteca'); };
    $('btn-voltar-detalhe').onclick = function () { mostrar('tela-biblioteca'); };
    $('btn-voltar-partitura').onclick = function () { abrirMusica(state.songId); };
    document.querySelectorAll('.menu button').forEach(function (b) {
      b.onclick = function () {
        var tela = b.getAttribute('data-tela');
        if (tela === 'tela-admin') carregarAdmin();
        if (tela === 'tela-biblioteca') listarMusicas();
        mostrar(tela);
      };
    });
    prepararUpload();
    if (state.token) { carregarUsuario().then(listarMusicas); mostrar('tela-biblioteca'); }
  }

  document.addEventListener('DOMContentLoaded', ligar);
})();
