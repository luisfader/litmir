/*
 * «Дикий час: Карнавал раздора» — эскоба из романа.
 * Подключается к games/portal/games/escoba/index.html через ?skin=dikij-chas-karnaval-razdora&opp=<id>.
 * Испанская колода романа (novels/…/baraja/*.svg) и соперники из романа.
 */
(function () {
  var DIR = "../../../../novels/dikij-chas-karnaval-razdora/baraja/";
  var SUIT = { d: "oros", c: "copas", s: "espadas", b: "bastos" };
  var pad = function (n) { return (n < 10 ? "0" : "") + n; };
  var img = function (f) {
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 310"><image href="' + DIR + f + '" width="200" height="310"/></svg>';
  };
  if (window.CardArt) {
    // 1–7 по номиналу; сота (8) — карта 10, конь (9) — 11, король (10) — 12
    CardArt.svg = function (c) { return img(SUIT[c.s] + "-" + pad(c.v <= 7 ? c.v : c.v + 2) + ".svg"); };
    CardArt.back = function () { return img("back.svg"); };
  }

  var OPP = {
    dedushka: { name: "Дедушка", inl: "дедушка", dat: "дедушке", f: false, icon: "👴",
      sub: "Кухня в Буэнос-Айресе, клеёнка в мелкий цветочек, мате по кругу, по радио матч. «Не гоняйся за королём, — говорит дед и тасует колоду. — А семёрку золотых береги»." },
    mariano: { name: "Мариано", inl: "Мариано", dat: "Мариано", f: false, icon: "👓",
      sub: "Мариано Феррейра каждое лето играл в эскобу с дедом в деревне под Саламанкой. Он считает каждую карту." },
    korol: { name: "Король", inl: "король", dat: "королю", f: false, icon: "👑",
      sub: "Последний властитель Маджрита. Он бережёт семёрку золотых и ждёт вашей ошибки. Помните: король не нужен — его заберут заодно с остатками со стола." },
  };
  var q = new URLSearchParams(location.search);
  var o = OPP[q.get("opp")] || OPP.dedushka;
  var g = function (m, f) { return o.f ? f : m; };

  var R = {
    pageTitle: "Эскоба · Карнавал раздора",
    cpu: o.name, forCpu: o.dat, cpuIcon: o.icon,
    cpuThinking: o.name + " думает…",
    cpuCaptured: o.name + " " + g("сыграл", "сыграла") + ": {card} — и " + g("забрал", "забрала") + " карт: {n}.",
    cpuDiscarded: o.name + " " + g("положил", "положила") + " на стол: {card}.",
    cpuWinsMatch: o.name + " " + g("выиграл", "выиграла") + " партию.",
    soploAvail: o.name + " " + g("мог", "могла") + " забрать карты ({card}), но не " + g("забрал", "забрала") + "! Нажмите «Сдуть» и заберите их себе.",
    cpuSopla: "Вас «сдули»! Вы могли забрать карты ({card}) — " + o.inl + " забирает карт: {n}.",
    startSub: o.sub,
    rank8: "Сота", rank9: "Конь", rank10: "Король",
    suit_d: "золотых",
    rowSettebello: "Семёрка-покрывало", rowDenari: "Золото",
  };
  if (window.I18N) {
    var rules = (I18N.lang === "ru" ? I18N.t("rulesHtml") : "")
      .replace("Валет = 8", "Сота = 8").replace("Всадник = 9", "Конь = 9")
      .replace("Семёрка монет", "Семёрка золотых («семёрка-покрывало», <i>el siete de velo</i>)")
      .replace("Больше монет: <b>1</b> (все 10 монет", "Больше золотых: <b>1</b> (все 10 золотых")
      .replace("по картам, монетам", "по картам, золотым")
      .replace("Компьютер тоже может", o.name + " тоже может");
    if (rules) R.rulesHtml = rules;
    I18N.add({ ru: R });
  }
})();
