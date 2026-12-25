// Run with: node --test tests/*.test.js
const test = require("node:test");
const assert = require("node:assert/strict");
const T = require("../docs/tools.js");
const words = require("../docs/data/words.json");
const known = new Set(words);

test("drawing table matches the desktop patterns", () => {
  assert.deepEqual(T.drawingTable("A123_Site Plan (3).pdf\nnotes.txt\r\nA01.12_SITE PLAN - PROPOSED(12).PDF\nSK01_A_B (1).pdf"),
    ["A123\tSite Plan\t3", "A01.12\tSITE PLAN - PROPOSED\t12", "SK01\tA B\t1"]);
});
test("adds 21 days", () => {
  assert.equal(T.addDays("25/12/2026", 21), "15/01/2027");
  assert.equal(T.addDays("2028-02-10", 21), "02/03/2028");
  assert.equal(T.addDays("31/02/2026", 21), null);
  assert.equal(T.addDays("hello", 21), null);
});
test("plans DWG renames", () => {
  assert.deepEqual(T.planRenames(["x-A00-01.dwg", "A00.01_COVER (9).pdf", "A00.01_COVER (10).pdf", "da01-10.DWG", "DA01.10_PLAN (1).pdf", "da01.10_plan (1).dwg", "B02-00.dwg"]), [
    { from: "da01-10.DWG", to: "DA01.10_PLAN (1).dwg", skip: true },
    { from: "x-A00-01.dwg", to: "A00.01_COVER (10).dwg", skip: false },
  ]);
});
test("two DWGs never get the same name", () => {
  assert.deepEqual(T.planRenames(["A00.01_X.pdf", "a A00-01.dwg", "b A00-01.dwg"]).map(p => p.skip), [false, true]);
});
test("spell check", () => {
  const text = "Teh colour of the kerb, recieve it.\nAsk Heisenbergg about SITE PLN A01.pdf";
  const found = T.findUnknown(text, known);
  assert.deepEqual(found.map(f => [f.word, f.name]), [["Teh", false], ["recieve", false], ["Heisenbergg", true]]);
  const fixes = found.filter(f => !f.name).map(f => ({ ...f, fix: T.matchCase(f.word, T.correction(f.key, words)) }));
  assert.equal(T.applyFixes(text, fixes), "The colour of the kerb, receive it.\nAsk Heisenbergg about SITE PLN A01.pdf");
});
test("suggests Australian spellings", () => {
  assert.equal(T.correction("colur", words), "colour");
  assert.equal(T.correction("dont", words), "don't");
});
test("calendar weeks use ISO numbers", () => {
  const dec = T.monthWeeks(2026, 11), jan = T.monthWeeks(2027, 0);
  assert.deepEqual(dec.map(w => w.week), [49, 50, 51, 52, 53]);
  assert.deepEqual(jan.map(w => w.week), [53, 1, 2, 3, 4]);
  assert.equal(dec[0].days[0].getDate(), 30);
});
