/* Barra lateral de métricas — lê /api/metrics (RAM, CPU, energia e Splash).
   A coluna é um item do grid do app; este script só preenche os valores. */
(function () {
  'use strict';

  var tpl = document.getElementById('tplMetrics');
  if (!tpl) return;
  var mains = document.querySelectorAll('main.app');
  for (var i = 0; i < mains.length; i++) mains[i].appendChild(tpl.content.cloneNode(true));

  var INTERVALO = 2500;
  var ultimoOk = 0;

  function num(n, casas) {
    if (n === null || n === undefined || isNaN(n)) return '—';
    return Number(n).toLocaleString('pt-BR', {
      minimumFractionDigits: casas,
      maximumFractionDigits: casas
    });
  }

  function texto(chave, valor) {
    var alvos = document.querySelectorAll('[data-v="' + chave + '"]');
    for (var i = 0; i < alvos.length; i++) alvos[i].textContent = valor;
  }

  function sub(chave, valor) {
    var alvos = document.querySelectorAll('[data-s="' + chave + '"]');
    for (var i = 0; i < alvos.length; i++) alvos[i].textContent = valor;
  }

  function barra(chave, pct) {
    var alvos = document.querySelectorAll('[data-bar="' + chave + '"]');
    var largura = Math.max(0, Math.min(100, Number(pct) || 0)) + '%';
    for (var i = 0; i < alvos.length; i++) alvos[i].style.width = largura;
  }

  function classe(chave, nome, ativo) {
    var alvos = document.querySelectorAll('[data-m="' + chave + '"]');
    for (var i = 0; i < alvos.length; i++) alvos[i].classList.toggle(nome, !!ativo);
  }

  function desde(segundos) {
    if (segundos === null || segundos === undefined) return 'sem geração';
    if (segundos < 10) return 'agora mesmo';
    if (segundos < 60) return 'há ' + segundos + ' s';
    if (segundos < 3600) return 'há ' + Math.round(segundos / 60) + ' min';
    return 'há ' + Math.round(segundos / 3600) + ' h';
  }

  function pintar(d) {
    var splash = d.splash || {};
    var ram = d.ram || {};
    var cpu = d.cpu || {};
    var energia = d.energia || {};

    texto('splash', splash.no_ar ? 'no ar' : 'off');
    sub('splash', splash.no_ar ? 'qwen4 · 35B' : 'motor parado');
    classe('splash', 'on', splash.no_ar);

    texto('ram', num(ram.disponivel_gb, 1));
    barra('ram', ram.total_gb ? (ram.disponivel_gb / ram.total_gb) * 100 : 0);
    sub('ram', 'livres de ' + num(ram.total_gb, 0) + ' GB');
    classe('ram', 'hot', ram.total_gb && ram.disponivel_gb / ram.total_gb <= 0.15);

    texto('cpu', num(cpu.pct, 0));
    barra('cpu', cpu.pct);
    sub('cpu', (cpu.nucleos || '—') + ' núcleos');
    classe('cpu', 'hot', cpu.pct >= 80);

    texto('energia', num(energia.w, 1));
    barra('energia', energia.w ? (energia.w / 140) * 100 : 0);
    if (energia.w === null || energia.w === undefined) sub('energia', 'sem leitura');
    else if (energia.fonte === 'tomada') sub('energia', 'na tomada' + (energia.bateria_pct != null ? ' · ' + energia.bateria_pct + '%' : ''));
    else if (energia.bateria_pct !== null && energia.bateria_pct !== undefined) sub('energia', 'bateria · ' + energia.bateria_pct + '%');
    else sub('energia', 'sem leitura');

    if (splash.gerando) {
      texto('tok', '···');
      sub('tok', 'gerando agora');
      classe('tok', 'on', true);
    } else {
      texto('tok', splash.tok_s ? num(splash.tok_s, 1) : '—');
      sub('tok', splash.tok_s ? 'última · ' + desde(splash.ha_s) : 'sem geração');
      classe('tok', 'on', false);
    }
  }

  function offline() {
    texto('splash', 'off');
    sub('splash', 'sem resposta');
    classe('splash', 'on', false);
    texto('tok', '—');
    sub('tok', 'sem geração');
  }

  function buscar() {
    if (document.hidden) return;
    fetch('/api/metrics', { cache: 'no-store' })
      .then(function (r) { return r.json(); })
      .then(function (d) {
        if (!d || !d.ok) throw new Error('sem métricas');
        ultimoOk = Date.now();
        pintar(d);
      })
      .catch(function () {
        if (Date.now() - ultimoOk > 6000) offline();
      });
  }

  buscar();
  setInterval(buscar, INTERVALO);
  document.addEventListener('visibilitychange', function () {
    if (!document.hidden) buscar();
  });
})();
