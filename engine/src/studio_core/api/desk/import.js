export function videoUrl(input) {
  const url = new URL(input);
  const path = url.pathname.split("/");
  let id;
  if (url.hostname === "youtu.be") id = path[1];
  if (
    [
      "youtube.com",
      "www.youtube.com",
      "m.youtube.com",
      "music.youtube.com",
    ].includes(url.hostname)
  ) {
    if (url.pathname === "/watch") id = url.searchParams.get("v");
    if (["shorts", "embed", "live"].includes(path[1])) id = path[2];
  }
  if (
    !["https:", "http:"].includes(url.protocol) ||
    !/^[a-zA-Z0-9_-]{11}$/.test(id || "")
  ) {
    throw new Error("Paste a link to one YouTube video.");
  }
  return "https://www.youtube.com/watch?v=" + id;
}
