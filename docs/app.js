/* Страница: загрузка справочников, подсказки при вводе, вывод результата. */
(function () {
  "use strict";

  var state = {
    index: null,       // справочник улиц для поиска
    districts: {},     // id района -> объект района
    dispatch: {},      // id района -> [{psc, parts}]
    rules: {},         // улица -> правило по дому {kind, ranges}
    items: [],         // текущие подсказки
    active: -1
  };

  var input = document.getElementById("q");
  var list = document.getElementById("suggestions");
  var result = document.getElementById("result");

  function loadJson(url) {
    return fetch(url).then(function (r) {
      if (!r.ok) throw new Error("Не загрузился " + url + ": " + r.status);
      return r.json();
    });
  }

  function districtName(id) {
    var d = state.districts[id];
    return d ? d.name : id;
  }

  function districtShort(id) {
    return districtName(id).replace(/\s*район\s*$/i, "");
  }

  // подсказка под названием улицы: «Центральный · 1 ПСЧ» (если вариантов несколько — с районом)
  function hintFor(item) {
    return item.entries.map(function (e) {
      return districtShort(e.district) + " · " + e.psc.join(" / ");
    }).join(" | ");
  }

  function esc(s) {
    return String(s).replace(/[&<>"]/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c];
    });
  }

  function renderSuggestions() {
    list.innerHTML = "";
    if (!state.items.length) {
      list.hidden = true;
      input.setAttribute("aria-expanded", "false");
      return;
    }
    state.items.forEach(function (item, i) {
      var li = document.createElement("li");
      li.setAttribute("role", "option");
      li.dataset.i = String(i);
      if (i === state.active) li.className = "active";
      li.innerHTML = '<span class="name">' + esc(item.name) + '</span>' +
        '<span class="hint">' + esc(hintFor(item)) + '</span>';
      li.addEventListener("mousedown", function (ev) {
        ev.preventDefault(); // чтобы не терять фокус до обработки клика
        pick(item);
      });
      list.appendChild(li);
    });
    list.hidden = false;
    input.setAttribute("aria-expanded", "true");
  }

  // список машин первого выезда (ранг №1) для района и ПСЧ
  function rank1For(districtId, psc) {
    var arr = state.dispatch[districtId] || [];
    for (var i = 0; i < arr.length; i++) {
      if (arr[i].psc === psc && arr[i].parts && arr[i].parts.length) {
        return arr[i].parts[0].rank1 || [];
      }
    }
    return [];
  }

  function cardHtml(streetName, entry) {
    var html = '<div class="card">';
    html += '<p class="street">' + esc(streetName) + '</p>';
    html += '<p class="district">' + esc(districtName(entry.district)) + '</p>';
    var multi = entry.psc.length > 1;
    entry.psc.forEach(function (psc) {
      var machines = rank1For(entry.district, psc);
      html += '<p class="psc">' + esc(psc) + '</p>';
      if (multi) {
        html += '<p class="note">Улица на границе частей района — уточните по номеру дома.</p>';
      }
      if (machines.length) {
        html += '<h3>Первый выезд (ранг №1)</h3><ul>';
        machines.forEach(function (m) {
          html += '<li>' + esc(m.vehicle) + ' — ' + esc(m.time_min) + ' мин</li>';
        });
        html += '</ul>';
      } else {
        html += '<p class="note">Нет данных о машинах.</p>';
      }
    });
    html += '</div>';
    return html;
  }

  // текст правила по дому: «чётные дома → Центральный · 1 ПСЧ; нечётные → …»
  function ruleText(rule) {
    return (rule.ranges || []).map(function (r) {
      var who = districtShort(r.district) + " · " + r.psc.join(" / ");
      if (r.parity === "even") return "чётные дома → " + who;
      if (r.parity === "odd") return "нечётные дома → " + who;
      if (r.from != null && r.to != null) return "дома " + r.from + "–" + r.to + " → " + who;
      if (r.from != null) return "дома с " + r.from + " → " + who;
      if (r.to != null) return "дома до " + r.to + " → " + who;
      return who;
    }).join("; ");
  }

  function renderResult(item, house) {
    var rule = state.rules[item.name];
    var html = "";
    if (house != null && rule) {
      var m = FireSearch.houseMatch(rule, house);
      if (m) {
        html += cardHtml(item.name + ", " + house, { district: m.district, psc: m.psc });
        html += '<p class="more">Правило по дому: ' + esc(ruleText(rule)) + '.</p>';
        result.innerHTML = html;
        return;
      }
      html += '<p class="more">Дом ' + esc(house) + ' не подошёл ни под одно правило — показываем все варианты.</p>';
    } else if (rule && house == null) {
      html += '<p class="more">Номер дома влияет на результат: ' + esc(ruleText(rule)) + '. Укажите номер дома.</p>';
    }
    if (item.entries.length > 1) {
      html += '<p class="more">Улица встречается в нескольких районах — вот все варианты:</p>';
    }
    item.entries.forEach(function (e) {
      html += cardHtml(item.name, e);
    });
    result.innerHTML = html;
  }

  function pick(item) {
    var house = FireSearch.parseQuery(input.value).house;
    input.value = item.name + (house != null ? " " + house : "");
    list.hidden = true;
    input.setAttribute("aria-expanded", "false");
    state.items = [];
    state.active = -1;
    renderResult(item, house);
  }

  function notFound() {
    result.innerHTML = '<p class="notfound">Улица не найдена. Проверьте написание или начните вводить название заново.</p>';
  }

  function onInput() {
    var q = input.value;
    var pq = FireSearch.parseQuery(q);
    state.items = FireSearch.search(state.index, q, 8);
    state.active = state.items.length ? 0 : -1;
    // «Кирова 25»: улица нашлась одна и есть номер дома — сразу результат
    if (pq.house != null && state.items.length === 1) {
      pick(state.items[0]);
      return;
    }
    if (q.trim() && !state.items.length) {
      renderSuggestions();
      notFound();
    } else {
      if (!q.trim()) result.innerHTML = "";
      renderSuggestions();
    }
  }

  function moveActive(delta) {
    if (!state.items.length) return;
    state.active = (state.active + delta + state.items.length) % state.items.length;
    renderSuggestions();
  }

  input.addEventListener("input", onInput);

  input.addEventListener("keydown", function (ev) {
    if (ev.key === "ArrowDown") { ev.preventDefault(); moveActive(1); }
    else if (ev.key === "ArrowUp") { ev.preventDefault(); moveActive(-1); }
    else if (ev.key === "Enter") {
      if (state.items.length && state.active >= 0) { ev.preventDefault(); pick(state.items[state.active]); }
    } else if (ev.key === "Escape") {
      list.hidden = true;
      input.setAttribute("aria-expanded", "false");
    }
  });

  input.addEventListener("blur", function () {
    setTimeout(function () {
      list.hidden = true;
      input.setAttribute("aria-expanded", "false");
    }, 120);
  });

  Promise.all([
    loadJson("data/streets.json"),
    loadJson("data/districts.json"),
    loadJson("data/dispatch.json"),
    loadJson("data/house_rules.json")
  ]).then(function (res) {
    var streets = res[0], districts = res[1], dispatch = res[2], rules = res[3];
    state.index = FireSearch.buildIndex(streets.streets);
    districts.districts.forEach(function (d) { state.districts[d.id] = d; });
    state.dispatch = dispatch.districts;
    state.rules = rules.rules || {};
    input.disabled = false;
  }).catch(function (e) {
    result.innerHTML = '<p class="notfound">Не удалось загрузить справочники: ' + esc(e.message) + '</p>';
  });

  input.disabled = true;
})();
