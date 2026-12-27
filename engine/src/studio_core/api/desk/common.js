export const $ = (id) => document.getElementById(id);
export const context = new AudioContext({
  sampleRate: 44100,
  latencyHint: "interactive",
});
export const output = context.createGain();
output.gain.value = 0.64;
output.connect(context.destination);
export const seconds = (n) => n.toFixed(3) + "s";

let timer;
export function notice(text, error = false) {
  $("notice").textContent = text;
  $("notice").hidden = false;
  $("notice").classList.toggle("error", error);
  clearTimeout(timer);
  timer = setTimeout(() => ($("notice").hidden = true), error ? 8500 : 3200);
}
window.addEventListener("unhandledrejection", (e) =>
  notice(e.reason.message || String(e.reason), true),
);

export async function request(path, options = {}) {
  const res = await fetch("/api/" + path, options);
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    const detail = Array.isArray(data.detail)
      ? data.detail.map((d) => d.msg).join(", ")
      : data.detail;
    const error = new Error(detail || res.statusText);
    error.status = res.status;
    throw error;
  }
  return res;
}
export async function get(path) {
  return (await request(path)).json();
}
export function post(path, data) {
  return request(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
}
export async function audio(path) {
  return context.decodeAudioData(await (await request(path)).arrayBuffer());
}
export function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text != null) node.textContent = text;
  if (className) node.className = className;
  return node;
}
export function playBuffer(
  buffer,
  {
    start = 0,
    end = buffer.duration,
    loop = false,
    rate = 1,
    level = 1,
    when = 0,
    bus = output,
  } = {},
) {
  const voice = context.createBufferSource();
  const gain = context.createGain();
  gain.gain.value = level;
  voice.buffer = buffer;
  voice.playbackRate.value = rate;
  voice.connect(gain).connect(bus);
  voice.release = () => {
    const now = context.currentTime;
    gain.gain.setValueAtTime(level, now);
    gain.gain.exponentialRampToValueAtTime(0.00001, now + 0.12);
    voice.stop(now + 0.12);
  };
  voice.loop = loop;
  voice.loopStart = start;
  voice.loopEnd = end;
  if (loop) voice.start(when, start);
  else voice.start(when, start, end - start);
  return voice;
}

// One peak per display column. The moving playhead is drawn separately.
export function waveform(
  canvas,
  buffer,
  left = 0,
  right = buffer.duration,
  start = left,
  end = right,
  color = "#ff945e",
) {
  const scale = devicePixelRatio || 1;
  const width = (canvas.width = Math.round(canvas.clientWidth * scale));
  const height = (canvas.height = Math.round(canvas.clientHeight * scale));
  if (!width || !height) return;
  const ctx = canvas.getContext("2d");
  const pos = (time) => ((time - left) * width) / (right - left);
  const selected = pos(start),
    finish = pos(end);
  ctx.fillStyle = "#20251f";
  ctx.fillRect(0, 0, width, height);
  ctx.fillStyle = "#343c32";
  ctx.fillRect(selected, 0, finish - selected, height);
  const channel = buffer.getChannelData(0);
  const stride = ((right - left) * buffer.sampleRate) / width;
  const bars = [];
  let peak = 0.02;
  const bar = Math.max(2, Math.round(3 * scale));
  for (let x = 0; x < width; x += bar) {
    let value = 0;
    const first = Math.floor(left * buffer.sampleRate + x * stride);
    const last = Math.min(channel.length, Math.ceil(first + stride * bar));
    for (let j = first; j < last; j++)
      value = Math.max(value, Math.abs(channel[j]));
    peak = Math.max(value, peak);
    bars.push(value);
  }
  bars.forEach((v, i) => {
    const x = i * bar;
    ctx.fillStyle = x >= selected && x < finish ? color : "#737c70";
    const h = Math.max(2, (height * 0.84 * v) / peak);
    ctx.fillRect(x, (height - h) / 2, bar - scale, h);
  });
  if (canvas.id === "wave") {
    ctx.fillStyle = "#ffb890";
    for (const x of [selected, finish])
      ctx.fillRect(Math.min(width - 2 * scale, x), 0, 2 * scale, height);
  }
}
