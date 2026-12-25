"use strict";
{
  const $ = id => document.getElementById(id);
  const T = window.Tools;
  const text = $("text");
  const store = {
    get(k) { try { return localStorage.getItem(k); } catch { return null; } },
    set(k, v) { try { localStorage.setItem(k, v); } catch { /* private mode */ } },
  };

  // ---- Status and clipboard ----
  let statusTimer;
  function say(message) {
    $("status").textContent = message;
    clearTimeout(statusTimer);
    statusTimer = setTimeout(() => ($("status").textContent = ""), 5000);
  }
  async function copy(value) {
    try {
      await navigator.clipboard.writeText(value);
      return true;
    } catch {
      return false;
    }
  }
  async function copyAndSay(value, done) {
    say((await copy(value)) ? `${done} Copied.` : `${done} Tap Copy to copy it.`);
  }

  // ---- Text box ----
  const undo = [];
  function setText(value) {
    if (value === text.value) return;
    undo.push(text.value);
    if (undo.length > 50) undo.shift();
    text.value = value;
    textChanged();
  }
  function textChanged() {
    $("undo").disabled = !undo.length;
    store.set("text", text.value);
    drawQr();
  }
  // Runs a tool on the trimmed text, or asks for some.
  const withText = fn => () => {
    const value = text.value.trim();
    if (!value) return say("Enter some text first.");
    return fn(value);
  };

  text.addEventListener("input", textChanged);
  $("undo").onclick = () => { if (undo.length) { text.value = undo.pop(); textChanged(); } };
  $("clear").onclick = () => { setText(""); say("Cleared."); };
  $("copy").onclick = withText(async () => say((await copy(text.value)) ? "Copied." : "Copying is blocked here. Select the text and copy it."));
  $("caps").onclick = withText(v => { setText(v.toUpperCase()); return copyAndSay(text.value, "Changed to capitals."); });
  $("quotes").onclick = withText(v => { setText(v.replace(/"/g, "")); return copyAndSay(text.value, "Quotes removed."); });
  $("date21").onclick = withText(v => {
    const date = T.addDays(v, 21);
    if (!date) return say("Enter one date, as DD/MM/YYYY or YYYY-MM-DD.");
    setText(date);
    return copyAndSay(date, `21 days later is ${date}.`);
  });
  $("table").onclick = withText(v => {
    const rows = T.drawingTable(v);
    if (!rows.length) return say("No drawing names found. They look like A101_Site Plan (3).pdf");
    setText(rows.join("\n"));
    return copyAndSay(text.value, `${rows.length} drawing${rows.length > 1 ? "s" : ""} in the table.`);
  });

  // ---- Dialog ----
  // items: [{ label, detail, checked }]; checked undefined means no tick box.
  function ask({ title, note, items, ok }) {
    const dialog = $("dialog");
    $("dtitle").textContent = title;
    $("dnote").textContent = note;
    $("dok").textContent = ok;
    const boxes = items.map(item => {
      const li = document.createElement("li"), label = document.createElement("label");
      const words = document.createElement("span"), b = document.createElement("b"), small = document.createElement("small");
      b.textContent = item.label;
      small.textContent = item.detail;
      words.append(b, small);
      let box = null;
      if (item.checked !== undefined) {
        box = document.createElement("input");
        box.type = "checkbox";
        box.checked = item.checked;
        label.append(box);
      }
      label.append(words);
      li.append(label);
      return { li, box };
    });
    $("dlist").replaceChildren(...boxes.map(b => b.li));
    dialog.showModal();
    return new Promise(resolve => {
      let answer = null;
      $("dok").onclick = () => { answer = boxes.map(b => !!b.box?.checked); dialog.close(); };
      $("dcancel").onclick = () => dialog.close();
      dialog.onclose = () => resolve(answer);
    });
  }

  // ---- Spell check ----
  let dictionary;
  async function loadDictionary() {
    if (!dictionary) {
      const response = await fetch("data/words.json");
      if (!response.ok) throw new Error("dictionary");
      const list = await response.json();
      dictionary = { list, known: new Set(list) };
    }
    return dictionary;
  }
  $("spell").onclick = withText(async () => {
    $("spell").disabled = true;
    try {
      say("Checking spelling…");
      const { list, known } = await loadDictionary();
      const checked = text.value;
      const found = T.findUnknown(checked, known);
      if (!found.length) return say("No spelling errors found.");
      for (const item of found) {
        const fix = T.correction(item.key, list);
        item.fix = fix && T.matchCase(item.word, fix);
        await new Promise(r => setTimeout(r)); // keep the page responsive
      }
      $("status").textContent = "";
      const fixable = found.filter(f => f.fix), unknown = found.filter(f => !f.fix);
      const picks = await ask({
        title: "Spelling",
        note: "Untick anything that is right as it is.",
        items: [
          ...fixable.map(f => ({ label: `${f.word} → ${f.fix}`, detail: f.name ? "May be a name" : "", checked: !f.name })),
          ...unknown.map(f => ({ label: f.word, detail: "Not in the dictionary, no suggestion" })),
        ],
        ok: "Apply and copy",
      });
      const chosen = picks ? fixable.filter((_, i) => picks[i]) : [];
      if (!chosen.length) return say("No changes made.");
      setText(T.applyFixes(checked, chosen));
      await copyAndSay(text.value, `${chosen.length} correction${chosen.length > 1 ? "s" : ""} applied.`);
    } catch {
      say("The dictionary didn't load. Check your connection and try again.");
    } finally {
      $("spell").disabled = false;
    }
  });

  // ---- Saving files ----
  const touch = matchMedia("(pointer: coarse)").matches;
  async function save(blob, name) {
    if (window.capcodeSave) return window.capcodeSave(blob, name);
    const file = new File([blob], name, { type: blob.type });
    // On a phone the share sheet offers Save Image and Save to Files.
    if (touch && navigator.canShare?.({ files: [file] })) {
      try {
        await navigator.share({ files: [file] });
        return true;
      } catch (e) {
        if (e.name === "AbortError") return false;
      }
    }
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 60000);
    return true;
  }
  const toPng = canvas => new Promise((ok, no) => canvas.toBlob(b => (b ? ok(b) : no(new Error("png"))), "image/png"));

  // ---- QR code ----
  qrcode.stringToBytes = qrcode.stringToBytesFuncs["UTF-8"];
  function drawQr() {
    const value = text.value.trim(), canvas = $("qrcanvas");
    let qr = null, message = "Enter some text to make a QR code.";
    if (value) {
      try {
        qr = qrcode(0, "M");
        qr.addData(value);
        qr.make();
      } catch {
        qr = null;
        message = "That's too much text for one QR code.";
      }
    }
    canvas.hidden = !qr;
    $("qrempty").hidden = !!qr;
    $("qrempty").textContent = message;
    $("qrsave").disabled = !qr;
    $("qrdims").textContent = "";
    if (!qr) return;
    const count = qr.getModuleCount(), box = Number($("qrsize").value), border = 4;
    const side = (count + border * 2) * box;
    canvas.width = canvas.height = side;
    const c = canvas.getContext("2d");
    c.fillStyle = "#fff";
    c.fillRect(0, 0, side, side);
    c.fillStyle = "#000";
    for (let y = 0; y < count; y++) for (let x = 0; x < count; x++)
      if (qr.isDark(y, x)) c.fillRect((x + border) * box, (y + border) * box, box, box);
    $("qrdims").textContent = `${side} × ${side} px`;
  }
  $("qrsize").oninput = drawQr;
  $("qrsave").onclick = async () => {
    try { if (await save(await toPng($("qrcanvas")), "qr-code.png")) say("QR code saved."); }
    catch { say("The QR code couldn't be saved."); }
  };

  // ---- File list ----
  function listFiles(input) {
    // A folder pick includes subfolders; the desktop app lists the top level only.
    const names = [...input.files]
      .filter(f => (f.webkitRelativePath || "").split("/").length <= 2)
      .map(f => f.name)
      .filter(n => n !== ".DS_Store" && n !== "desktop.ini" && n !== "Thumbs.db")
      .sort(T.naturally);
    input.value = "";
    if (!names.length) return say("No files found.");
    setText(names.join("\n"));
    showTab("text");
    copyAndSay(text.value, `Listed ${names.length} file${names.length > 1 ? "s" : ""}.`);
  }
  for (const id of ["listfolder", "listfiles"]) $(id).onchange = e => listFiles(e.target);

  // ---- Rename DWGs ----
  const renameItems = plan => plan.map(p => ({ label: p.to, detail: p.skip ? `Skipping ${p.from}: that name already exists` : `was ${p.from}` }));
  async function confirmPlan(plan, note, ok) {
    const go = plan.filter(p => !p.skip);
    if (!plan.length) { say("No matching DWG and PDF pairs found."); return null; }
    if (!go.length) { say("Nothing to rename. The new names already exist."); return null; }
    const answer = await ask({ title: `Rename ${go.length} DWG${go.length > 1 ? "s" : ""}`, note, items: renameItems(plan), ok });
    return answer && go;
  }
  async function exists(dir, name) {
    try { await dir.getFileHandle(name); return true; }
    catch (e) { if (e.name === "NotFoundError") return false; throw e; }
  }
  // Copies first and checks the copy, so the original is only removed once the new file is complete.
  async function renameInPlace(dir, from, to) {
    if (await exists(dir, to)) throw new Error("that name already exists");
    const source = await (await dir.getFileHandle(from)).getFile();
    const target = await dir.getFileHandle(to, { create: true });
    try {
      const out = await target.createWritable();
      await out.write(source);
      await out.close();
      if ((await target.getFile()).size !== source.size) throw new Error("the copy was incomplete");
    } catch (e) {
      await dir.removeEntry(to).catch(() => {});
      throw e;
    }
    await dir.removeEntry(from);
  }
  if (window.showDirectoryPicker && window.self === window.top) {
    $("dwgdirect").hidden = false;
    $("dwgzip").hidden = true;
  }
  $("dwgfolder").onclick = async () => {
    try {
      const dir = await showDirectoryPicker({ mode: "readwrite" });
      const names = [];
      for await (const entry of dir.values()) if (entry.kind === "file") names.push(entry.name);
      const go = await confirmPlan(T.planRenames(names), "The files in this folder will be renamed.", "Rename");
      if (!go) return;
      const log = [];
      let done = 0;
      $("dwgfolder").disabled = true;
      for (const { from, to } of go) {
        say(`Renaming ${log.length + 1} of ${go.length}…`);
        try { await renameInPlace(dir, from, to); log.push(`${from} -> ${to}`); done++; }
        catch (e) { log.push(`ERROR: ${from} -> ${e.message}`); }
      }
      setText(log.join("\n"));
      showTab("text");
      await copyAndSay(text.value, done === go.length ? `Renamed ${done}.` : `Renamed ${done} of ${go.length}. See the list for errors.`);
    } catch (e) {
      if (e.name !== "AbortError") say("That folder couldn't be opened for changes.");
    } finally {
      $("dwgfolder").disabled = false;
    }
  };
  $("dwgfiles").onchange = async e => {
    const files = new Map([...e.target.files].map(f => [f.name, f]));
    e.target.value = "";
    if (!files.size) return;
    const go = await confirmPlan(T.planRenames([...files.keys()]), "You get a ZIP of renamed copies.", "Make ZIP");
    if (!go) return;
    try {
      say("Making the ZIP…");
      const zip = await T.makeZip(go.map(p => ({ name: p.to, blob: files.get(p.from), date: new Date(files.get(p.from).lastModified) })));
      // Building the ZIP can outlast the tap, and phones only share from a fresh one.
      $("status").textContent = "";
      const ready = await ask({ title: "ZIP ready", note: `${go.length} renamed DWG${go.length > 1 ? "s" : ""}.`, items: [], ok: "Save ZIP" });
      if (ready && await save(zip, "renamed-dwgs.zip")) say("ZIP saved.");
    } catch (err) {
      say(err.message || "The ZIP couldn't be made.");
    }
  };

  // ---- Colour ----
  let rgb = [255, 106, 16];
  function setColour(next) {
    rgb = next;
    const hex = "#" + rgb.map(n => n.toString(16).padStart(2, "0")).join("");
    $("rgb").textContent = `(${rgb.join(", ")})`;
    $("hex").textContent = hex.toUpperCase();
    $("swatch").style.background = hex;
    $("swatch").style.color = rgb[0] * 299 + rgb[1] * 587 + rgb[2] * 114 > 128000 ? "#000" : "#fff";
    $("colourinput").value = hex;
  }
  const fromHex = hex => [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16));
  $("colourinput").oninput = e => setColour(fromHex(e.target.value));
  if (window.EyeDropper) {
    $("eyedrop").hidden = false;
    $("eyedrop").onclick = async () => {
      try { setColour(fromHex((await new EyeDropper().open()).sRGBHex)); } catch { /* cancelled */ }
    };
  }
  const photo = $("photocanvas"), photoContext = photo.getContext("2d", { willReadFrequently: true });
  $("photo").onchange = e => {
    const file = e.target.files[0];
    e.target.value = "";
    if (!file) return;
    const img = new Image();
    img.onload = () => {
      const scale = Math.min(1, 2000 / Math.max(img.naturalWidth, img.naturalHeight));
      photo.width = Math.max(1, Math.round(img.naturalWidth * scale));
      photo.height = Math.max(1, Math.round(img.naturalHeight * scale));
      photoContext.drawImage(img, 0, 0, photo.width, photo.height);
      $("photobox").hidden = false;
      $("photobox").scrollIntoView({ block: "center" });
      URL.revokeObjectURL(img.src);
    };
    img.onerror = () => { URL.revokeObjectURL(img.src); say("That photo couldn't be opened."); };
    img.src = URL.createObjectURL(file);
  };
  photo.onclick = e => {
    const box = photo.getBoundingClientRect();
    const at = (pos, start, size, max) => Math.min(max - 1, Math.max(0, Math.floor((pos - start) / size * max)));
    const [r, g, b] = photoContext.getImageData(at(e.clientX, box.left, box.width, photo.width), at(e.clientY, box.top, box.height, photo.height), 1, 1).data;
    setColour([r, g, b]);
    say(`RGB ${r}, ${g}, ${b}`);
  };
  $("copyrgb").onclick = async () => say((await copy($("rgb").textContent)) ? `Copied ${$("rgb").textContent}` : "Copying is blocked here.");
  for (const n of [8, 16, 32, 64, 128, 256, 512, 1024, 2048, 4096]) $("pngsize").add(new Option(`${n} × ${n}`, n, n === 256, n === 256));
  $("savepng").onclick = async () => {
    const canvas = document.createElement("canvas"), size = Number($("pngsize").value);
    canvas.width = canvas.height = size;
    const c = canvas.getContext("2d");
    c.fillStyle = `rgb(${rgb.join(",")})`;
    c.fillRect(0, 0, size, size);
    try { if (await save(await toPng(canvas), `colour-${$("hex").textContent.slice(1)}-${size}.png`)) say("PNG saved."); }
    catch { say("The PNG couldn't be saved."); }
  };

  // ---- Calendar ----
  let drawnDay;
  function drawCalendar() {
    const today = new Date();
    if (drawnDay === today.toDateString()) return;
    drawnDay = today.toDateString();
    $("caltitle").textContent = today.toLocaleDateString("en-AU", { month: "long", year: "numeric" });
    $("calbody").replaceChildren(...T.monthWeeks(today.getFullYear(), today.getMonth()).map(({ week, days }) => {
      const tr = document.createElement("tr"), th = document.createElement("th");
      th.scope = "row";
      th.textContent = week;
      tr.append(th, ...days.map(d => {
        const td = document.createElement("td");
        td.textContent = d.getDate();
        if (d.getMonth() !== today.getMonth()) td.className = "other";
        if (d.toDateString() === drawnDay) { td.className = "today"; td.setAttribute("aria-current", "date"); }
        return td;
      }));
      return tr;
    }));
  }
  document.addEventListener("visibilitychange", drawCalendar);
  setInterval(drawCalendar, 60000);

  // ---- Tabs ----
  function showTab(name) {
    document.body.dataset.tab = name;
    for (const b of document.querySelectorAll("nav button")) {
      if (b.dataset.tab === name) b.setAttribute("aria-current", "page");
      else b.removeAttribute("aria-current");
    }
    store.set("tab", name);
    scrollTo(0, 0);
  }
  for (const b of document.querySelectorAll("nav button")) b.onclick = () => showTab(b.dataset.tab);

  // ---- Start ----
  text.value = store.get("text") || "";
  const saved = store.get("tab");
  showTab(["text", "files", "qr", "colour", "calendar"].includes(saved) ? saved : "text");
  textChanged();
  setColour(rgb);
  drawCalendar();
  if ("serviceWorker" in navigator && window.self === window.top) navigator.serviceWorker.register("sw.js").catch(() => {});
}
