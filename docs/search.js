/* Поиск улиц: нормализация запроса и справочника.
   Работает и в браузере (window.FireSearch), и в node (module.exports). */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.FireSearch = factory();
})(typeof self !== "undefined" ? self : this, function () {
  // сокращения типов объектов -> полное слово (для сравнения «ул» == «улица»)
  var ABBR = {
    ул: "улица", пр: "проспект", просп: "проспект", пер: "переулок",
    ш: "шоссе", шос: "шоссе", бульв: "бульвар", наб: "набережная",
    пл: "площадь", туп: "тупик", мкр: "микрорайон"
  };

  function normalize(str) {
    return String(str || "")
      .toLowerCase()
      .replace(/ё/g, "е")
      .replace(/[.,;:()"'«»]/g, " ")
      .replace(/[-–—]/g, " ")
      .replace(/\s+/g, " ")
      .trim();
  }

  function tokens(str) {
    return normalize(str).split(" ").filter(Boolean).map(function (t) { return ABBR[t] || t; });
  }

  // streets: [{name, district, psc}] -> [{name, tokens, key, entries: [{district, psc}]}]
  function buildIndex(streets) {
    var byName = new Map();
    streets.forEach(function (s) {
      if (!byName.has(s.name)) byName.set(s.name, []);
      byName.get(s.name).push({ district: s.district, psc: s.psc });
    });
    var out = [];
    byName.forEach(function (entries, name) {
      var t = tokens(name);
      out.push({ name: name, tokens: t, key: t.join(" "), entries: entries });
    });
    return out;
  }

  function match(item, qtokens) {
    var score = 0;
    for (var i = 0; i < qtokens.length; i++) {
      var q = qtokens[i];
      var hit = null;
      for (var j = 0; j < item.tokens.length; j++) {
        if (item.tokens[j].indexOf(q) === 0) { hit = item.tokens[j]; break; }
      }
      if (hit) score += hit === q ? 3 : 2;
      else if (item.key.indexOf(q) !== -1) score += 1;
      else return 0;
    }
    if (item.key.indexOf(qtokens.join(" ")) === 0) score += 5;
    return score;
  }

  // «Кирова 25» -> {street: "кирова", house: 25}; «улица 375 км» -> {street: "улица 375 км", house: null}
  function parseQuery(query) {
    var t = tokens(query);
    var house = null;
    if (t.length >= 2) {
      var m = /^(\d+)([а-яa-z]|\/\d+)?$/.exec(t[t.length - 1]);
      if (m) { house = parseInt(m[1], 10); t = t.slice(0, -1); }
    }
    t = t.filter(function (x) { return x !== "д" && x !== "дом"; });
    return { street: t.join(" "), house: house };
  }

  // правило улицы + номер дома -> {district, psc} или null
  function houseMatch(rule, house) {
    if (!rule || !rule.ranges || house == null) return null;
    for (var i = 0; i < rule.ranges.length; i++) {
      var r = rule.ranges[i];
      if (r.parity === "even" && house % 2 !== 0) continue;
      if (r.parity === "odd" && house % 2 !== 1) continue;
      if (r.from != null && house < r.from) continue;
      if (r.to != null && house > r.to) continue;
      return { district: r.district, psc: r.psc };
    }
    return null;
  }

  function search(index, query, limit) {
    limit = limit || 8;
    var q = tokens(parseQuery(query).street);
    if (!q.length) return [];
    var res = [];
    index.forEach(function (it) {
      var sc = match(it, q);
      if (sc > 0) res.push({ item: it, score: sc - it.tokens.length * 0.01 });
    });
    res.sort(function (a, b) {
      return b.score - a.score || a.item.name.localeCompare(b.item.name, "ru");
    });
    return res.slice(0, limit).map(function (r) { return r.item; });
  }

  return { normalize: normalize, tokens: tokens, buildIndex: buildIndex, search: search,
           parseQuery: parseQuery, houseMatch: houseMatch };
});
