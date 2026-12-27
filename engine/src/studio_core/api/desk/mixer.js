import {
  $,
  audio,
  context,
  element,
  get,
  notice,
  output,
  playBuffer,
  post,
  request,
  waveform,
} from "./common.js";
import { videoUrl } from "./import.js";

let library = [],
  tracks = [],
  offset = 0,
  began = null,
  duration = 0,
  version = 0;
let openStem;
const clock = (t) =>
  Math.floor(t / 60) + ":" + String(Math.floor(t % 60)).padStart(2, "0");
const position = () =>
  began === null ? offset : offset + Math.max(0, context.currentTime - began);

function updatePosition() {
  const time = position();
  $("clock").textContent = clock(time) + " / " + clock(duration);
  for (const track of tracks) {
    track.cursor.style.left = (duration ? (100 * time) / duration : 0) + "%";
  }
}
let animation;
function tick() {
  if (began === null) return;
  if (position() >= duration) {
    stopMix(0);
    return;
  }
  updatePosition();
  animation = requestAnimationFrame(tick);
}
export function stopMix(to = position()) {
  cancelAnimationFrame(animation);
  for (const track of tracks) track.voice?.stop();
  began = null;
  offset = to;
  $("mixPlay").textContent = "▶ Play";
  updatePosition();
}
function playMix() {
  if (!duration || tracks.some((t) => !t.buffer)) return;
  context.resume();
  if (offset >= duration) offset = 0;
  began = context.currentTime + 0.04;
  for (const t of tracks) {
    if (offset < t.buffer.duration)
      t.voice = playBuffer(t.buffer, {
        start: offset,
        when: began,
        bus: t.gain,
      });
  }
  $("mixPlay").textContent = "Ⅱ Pause";
  tick();
}
function mix() {
  const solo = tracks.some((t) => t.solo);
  for (const t of tracks) {
    const audible = !t.mute && (!solo || t.solo);
    t.gain.gain.setTargetAtTime(audible ? 1 : 0, context.currentTime, 0.004);
    t.row.classList.toggle("off", !audible);
    t.muteButton.ariaPressed = String(t.mute);
    t.soloButton.ariaPressed = String(t.solo);
  }
}
function reset() {
  const hasStems = tracks.some((t) => t.asset.kind === "stem");
  for (const t of tracks) {
    t.mute =
      hasStems &&
      (t.asset.kind !== "stem" || Boolean(t.asset.meta.parent_stem));
    t.solo = false;
  }
  mix();
}
function rowFor(song, asset, i) {
  const row = element("div", null, "stem");
  const href =
    "sources/" +
    encodeURIComponent(song.source_id) +
    "/media?asset=" +
    encodeURIComponent(asset.path);
  const label = (asset.meta.stem || "Full mix").replaceAll("_", " ");
  const controls = element("div", null, "group");
  const muteButton = element("button", "M");
  const soloButton = element("button", "S");
  muteButton.title = "Mute " + label;
  soloButton.title = "Solo " + label;
  const title = element("b", label);
  title.style.width = "100%";
  title.style.textTransform = "capitalize";
  controls.append(title, muteButton, soloButton);
  const canvas = element("canvas");
  const wrapper = element("div", null, "wavebox");
  wrapper.style.margin = "0";
  const cursor = element("div", null, "mixCursor");
  wrapper.append(canvas, cursor);
  const gain = context.createGain();
  gain.connect(output);
  const t = { row, asset, gain, canvas, cursor, muteButton, soloButton, href };
  muteButton.onclick = () => {
    t.mute = !t.mute;
    mix();
  };
  soloButton.onclick = () => {
    t.solo = !t.solo;
    if (t.solo) t.mute = false;
    mix();
  };
  const actions = element("div", null, "group");
  const edit = element("button", "Edit");
  edit.disabled = true;
  edit.onclick = () => openStem(song, asset, t.buffer);
  const save = element("a", "WAV");
  save.href = "/api/" + href + "&download=true";
  actions.append(edit, save);
  row.append(controls, wrapper, actions);
  $("mixerRows").append(row);
  canvas.onclick = (e) => {
    const running = began !== null;
    stopMix((duration * e.offsetX) / canvas.clientWidth);
    if (running) playMix();
  };
  const colors = [
    "#f6cb95",
    "#ff884d",
    "#99d9bd",
    "#cab7ff",
    "#e4db8c",
    "#9ad8ff",
    "#ffb0b7",
  ];
  t.draw = () => {
    if (t.buffer)
      waveform(
        canvas,
        t.buffer,
        0,
        duration,
        0,
        duration,
        colors[i % colors.length],
      );
  };
  t.ready = async () => {
    t.buffer = await audio(href);
    edit.disabled = false;
  };
  return t;
}

