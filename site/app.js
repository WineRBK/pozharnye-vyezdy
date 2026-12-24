/* Страница: загрузка справочников, подсказки при вводе, вывод результата. */
(function () {
  "use strict";

  var state = {
    index: null,       // справочник улиц для поиска
    districts: {},     // id района -> объект района
    dispatch: {},      // id района -> [{psc, parts}]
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

  function pick(item) {
    input.value = item.name;
    list.hidden = true;
    input.setAttribute("aria-expanded", "false");
    state.items = [];
    state.active = -1;

    var html = "";
    if (item.entries.length > 1) {
      html += '<p class="more">Улица встречается в нескольких районах — вот все варианты:</p>';
    }
    item.entries.forEach(function (e) {
      html += cardHtml(item.name, e);
    });
    result.innerHTML = html;
  }

  function notFound() {
    result.innerHTML = '<p class="notfound">Улица не найдена. Проверьте написание или начните вводить название заново.</p>';
  }

  function onInput() {
    var q = input.value;
    state.items = FireSearch.search(state.index, q, 8);
    state.active = state.items.length ? 0 : -1;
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
    loadJson("data/dispatch.json")
  ]).then(function (res) {
    var streets = res[0], districts = res[1], dispatch = res[2];
    state.index = FireSearch.buildIndex(streets.streets);
    districts.districts.forEach(function (d) { state.districts[d.id] = d; });
    state.dispatch = dispatch.districts;
    input.disabled = false;
  }).catch(function (e) {
    result.innerHTML = '<p class="notfound">Не удалось загрузить справочники: ' + esc(e.message) + '</p>';
  });

  input.disabled = true;
})();
