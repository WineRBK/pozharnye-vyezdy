// Этап 3: тесты поиска улиц (node --test tests/search.test.mjs)
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import fs from "node:fs";

const require = createRequire(import.meta.url);
const FireSearch = require("../docs/search.js");
const streets = JSON.parse(fs.readFileSync(new URL("../data/streets.json", import.meta.url))).streets;
const districts = JSON.parse(fs.readFileSync(new URL("../data/districts.json", import.meta.url))).districts;
const index = FireSearch.buildIndex(streets);

const names = (q) => FireSearch.search(index, q).map((x) => x.name);
const item = (name) => index.find((x) => x.name === name);

test("нормализация: ё→е, регистр, сокращения", () => {
  assert.deepEqual(FireSearch.tokens("УЛ. Кирова"), ["улица", "кирова"]);
  assert.deepEqual(FireSearch.tokens("Зелёная улица"), ["зеленая", "улица"]);
  assert.deepEqual(FireSearch.tokens("пр. Курако"), ["проспект", "курако"]);
});

test("кирова / ул кирова / УЛИЦА КИРОВА — находит", () => {
  for (const q of ["кирова", "ул кирова", "УЛИЦА КИРОВА", "ул. Кирова"]) {
    assert.ok(names(q).includes("улица Кирова"), q);
  }
});

test("подсказки: не больше 8", () => {
  assert.ok(FireSearch.search(index, "улица", 8).length <= 8);
  assert.ok(FireSearch.search(index, "а").length <= 8);
});

test("Зелёная улица — 3 района", () => {
  const it = item("Зелёная улица");
  assert.ok(it, "улица есть в справочнике");
  assert.equal(it.entries.length, 3);
  assert.ok(names("зеленая").includes("Зелёная улица"));
});

test("улица 375 км — Куйбышевский, 8 ПСЧ", () => {
  const it = item("улица 375 км");
  assert.deepEqual(it.entries, [{ district: "kuybyshevskiy", psc: ["8 ПСЧ"] }]);
  assert.ok(names("375").includes("улица 375 км"));
});

test("проспект Курако — 2 района", () => {
  const it = item("проспект Курако");
  assert.equal(it.entries.length, 2);
  assert.ok(names("курако").includes("проспект Курако"));
});

test("Точилино — 3 ПСЧ; Ленина — Кузнецкий", () => {
  assert.deepEqual(item("улица Точилино").entries, [{ district: "kuybyshevskiy", psc: ["3 ПСЧ"] }]);
  assert.deepEqual(item("улица Ленина").entries, [{ district: "kuznetskiy", psc: ["2 ПСЧ"] }]);
  assert.ok(names("точилино").includes("улица Точилино"));
});

test("несуществующая улица — пусто", () => {
  assert.deepEqual(names("абракадабра"), []);
  assert.deepEqual(names(""), []);
  assert.deepEqual(names("   "), []);
});

test("у каждой подсказки есть district и psc", () => {
  for (const it of FireSearch.search(index, "ул", 8)) {
    assert.ok(it.entries.length > 0);
    for (const e of it.entries) {
      assert.ok(e.district && Array.isArray(e.psc) && e.psc.length > 0);
    }
  }
});

test("parseQuery: улица + дом", () => {
  assert.deepEqual(FireSearch.parseQuery("Кирова 25"), { street: "кирова", house: 25 });
  assert.deepEqual(FireSearch.parseQuery("Кирова, д. 25"), { street: "кирова", house: 25 });
  assert.deepEqual(FireSearch.parseQuery("Октябрьский 12"), { street: "октябрьский", house: 12 });
  assert.equal(FireSearch.parseQuery("улица 375 км").house, null);
  assert.equal(FireSearch.parseQuery("375").house, null);
  assert.deepEqual(FireSearch.parseQuery("Кирова 25а"), { street: "кирова", house: 25 });
});

test("поиск «Кирова 25» находит улицу Кирова", () => {
  assert.ok(names("Кирова 25").includes("улица Кирова"));
  assert.ok(names("Кирова, д. 25").includes("улица Кирова"));
});

test("houseMatch: чёт/нечёт и диапазоны", () => {
  const parityRule = { ranges: [
    { parity: "even", district: "central", psc: ["1 ПСЧ"] },
    { parity: "odd", district: "kuybyshevskiy", psc: ["3 ПСЧ"] },
  ]};
  assert.deepEqual(FireSearch.houseMatch(parityRule, 12), { district: "central", psc: ["1 ПСЧ"] });
  assert.deepEqual(FireSearch.houseMatch(parityRule, 13), { district: "kuybyshevskiy", psc: ["3 ПСЧ"] });
  const rangeRule = { ranges: [
    { from: 1, to: 60, district: "central", psc: ["1 ПСЧ"] },
    { from: 62, to: 90, district: "kuybyshevskiy", psc: ["3 ПСЧ"] },
  ]};
  assert.equal(FireSearch.houseMatch(rangeRule, 60).district, "central");
  assert.equal(FireSearch.houseMatch(rangeRule, 62).district, "kuybyshevskiy");
  assert.equal(FireSearch.houseMatch(rangeRule, 61), null);
  assert.equal(FireSearch.houseMatch(null, 5), null);
});

test("правила из house_rules.json применимы к улицам справочника", () => {
  const rules = JSON.parse(fs.readFileSync(new URL("../data/house_rules.json", import.meta.url))).rules;
  for (const [name, rule] of Object.entries(rules)) {
    assert.ok(item(name), name);
    for (const r of rule.ranges) assert.ok(r.district && Array.isArray(r.psc));
  }
});