async function loadSong() {
  const token = ++version;
  stopMix(0);
  duration = 0;
  for (const t of tracks) t.gain.disconnect();
  tracks = [];
  $("mixerRows").replaceChildren();
  $("mixPlay").disabled = true;
  const song = library.find((s) => s.source_id === $("songs").value);
  if (!song) {
    $("mixStatus").textContent = "Choose a song to load its waveforms.";
    return;
  }
  const assets = song.assets.filter(
    (a) => ["audio", "stem"].includes(a.kind) && /\.wav$/i.test(a.path),
  );
  const original = song.assets.find((a) => a.kind === "source");
  if (original) {
    const link = element(
      "a",
      "Download original " + original.path.split(".").pop().toUpperCase(),
    );
    link.href =
      "/api/sources/" +
      encodeURIComponent(song.source_id) +
      "/media?download=true&asset=" +
      encodeURIComponent(original.path);
    $("mixerRows").append(link);
  }
  tracks = assets.map((a, i) => rowFor(song, a, i));
  reset();
  const group = tracks;
  $("mixStatus").textContent = "Decoding " + group.length + " tracks…";
  for (let i = 0; i < group.length; i += 2) {
    const results = await Promise.allSettled(
      group.slice(i, i + 2).map((t) => t.ready()),
    );
    if (version !== token) return;
    for (const [j, result] of results.entries()) {
      const t = group[i + j];
      if (result.status === "rejected") {
        t.row.remove();
        continue;
      }
      duration = Math.max(duration, t.buffer.duration);
      t.draw();
    }
  }
  tracks = group.filter((t) => t.buffer);
  reset();
  for (const t of tracks) t.draw();
  updatePosition();
  $("mixPlay").disabled = !duration;
  $("mixStatus").textContent =
    tracks.length !== group.length
      ? "Some files could not load. Loaded " +
        tracks.length +
        " of " +
        group.length +
        "."
      : !tracks.length
        ? "No converted WAVs for this song."
        : "Click a waveform to seek. Solo isolates a part. Edit opens it in Studio. The full mix and extra layers start muted when stems are available.";
}
async function songs(id) {
  library = await get("sources");
  $("songs").length = 1;
  for (const song of library)
    $("songs").add(
      new Option(
        (song.original_path || song.source_id).split("/").pop(),
        song.source_id,
      ),
    );
  if (id) {
    $("songs").value = id;
    await loadSong();
  }
}
export function initMixer(edit) {
  openStem = edit;
  $("songs").onchange = loadSong;
  $("mixPlay").onclick = () => (began === null ? playMix() : stopMix());
  $("rewind").onclick = () => stopMix(0);
  $("mixReset").onclick = reset;
  new ResizeObserver(() => tracks.forEach((t) => t.draw())).observe(
    $("mixerRows"),
  );
  songs();
}
export function importAudio(page) {
  const key = "studio-extractor-job";
  $("import").onclick = () => $("add").showModal();
  $("close").onclick = () => $("add").close();
  async function follow(id, split = false) {
    localStorage.setItem(key, id);
    localStorage.setItem(key + "-split", String(split));
    $("submit").disabled = true;
    $("job").hidden = false;
    $("job").textContent = "Importing audio…";
    try {
      for (;;) {
        let job;
        try {
          job = await get("jobs/" + encodeURIComponent(id));
        } catch (e) {
          if (e.status === 404) throw e;
          $("job").textContent = "Waiting for local engine…";
          await new Promise((resolve) => setTimeout(resolve, 3000));
          continue;
        }
        if (job.status === "failed")
          throw new Error(job.error || "Could not import audio.");
        if (job.status === "completed") {
          if (split) {
            const next = await (
              await post("separate", {
                source_id: job.result.source_id,
                optimal: true,
              })
            ).json();
            split = false;
            id = next.job_id;
            localStorage.setItem(key + "-split", "false");
            localStorage.setItem(key, id);
            continue;
          }
          page("mixer");
          await songs(job.result.source_id);
          break;
        }
        $("job").textContent =
          job.command === "separate"
            ? "Separating stems…"
            : "Processing audio…";
        await new Promise((resolve) => setTimeout(resolve, 1500));
      }
    } finally {
      localStorage.removeItem(key);
      localStorage.removeItem(key + "-split");
      $("submit").disabled = false;
      $("job").hidden = true;
    }
  }
  $("extract").onsubmit = async (event) => {
    event.preventDefault();
    const file = $("local").files[0];
    const input = $("url").value.trim();
    const stems = $("stems").checked;
    if (Boolean(file) === Boolean(input))
      return alert("Choose one local file or paste one video link.");
    $("submit").disabled = true;
    try {
      let response;
      if (file) {
        const data = new FormData();
        data.append(
          "file",
          file,
          crypto.randomUUID().slice(0, 8) + "-" + file.name,
        );
        response = await request("ingest", { method: "POST", body: data });
      } else {
        response = await post("fetch", {
          url: videoUrl(input),
          separate_stems: stems,
          analyze_tempo: false,
          identify_stems: false,
        });
      }
      const { job_id } = await response.json();
      $("add").close();
      $("extract").reset();
      await follow(job_id, Boolean(file) && stems);
    } catch (error) {
      if ($("add").open) alert(error.message);
      else notice(error.message, true);
    } finally {
      $("submit").disabled = false;
    }
  };
  const pending = localStorage.getItem(key);
  if (pending) follow(pending, localStorage.getItem(key + "-split") === "true");
}
