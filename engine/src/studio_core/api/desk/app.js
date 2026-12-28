import {
  $,
  audio,
  context,
  element,
  get,
  notice,
  playBuffer,
  post,
  seconds,
  waveform,
} from "./common.js";
import { initMixer, stopMix, importAudio } from "./mixer.js";

let sounds = [],
  current,
  buffer,
  start,
  end,
  left,
  right,
  playing;
let root = 60,
  bottom = 48,
  selected = 0,
  bank = 0,
  revision = 0;
let pads = [],
  kits = JSON.parse(localStorage.getItem("desk-kits") || "{}");
const cached = new Map();
const voices = new Map();
const noteNames = [
  "C",
  "C#",
  "D",
  "D#",
  "E",
  "F",
  "F#",
  "G",
  "G#",
  "A",
  "A#",
  "B",
];
const noteName = (midi) => noteNames[midi % 12] + (Math.floor(midi / 12) - 1);
function soundLabel(item) {
  if (item.source === "freepats")
    return "Xylophone " + item.name.replace("_", " · ");
  if (item.source === "our-song-kit")
    return "Piano " + item.name.split("_").pop();
  if (item.source === "weresax")
    return "Sax " + item.name.split("_").slice(0, 3).join(" ");
  if (item.source === "My cuts" || item.sourceId) return item.name;
  return item.name
    .replace(/^\d+_/, "")
    .replaceAll("_", " ")
    .replace(/\s+/g, " ");
}
const soundById = (id) => sounds.find((item) => item.id === id);
const keys = "awsedftgyhujk";

function page(id) {
  if (location.hash !== "#" + id) history.replaceState(null, "", "#" + id);
  stop();
  stopMix();
  for (const section of document.querySelectorAll("main > section"))
    section.hidden = section.id !== id;
  for (const tab of document.querySelectorAll("[data-page]"))
    tab.classList.toggle("active", tab.dataset.page === id);
  if (id === "export") summary();
  if (id !== "studio") for (const note of voices.keys()) keyOff(note);
  if (id === "studio") draw();
  window.scrollTo(0, 0);
}
for (const tab of document.querySelectorAll("[data-page]"))
  tab.onclick = () => page(tab.dataset.page);

function sample(id) {
  if (!cached.has(id)) {
    if (cached.size >= 24) cached.delete(cached.keys().next().value);
    cached.set(
      id,
      audio("desk/samples/" + encodeURIComponent(id)).catch((error) => {
        cached.delete(id);
        throw error;
      }),
    );
  }
  return cached.get(id);
}

function renderLibrary() {
  const list = $("sounds");
  const query = $("search").value.toLowerCase().trim();
  list.replaceChildren();
  const matches = sounds.filter(
    (s) =>
      (!$("provider").value || $("provider").value === s.source) &&
      (!$("kind").value || $("kind").value === s.kind) &&
      [s.name, soundLabel(s), s.source, s.bpm, s.kind, s.kit]
        .join(" ")
        .toLowerCase()
        .includes(query),
  );
  $("count").textContent = matches.length + " sounds";
  for (const sound of matches) {
    const row = element("button", null, "sound");
    row.draggable = true;
    row.dataset.id = sound.id;
    row.classList.toggle("current", current?.id === sound.id);
    row.ondragstart = (e) => e.dataTransfer.setData("text/plain", sound.id);
    const info = element("span", null, "info");
    info.append(
      element("b", soundLabel(sound)),
      element(
        "small",
        sound.source +
          " · " +
          (sound.zones
            ? sound.kit || sound.recordings + " recordings"
            : sound.duration.toFixed(2) + "s"),
      ),
    );
    row.title = sound.name + " · " + sound.kind;
    row.append(element("span", "▶", "audition"), info);
    row.onclick = async () => {
      context.resume();
      const ready = await selectSound(sound);
      if (ready && !$("studio").hidden) play(false);
    };
    list.append(row);
  }
  if (!matches.length) list.append(element("p", "No matching sounds."));
}

