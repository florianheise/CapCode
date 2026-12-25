// Pure logic, ported from CapCode.py. No page access here, so it can be tested in Node.
(function (root) {
  "use strict";

  const naturally = new Intl.Collator("en", { numeric: true, sensitivity: "base" }).compare;
  const splitExt = name => {
    const dot = name.lastIndexOf(".");
    return dot > 0 ? [name.slice(0, dot), name.slice(dot)] : [name, ""];
  };

  // "A01.12_SITE PLAN (3).pdf" becomes number, title, revision separated by tabs.
  function drawingTable(text) {
    const rows = [];
    for (const line of text.split(/\r?\n/)) {
      const m = /^([^_]+)_([^(]+?)\s*\((\d+)\)\.pdf$/i.exec(line.trim());
      if (m) rows.push([m[1].trim(), m[2].replace(/_/g, " ").trim(), m[3]].join("\t"));
    }
    return rows;
  }

  function addDays(raw, days) {
    let y, m, d, match;
    if ((match = /^(\d{1,2})\/(\d{1,2})\/(\d{4})$/.exec(raw))) [, d, m, y] = match.map(Number);
    else if ((match = /^(\d{4})-(\d{1,2})-(\d{1,2})$/.exec(raw))) [, y, m, d] = match.map(Number);
    else return null;
    // UTC throughout, so daylight saving can't shift the day.
    const date = new Date(Date.UTC(y, m - 1, d));
    if (date.getUTCMonth() !== m - 1 || date.getUTCDate() !== d) return null;
    date.setUTCDate(d + days);
    const two = n => String(n).padStart(2, "0");
    return `${two(date.getUTCDate())}/${two(date.getUTCMonth() + 1)}/${date.getUTCFullYear()}`;
  }

  // Pairs A00-01 in a DWG name with A00.01 in a PDF name.
  function planRenames(names) {
    const sorted = [...names].sort(naturally);
    const pdfs = new Map();
    for (const name of sorted) {
      const [stem, ext] = splitExt(name);
      const m = ext.toLowerCase() === ".pdf" && /[A-Z]+\d+\.\d+/.exec(stem.toUpperCase());
      if (m) pdfs.set(m[0], stem); // the highest revision sorts last and wins
    }
    const taken = new Set(names.map(n => n.toUpperCase()));
    const plan = [];
    for (const from of sorted) {
      const [stem, ext] = splitExt(from);
      const m = ext.toLowerCase() === ".dwg" && /([A-Z]+\d+)-(\d+)/.exec(stem.toUpperCase());
      const target = m && pdfs.get(`${m[1]}.${m[2]}`);
      if (!target) continue;
      const to = target + ".dwg";
      const skip = taken.has(to.toUpperCase());
      taken.add(to.toUpperCase());
      plan.push({ from, to, skip });
    }
    return plan;
  }

  // Edit distance with swapped neighbours counted as one edit. Returns 3 for "more than 2".
  function distance(a, b) {
    if (Math.abs(a.length - b.length) > 2) return 3;
    let before = [], prev = Array.from({ length: b.length + 1 }, (_, i) => i);
    for (let i = 1; i <= a.length; i++) {
      const row = [i];
      let low = i;
      for (let j = 1; j <= b.length; j++) {
        let v = Math.min(prev[j] + 1, row[j - 1] + 1, prev[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
        if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) v = Math.min(v, before[j - 2] + 1);
        row[j] = v;
        if (v < low) low = v;
      }
      if (low > 2) return 3;
      before = prev;
      prev = row;
    }
    return Math.min(prev[b.length], 3);
  }

  // words: most common first.
  function correction(word, words) {
    let second = null;
    for (const w of words) {
      const d = distance(word, w);
      if (d === 1) return w;
      if (d === 2 && !second) second = w;
    }
    return second;
  }

  // Finds unknown words, with their positions, leaving capitals, codes, links and file names alone.
  function findUnknown(text, known) {
    const found = new Map();
    for (const chunk of text.matchAll(/\S+/g)) {
      if (/[\d@\/\\_]|\w\.\w/.test(chunk[0])) continue;
      for (const m of chunk[0].matchAll(/\p{L}+(?:['’]\p{L}+)*/gu)) {
        const word = m[0];
        const key = word.toLowerCase().replace(/’/g, "'");
        if (word.length < 2 || word === word.toUpperCase()) continue;
        if (known.has(key) || known.has(key.replace(/'s$/, ""))) continue;
        const at = chunk.index + m.index;
        const starts = /(^|[.!?\n]["'“”‘’)\s]*)$/.test(text.slice(0, at));
        const item = found.get(word) || { word, key, at: [], name: true };
        item.at.push(at);
        // A capital in mid-sentence is probably a name.
        if (word[0] === word[0].toLowerCase() || starts) item.name = false;
        found.set(word, item);
      }
    }
    return [...found.values()];
  }

  const matchCase = (word, fix) =>
    word[0] !== word[0].toLowerCase() ? fix[0].toUpperCase() + fix.slice(1) : fix;

  function applyFixes(text, fixes) {
    const edits = fixes.flatMap(f => f.at.map(at => [at, f.word.length, f.fix]));
    edits.sort((a, b) => b[0] - a[0]);
    for (const [at, len, fix] of edits) text = text.slice(0, at) + fix + text.slice(at + len);
    return text;
  }

  // Monday-first weeks covering the month, each with its ISO week number.
  function monthWeeks(year, month) {
    const day = new Date(year, month, 1);
    day.setDate(1 - ((day.getDay() + 6) % 7));
    const weeks = [];
    do {
      const thursday = new Date(day.getFullYear(), day.getMonth(), day.getDate() + 3);
      const dayOfYear = Math.round((Date.UTC(thursday.getFullYear(), thursday.getMonth(), thursday.getDate()) - Date.UTC(thursday.getFullYear(), 0, 1)) / 864e5);
      const days = [];
      for (let i = 0; i < 7; i++) {
        days.push(new Date(day));
        day.setDate(day.getDate() + 1);
      }
      weeks.push({ week: Math.floor(dayOfYear / 7) + 1, days });
    } while (day.getMonth() === month);
    return weeks;
  }

  const crcTable = Uint32Array.from({ length: 256 }, (_, n) => {
    for (let k = 0; k < 8; k++) n = n & 1 ? 0xedb88320 ^ (n >>> 1) : n >>> 1;
    return n;
  });
  function crc32(bytes) {
    let c = 0xffffffff;
    for (let i = 0; i < bytes.length; i++) c = crcTable[(c ^ bytes[i]) & 255] ^ (c >>> 8);
    return (c ^ 0xffffffff) >>> 0;
  }

  // Uncompressed ZIP. entries: [{ name, blob, date }]
  async function makeZip(entries) {
    if (entries.reduce((n, e) => n + e.blob.size, 0) > 0xf0000000) throw new Error("These files are too big for one ZIP. Choose fewer.");
    const parts = [], central = [];
    let offset = 0;
    for (const { name, blob, date } of entries) {
      const nameBytes = new TextEncoder().encode(name);
      const crc = crc32(new Uint8Array(await blob.arrayBuffer()));
      const time = (date.getHours() << 11) | (date.getMinutes() << 5) | (date.getSeconds() >> 1);
      const day = ((Math.max(date.getFullYear(), 1980) - 1980) << 9) | ((date.getMonth() + 1) << 5) | date.getDate();
      const shared = new DataView(new ArrayBuffer(26));
      [[0, 20], [2, 0x800], [4, 0], [6, time], [8, day], [22, nameBytes.length], [24, 0]].forEach(([at, v]) => shared.setUint16(at, v, true));
      [[10, crc], [14, blob.size], [18, blob.size]].forEach(([at, v]) => shared.setUint32(at, v, true));
      parts.push(new Uint8Array([80, 75, 3, 4]), shared.buffer, nameBytes, blob);
      const tail = new DataView(new ArrayBuffer(14));
      tail.setUint32(10, offset, true);
      central.push(new Uint8Array([80, 75, 1, 2, 20, 0]), shared.buffer, tail.buffer, nameBytes);
      offset += 30 + nameBytes.length + blob.size;
    }
    const size = central.reduce((n, p) => n + p.byteLength, 0);
    const end = new DataView(new ArrayBuffer(22));
    end.setUint32(0, 0x06054b50, true);
    end.setUint16(8, entries.length, true);
    end.setUint16(10, entries.length, true);
    end.setUint32(12, size, true);
    end.setUint32(16, offset, true);
    return new Blob([...parts, ...central, end.buffer], { type: "application/zip" });
  }

  const api = { naturally, drawingTable, addDays, planRenames, distance, correction, findUnknown, matchCase, applyFixes, monthWeeks, makeZip };
  if (typeof module === "object") module.exports = api;
  else root.Tools = api;
})(this);
