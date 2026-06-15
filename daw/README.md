# DAW Bridge

Configuration and setup for controlling Ableton from chat (MCP) and using neural instrument plugins.

## Prerequisites

- Ableton Live 11+ (Suite recommended for Max for Live)
- studio-core engine running on the Windows box
- Shared folder accessible on both machines via Tailscale
- **Cursor** (or any MCP-capable client) with your preferred model — Claude, Gemini, etc. API keys live in **Cursor**, not in studio-core

## AI assistant setup (Cursor + MCP)

This is how you get "help with any task" — not ComfyUI.

1. In **Cursor → Settings → Models**, add your Anthropic / Google / OpenAI API keys (or use Cursor's built-in models).
2. Add MCP servers in **Cursor → MCP** (or `.cursor/mcp.json`):
   - **ableton-mcp** — arrangement control in Live
   - **studio-core** (optional) — run engine jobs from the same chat

Example `~/.cursor/mcp.json` fragment (paths vary by install):

```json
{
  "mcpServers": {
    "ableton": {
      "command": "ableton-mcp",
      "args": ["serve"]
    },
    "studio-core": {
      "command": "uv",
      "args": ["run", "uvicorn", "daw.mcp.server:app", "--host", "127.0.0.1", "--port", "8100"],
      "cwd": "/path/to/music-app"
    }
  }
}
```

Then in Cursor you can say things like:
- "Separate the drums from `D:/studio-shared/sources/song.mp3` and tell me where the stems are"
- "Set Ableton to 94 BPM and add a snare on 2 and 4 for 8 bars"

ComfyUI is **not** involved in any of that — only when you explicitly ask to generate a new loop via ACE-Step.

## Setup Checklist

### 1. Shared Folder in Ableton

Add `<STUDIO_SHARED_ROOT>` to Ableton's **Places** browser (left sidebar):
1. Open Ableton → Preferences → Library
2. Click "Browse" next to User Library or use the sidebar "Add Folder" feature
3. Point it to the shared root (e.g. `D:\studio-shared` on Windows, or the Tailscale-mapped path on Mac)
4. New stems/loops/instruments will appear automatically, ready to drag onto tracks

### 2. Neural Instrument Plugins

#### DDSP-VST
- Download from [Google Magenta DDSP-VST releases](https://github.com/magenta/ddsp-vst)
- Install the VST3/AU into your plugins folder
- In Ableton: create a MIDI track → Devices → find DDSP-VST
- Load a timbre model (from `instruments/` in the shared folder or a pretrained one)
- Play via your MIDI controller — the sound comes out in the target timbre

#### Neutone + RAVE
- Install [Neutone Plugin](https://neutone.space/) (VST3/AU)
- Download RAVE models from [ACIDS RAVE model zoo](https://acids-ircam.github.io/rave_models_download) or use your custom-trained ones
- In Ableton: insert Neutone on a MIDI track, load a RAVE model
- Use the panel's **Timbre** screen to render offline transfers, or play live through Neutone

### 3. Ableton MCP Server

For chat-based arrangement control (e.g., "add horn on every other beat"):

1. Install [ableton-mcp](https://github.com/Simon-Claudel/ableton-mcp):
   ```bash
   pip install ableton-mcp
   ```
2. Install the companion Max for Live device in Ableton (see ableton-mcp docs)
3. Start the MCP server:
   ```bash
   ableton-mcp serve
   ```
4. Configure your Cursor/chat MCP settings to point to the ableton-mcp server

### 4. Engine MCP Server (Optional)

See `mcp/` folder for a small MCP server that exposes engine endpoints as tools.
This lets one chat session both arrange in Ableton and trigger engine jobs, e.g.:
- "Extract the drums from this file and load them on a new track"
- "Generate a lofi drum loop at 90 BPM and add it to track 4"

## Workflows

| Goal | Where |
|------|-------|
| Extract stems from a song | Panel → Upload → Separate |
| Get a stem's timbre on your MIDI controller | Panel → Timbre (render) → Load in DDSP-VST/Neutone |
| Generate a loop from a prompt | Panel → Generate |
| "Add horn on every other beat" | Chat (ableton-mcp) |
| "Shorten the intro to 4 bars" | Chat (ableton-mcp) |
| Manual jamming with samples | Ableton: drag stem → Simpler → Slice to MIDI → play |