async function refresh() {
  sounds = await get("desk/samples");
  for (const [id, prop] of [
    ["provider", "source"],
    ["kind", "kind"],
  ]) {
    const menu = $(id);
    const value = menu.value;
    menu.length = 1;
    for (const v of [...new Set(sounds.map((s) => s[prop]))].sort())
      menu.add(new Option(v === "Acoustic" ? "Pitched" : v, v));
    menu.value = value;
  }
  renderLibrary();
}
for (const id of ["search", "provider", "kind"]) $(id).oninput = renderLibrary;

async function selectSound(item, decoded) {
  const token = ++revision;
  for (const note of voices.keys()) keyOff(note);
  stop();
  const next = decoded || (await sample(item.id));
  if (token !== revision) return false;
  current = item;
  buffer = next;
  $("title").textContent = soundLabel(item);
  $("cents").value = "0";
  $("instrumentZip").hidden = !item.zones;
  if (item.zones) $("instrumentZip").href = "/api/desk/instruments/" + item.id;
  $("original").href = item.sourceId
    ? "/api/sources/" +
      encodeURIComponent(item.sourceId) +
      "/media?download=true&asset=" +
      encodeURIComponent(item.id)
    : "/api/desk/samples/" + encodeURIComponent(item.id) + "?download=true";
  $("origin").textContent = item.sourceId
    ? "Stem · select a region"
    : item.kind + " / " + soundById(item.id).source;
  reset();
  const note = item.name.match(/(?:^|_)([A-G]#?)([0-8])(?:_|$)/);
  const settings = JSON.parse(
    localStorage.getItem("desk-tuning-" + item.id) || "null",
  );
  const suggested = note
    ? (Number(note[2]) + 1) * 12 + noteNames.indexOf(note[1])
    : 60;
  setRoot(settings?.root ?? item.root ?? suggested);
  $("cents").value = settings?.cents ?? 0;
  hint();
  for (const row of $("sounds").children)
    row.classList.toggle("current", row.dataset.id === item.id);
  if (!$("export").hidden) summary();
  return true;
}
function openStem(song, asset, decoded) {
  page("studio");
  selectSound(
    {
      id: asset.path,
      sourceId: song.source_id,
      name: asset.meta.stem || "Full mix",
    },
    decoded,
  );
}

function selection() {
  if (!buffer) throw new Error("Choose a sound first.");
  return {
    sample: current.id,
    source: current.sourceId || null,
    name: current.name.slice(0, 100),
    start,
    end,
  };
}
function draw() {
  if (buffer) waveform($("wave"), buffer, left, right, start, end);
}
function region(a, b) {
  stop();
  start = Math.max(0, Math.min(a, buffer.duration - 0.001));
  end = Math.min(buffer.duration, Math.max(start + 0.001, b));
  $("start").value = start.toFixed(3);
  $("end").value = end.toFixed(3);
  $("length").textContent = seconds(end - start);
  hint();
  draw();
}
function reset() {
  if (!buffer) return;
  left = 0;
  right = buffer.duration;
  region(left, right);
}
$("reset").onclick = reset;
$("zoom").onclick = () => {
  if (buffer) {
    left = start;
    right = end;
    draw();
  }
};
for (const id of ["start", "end"])
  $(id).onchange = () => {
    if (!buffer) return;
    left = 0;
    right = buffer.duration;
    region(Number($("start").value), Number($("end").value));
  };
let anchor;
function at(e) {
  const box = $("wave").getBoundingClientRect();
  return (
    left +
    (right - left) *
      Math.max(0, Math.min(1, (e.clientX - box.left) / box.width))
  );
}
$("wave").onpointerdown = (e) => {
  if (!buffer) return;
  $("wave").setPointerCapture(e.pointerId);
  anchor = at(e);
};
$("wave").onpointermove = (e) => {
  if (anchor != null) region(Math.min(anchor, at(e)), Math.max(anchor, at(e)));
};
$("wave").onpointerup = (e) => {
  if (anchor != null && Math.abs(at(e) - anchor) < 0.0001)
    region(anchor, right);
  anchor = null;
};
$("wave").onpointercancel = () => (anchor = null);
new ResizeObserver(draw).observe($("wave"));

function stop() {
  playing?.stop();
  playing = null;
  $("play").textContent = "▶ Play";
  $("cursor").hidden = true;
}
function play(loop) {
  if (!buffer) return;
  stop();
  context.resume();
  const began = context.currentTime;
  const demo = current.zones?.find((z) => z.id === current.id);
  const voice = (playing = playBuffer(buffer, {
    start,
    end,
    loop,
    level: 10 ** ((demo?.gain ?? 0) / 20),
  }));
  $("play").textContent = "■ Stop";
  voice.onended = () => {
    if (playing === voice) stop();
  };
  function tick() {
    if (playing !== voice) return;
    const time = start + ((context.currentTime - began) % (end - start));
    $("cursor").hidden = time < left || time > right;
    $("cursor").style.left = ((time - left) / (right - left)) * 100 + "%";
    requestAnimationFrame(tick);
  }
  tick();
}
$("play").onclick = () =>
  playing ? stop() : play($("loop").ariaPressed === "true");
$("loop").onclick = () => {
  const loop = $("loop").ariaPressed !== "true";
  $("loop").ariaPressed = String(loop);
  if (playing) play(loop);
};
async function cut(name) {
  const settings = { root, cents: tuning() };
  const data = await (await post("desk/cuts", { ...selection(), name })).json();
  localStorage.setItem("desk-tuning-" + data.id, JSON.stringify(settings));
  $("search").value = $("kind").value = $("provider").value = "";
  await refresh();
  return data.id;
}
$("save").onclick = async () => {
  const name = prompt("Name this reusable WAV", selection().name + " cut");
  if (!name?.trim()) return;
  const id = await cut(name.trim());
  await selectSound(soundById(id));
  notice("Saved to My cuts.");
};

for (let i = 0; i <= 127; i++) $("root").add(new Option(noteName(i), i));
function setRoot(note) {
  root = note;
  $("root").value = note;
  // Keep the letter keys near the recorded range, especially for low basses.
  const low = current?.zones
    ? Math.min(...current.zones.map((z) => z.root)) + note - current.root
    : 0;
  bottom = Math.min(
    84,
    Math.max(0, 12 * Math.floor(note / 12) - 12, 12 * Math.round(low / 12)),
  );
  keyboard();
}
$("root").onchange = () => setRoot(Number($("root").value));
$("detect").onclick = async () => {
  const clip = selection();
  $("detect").disabled = true;
  $("pitchHint").textContent =
    "Listening to the first three seconds of the selection…";
  try {
    const result = await (await post("desk/pitch", clip)).json();
    if (
      current.id !== clip.sample ||
      start !== clip.start ||
      end !== clip.end
    ) {
      $("pitchHint").textContent = "Selection changed. Detect the note again.";
      return;
    }
    if (result.midi !== null) setRoot(result.midi);
    $("pitchHint").textContent =
      result.midi === null
        ? "No clear pitch. Select a steady note or set Root manually."
        : "Estimated " +
          noteName(root) +
          " · MIDI " +
          root +
          " · Adjust Root by ear";
  } catch (error) {
    $("pitchHint").textContent = error.message;
  } finally {
    $("detect").disabled = false;
  }
};

function tuning() {
  return Math.round(
    Math.max(-100, Math.min(100, Number($("cents").value) || 0)),
  );
}
$("cents").onchange = () => ($("cents").value = tuning());
function isInstrument() {
  return current?.zones && start === 0 && end === buffer.duration;
}

function hint() {
  $("pitchHint").textContent = isInstrument()
    ? current.kit
      ? current.kit + " · Pad " + current.pad + " · A–K shifts the pitch"
      : current.recordings +
        " recordings · A–K to play · Hold Shift for soft notes"
    : current?.zones
      ? "Playing a single cut · Full restores all recordings"
      : "Play with A W S E D F T G Y H U J K · 1–8 trigger pads";
}
function strike(midi, velocity) {
  const pitch = Math.min(127, Math.max(0, midi - root + current.root));
  const strength = Math.max(1, Math.round(velocity * 127));
  return current.zones.find(
    (z) =>
      z.lokey <= pitch &&
      pitch <= z.hikey &&
      z.lovel <= strength &&
      strength <= z.hivel,
  );
}

// An unplayed note may still be decoding when the key is released or retriggered.
async function keyOn(midi, velocity = 1) {
  if (!buffer) return;
  context.resume();
  keyOff(midi);
  const token = {};
  voices.set(midi, token);
  $("key" + midi)?.classList.add("pressed");
  const zone = isInstrument() ? strike(midi, velocity) : null;
  const delta = midi - root + (zone ? current.root - zone.root : 0);
  const options = {
    rate: 2 ** ((delta + (tuning() + (zone?.tune ?? 0)) / 100) / 12),
    level: velocity * 10 ** ((zone?.gain ?? 0) / 20),
    ...(zone ? {} : { start, end }),
  };
  try {
    const decoded = zone ? await sample(zone.id) : buffer;
    if (voices.get(midi) !== token) return;
    token.voice = playBuffer(decoded, options);
    token.voice.onended = () => {
      if (voices.get(midi) === token) keyOff(midi, false);
    };
  } catch (error) {
    if (voices.get(midi) === token) keyOff(midi);
    notice(error.message, true);
  }
}
function keyOff(midi, release = true) {
  const voice = voices.get(midi)?.voice;
  if (release) voice?.release();
  voices.delete(midi);
  $("key" + midi)?.classList.remove("pressed");
}
function keyboard() {
  for (const midi of voices.keys()) keyOff(midi);
  if (isInstrument()) {
    // Prime the computer keyboard range. Leave distant notes on demand.
    const near = current.zones.filter(
      (z) =>
        z.lokey <= bottom + 12 - root + current.root &&
        z.hikey >= bottom - root + current.root,
    );
    for (const zone of near) sample(zone.id).catch(() => {});
  }
  $("keys").replaceChildren();
  $("range").textContent = noteName(bottom) + " – " + noteName(bottom + 36);
  let white = 0;
  for (let i = 0; i < 37; i++) {
    const note = bottom + i;
    const black = noteName(note).includes("#");
    const key = element(
      "button",
      keys[i]?.toUpperCase() || (note % 12 === 0 ? noteName(note) : ""),
      "key",
    );
    key.id = "key" + note;
    key.title = noteName(note) + " · MIDI " + note;
    key.setAttribute("aria-label", key.title);
    key.classList.toggle("black", black);
    key.classList.toggle("root", note === root);
    key.style.width = ((black ? 0.64 : 1) / 22) * 100 + "%";
    key.style.left = ((white - (black ? 0.32 : 0)) / 22) * 100 + "%";
    if (!black) white++;
    key.onpointerdown = (e) => {
      key.setPointerCapture(e.pointerId);
      keyOn(note, e.shiftKey ? 0.55 : 1);
    };
    key.onlostpointercapture = () => keyOff(note);
    key.onclick = (e) => {
      if (e.detail === 0) keyOn(note);
    };
    $("keys").append(key);
  }
}
$("octDown").onclick = () => {
  bottom = Math.max(0, bottom - 12);
  keyboard();
};
$("octUp").onclick = () => {
  bottom = Math.min(84, bottom + 12);
  keyboard();
};

function choose(index) {
  selected = index;
  $("assign").textContent = "Assign to pad " + (index + 1);
  for (const pad of $("pads").children)
    pad.classList.toggle("selected", +pad.dataset.pad === index);
}
function assign(index, id) {
  $("kits").value = "";
  pads[index] = id;
  localStorage.setItem("desk-pads", JSON.stringify(pads));
  renderPads();
  choose(index);
}
async function hit(index, velocity = 1) {
  context.resume();
  choose(index);
  const id = pads[index];
  if (!id) return;
  const node = $("pad" + index);
  node?.classList.add("pressed");
  setTimeout(() => node?.classList.remove("pressed"), 130);
  const hitZone = soundById(id)?.zones?.find((z) => z.id === id);
  playBuffer(await sample(id), {
    level: velocity * 10 ** ((hitZone?.gain ?? 0) / 20),
  });
}
function renderPads() {
  $("pads").replaceChildren();
  $("bankA").ariaPressed = String(bank === 0);
  $("bankB").ariaPressed = String(bank === 1);
  for (const n of [4, 5, 6, 7, 0, 1, 2, 3]) {
    const index = n + bank * 8;
    const item = soundById(pads[index]);
    const pad = element("button", null, "pad");
    pad.id = "pad" + index;
    pad.dataset.pad = index;
    pad.classList.toggle("empty", !item);
    // Decode short hits ahead of the first tap to keep finger drumming responsive.
    if (item && item.duration < 12)
      sample(item.id).catch(() => pad.classList.add("empty"));
    const header = element("span", "PAD " + (index + 1));
    header.append(element("small", "[" + (n + 1) + "]"));
    pad.append(
      header,
      element(
        "b",
        item ? soundLabel(item) : pads[index] ? "Missing sound" : "Drop sound",
      ),
    );
    pad.title = item?.name || "Click to select or drag a sound here";
    pad.onpointerdown = () => hit(index);
    pad.onclick = (e) => {
      if (e.detail === 0) hit(index);
    };
    pad.ondragover = (e) => {
      e.preventDefault();
      pad.classList.add("over");
    };
    pad.ondragleave = () => pad.classList.remove("over");
    pad.ondrop = (e) => {
      e.preventDefault();
      pad.classList.remove("over");
      const id = e.dataTransfer.getData("text/plain");
      if (soundById(id)) {
        assign(index, id);
        hit(index);
      }
    };
    $("pads").append(pad);
  }
  choose(selected);
}
function switchBank(next) {
  bank = next;
  selected = bank * 8;
  renderPads();
}
$("bankA").onclick = () => switchBank(0);
$("bankB").onclick = () => switchBank(1);
$("assign").onclick = async () => {
  const index = selected;
  const clip = selection();
  const id =
    clip.source || start > 0 || end < buffer.duration
      ? await cut(clip.name + " cut")
      : current.id;
  assign(index, id);
  notice("Assigned to pad " + (index + 1));
};
$("clear").onclick = () => assign(selected, null);
function kitMenu() {
  $("kits").length = 1;
  for (const name of Object.keys(kits)) $("kits").add(new Option(name, name));
}
$("store").onclick = () => {
  const name = prompt("Kit name")?.trim();
  if (!name) return;
  if (Object.hasOwn(kits, name) && !confirm("Replace this saved kit?")) return;
  kits = { ...kits, [name]: pads.slice() };
  localStorage.setItem("desk-kits", JSON.stringify(kits));
  kitMenu();
  notice("Saved in this browser.");
};
$("kits").onchange = () => {
  if (!$("kits").value) return;
  pads = kits[$("kits").value].slice();
  localStorage.setItem("desk-pads", JSON.stringify(pads));
  switchBank(0);
  $("kits").blur();
};

window.addEventListener("keydown", (e) => {
  if (
    e.repeat ||
    e.ctrlKey ||
    e.altKey ||
    e.metaKey ||
    $("studio").hidden ||
    $("add").open ||
    ["INPUT", "TEXTAREA", "SELECT"].includes(e.target.tagName)
  )
    return;
  const offset = keys.indexOf(e.key.toLowerCase());
  if (offset >= 0) keyOn(bottom + offset, e.shiftKey ? 0.55 : 1);
  if (/^[1-8]$/.test(e.key)) hit(bank * 8 + Number(e.key) - 1);
  if (e.code === "Space") {
    e.preventDefault();
    $("play").click();
  }
});
window.addEventListener("keyup", (e) => {
  const offset = keys.indexOf(e.key.toLowerCase());
  if (offset >= 0) keyOff(bottom + offset);
});
window.addEventListener("blur", () => {
  for (const note of voices.keys()) keyOff(note);
});
$("midi").onclick = async () => {
  if (!navigator.requestMIDIAccess)
    return notice("Open Sample desk in Chrome or Edge to use USB MIDI.", true);
  const access = await navigator.requestMIDIAccess();
  function connect() {
    $("midi").textContent = access.inputs.size
      ? "MIDI connected"
      : "Waiting for MIDI";
    for (const input of access.inputs.values())
      input.onmidimessage = ({ data }) => {
        const [status, note, value] = data;
        const down = (status & 240) === 144 && value > 0;
        if (![128, 144].includes(status & 240)) return;
        if ((status & 15) === 9 && note >= 36 && note <= 51) {
          if (down) {
            switchBank(note >= 44 ? 1 : 0);
            hit(note - 36, value / 127);
          }
        } else if (down) keyOn(note, value / 127);
        else keyOff(note);
      };
  }
  connect();
  access.onstatechange = connect;
  notice(
    "Pads use MIDI channel 10, notes 36–51. Other channels play the instrument.",
  );
};

function summary() {
  $("includeTone").checked = Boolean(current && end - start <= 60);
  const assigned = pads.filter(Boolean);
  const duration = assigned.reduce(
    (total, id) => total + (soundById(id)?.duration || 0),
    0,
  );
  $("capacity").textContent =
    assigned.length +
    " pads · " +
    duration.toFixed(2) +
    "s of ~7.38s" +
    (duration > (81344 * 2) / 22050 ? " · Over capacity" : "");
  const describe = () => {
    $("dawSummary").textContent =
      assigned.length +
      " pads" +
      (current && $("includeTone").checked ? " + " + soundLabel(current) : "");
  };
  $("includeTone").onchange = describe;
  describe();
  $("toneSummary").textContent = current
    ? noteName(root) + " · MIDI " + root + " · " + seconds(end - start)
    : "Choose a sound first";
}
for (const button of document.querySelectorAll("[data-target]"))
  button.onclick = async () => {
    button.disabled = true;
    try {
      const target = button.dataset.target;
      const include =
        target === "instrument" ||
        (target === "daw" && $("includeTone").checked);
      const instrument = current && include ? selection() : null;
      const response = await post("desk/export/" + target, {
        pads,
        instrument,
        root_note: root,
        cents: tuning(),
        fit: $("fit").checked,
      });
      const link = element("a");
      link.href = URL.createObjectURL(await response.blob());
      link.download = response.headers.get("content-disposition").split('"')[1];
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 60000);
    } finally {
      button.disabled = false;
    }
  };
async function releases() {
  for (const project of await get("desk/firmware")) {
    const row = element("div", null, "release");
    const title = element("a", project.name + " " + project.version);
    title.href = project.page;
    title.target = "_blank";
    title.rel = "noopener";
    const files = element("div", null, "group");
    for (const file of project.files) {
      const link = element(
        "a",
        file.name.endsWith(".html") ? "Editor" : "Firmware",
      );
      link.href =
        "/api/desk/firmware/file?name=" + encodeURIComponent(file.name);
      link.title = file.name + " · SHA-256 " + file.sha256;
      files.append(link);
    }
    row.append(title, element("span", project.role), files);
    $("firmware").append(row);
  }
}

// Only these Sample Desk preferences are portable. Audio travels in the workspace.
$("backupDesk").onclick = () => {
  const tuning = {};
  for (const item of sounds) {
    const value = localStorage.getItem("desk-tuning-" + item.id);
    if (value) tuning[item.id] = JSON.parse(value);
  }
  const snapshot = {
    version: 1,
    pads,
    kits: JSON.parse(localStorage.getItem("desk-kits") || "{}"),
    tuning,
  };
  const link = document.createElement("a");
  link.href = URL.createObjectURL(
    new Blob([JSON.stringify(snapshot, null, 2)], { type: "application/json" }),
  );
  link.download = "Sample Desk settings.json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
};
$("restoreDesk").onclick = () => $("deskFile").click();
$("deskFile").onchange = async (e) => {
  const file = e.target.files[0];
  e.target.value = "";
  if (!file) return;
  try {
    if (file.size > 2_000_000) throw new Error("Settings file is too large.");
    const data = JSON.parse(await file.text());
    const validPads = (row) =>
      Array.isArray(row) &&
      row.length === 16 &&
      row.every(
        (id) => id === null || (typeof id === "string" && id.length <= 255),
      );
    const record = (obj) =>
      obj && typeof obj === "object" && !Array.isArray(obj);
    if (
      data?.version !== 1 ||
      !validPads(data.pads) ||
      !record(data.kits) ||
      !Object.values(data.kits).every(validPads) ||
      !record(data.tuning) ||
      !Object.values(data.tuning).every(
        (t) =>
          Number.isInteger(t?.root) &&
          t.root >= 0 &&
          t.root <= 127 &&
          Number.isFinite(t.cents) &&
          Math.abs(t.cents) <= 100,
      )
    )
      throw new Error("Invalid Sample Desk settings.");
    if (
      !confirm(
        "Restore pads and merge named kits and tuning? Matching settings will be replaced.",
      )
    )
      return;
    const merged = {
      ...JSON.parse(localStorage.getItem("desk-kits") || "{}"),
      ...data.kits,
    };
    localStorage.setItem("desk-kits", JSON.stringify(merged));
    localStorage.setItem("desk-pads", JSON.stringify(data.pads));
    for (const [id, t] of Object.entries(data.tuning)) {
      if (soundById(id))
        localStorage.setItem("desk-tuning-" + id, JSON.stringify(t));
    }
    kits = { ...kits, ...merged };
    pads = data.pads;
    kitMenu();
    switchBank(0);
    if (current && !current.sourceId) await selectSound(current);
    notice("Restored settings. Missing pads need the matching audio files.");
  } catch (error) {
    notice(error.message, true);
  }
};

initMixer(openStem);
importAudio(page);
releases();
await refresh();
const starter = [
  "04_Tr-8 Kick 01",
  "A-LinnBD_1",
  "05_Tr-8 Snare 01",
  "VPFX - Ah 1",
  "A-LinnHH_1",
  "06_Tr-8 Open Hat 03",
  "A-LinnPerc1",
  "05_dd6_hit_19",
  "02_dd6_snare_10",
  "01_dd6_kick_04",
  "03_dd6_hh_15",
  "05_triangle__long_decrescendo_roll",
  "VPFX - Ah 2",
  "04_tambourine__025_forte_hand",
  "03_bass-drum__025_forte_bass-drum-mallet",
  "06_agogo-bells__025_mezzo-forte_struck-singly",
];
const presetKits = {};
for (const sound of sounds) {
  if (!sound.kit) continue;
  presetKits[sound.kit] ??= Array(16).fill(null);
  presetKits[sound.kit][sound.pad - 1] = sound.id;
}
kits = {
  ...presetKits,
  "Starter pads": starter.map(
    (name) => sounds.find((s) => s.name === name)?.id || null,
  ),
  ...kits,
};
pads =
  JSON.parse(localStorage.getItem("desk-pads") || "null") ||
  (kits["Starter pads"].some(Boolean)
    ? kits["Starter pads"]
    : (kits["Acoustic Drums"] ?? kits["Starter pads"])
  ).slice();
kitMenu();
renderPads();
keyboard();
const initial =
  sounds.find((s) => s.name === "Spanish Classical Guitar") ||
  sounds.find((s) => s.name === "C4_ff") ||
  sounds[0];
if (initial) await selectSound(initial);

function openLinkedPage() {
  const requested = location.hash.slice(1);
  if (["studio", "mixer", "export"].includes(requested)) page(requested);
}
window.addEventListener("hashchange", openLinkedPage);
openLinkedPage();
