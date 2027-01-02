"""Loop / song generation.

ACE-Step via ComfyUI (`backend=acestep`) or MiniMax Music 3
(`backend=music3`, isolated venv or SGLang HTTP). See
`studio_core/music3/README.md`.
"""

import json
import time
import uuid
from io import BytesIO
from pathlib import Path

import httpx

from studio_core.config import get_settings
from studio_core.library import (
    add_asset,
    get_or_create_manifest,
    shared_path,
    store_original,
    validate_path_component,
)
from studio_core.logging import get_logger
from studio_core.models import AssetKind, GenerateRequest

logger = get_logger("generate")

FIXTURE_DIR = Path(__file__).resolve().parents[2] / "fixtures"
WORKFLOW_FILE = FIXTURE_DIR / "acestep_workflow.api.json"


def _load_workflow() -> dict:
    if not WORKFLOW_FILE.is_file():
        from studio_core.comfyui_paths import ace_step_blueprint_path, resolve_comfyui_root

        root = resolve_comfyui_root()
        blueprint = ace_step_blueprint_path()
        extra = ""
        if blueprint:
            extra = f"\nComfyUI blueprint: {blueprint}\nOpen it → Save (API Format) → {WORKFLOW_FILE}"
        elif root:
            extra = f"\nComfyUI root: {root}"
        raise FileNotFoundError(
            f"ACE-Step workflow fixture not found: {WORKFLOW_FILE}{extra}"
        )
    return json.loads(WORKFLOW_FILE.read_text(encoding="utf-8"))


def _inject_params(workflow: dict, req: GenerateRequest) -> dict:
    """Inject prompt, duration, and seed into the workflow nodes.

    This is best-effort: we look for nodes with known ACE-Step field names.
    The exact keys depend on the captured fixture. Adjust once real fixture exists.
    """
    for _node_id, node in workflow.items():
        inputs = node.get("inputs", {})
        if "prompt" in inputs or "text" in inputs:
            if "prompt" in inputs:
                inputs["prompt"] = req.prompt
            if "text" in inputs:
                inputs["text"] = req.prompt
        if "duration" in inputs:
            inputs["duration"] = req.duration
        if "seed" in inputs and req.seed is not None:
            inputs["seed"] = req.seed
    return workflow


def generate(
    req: GenerateRequest,
    *,
    force: bool = False,
    poll_interval: float = 2.0,
    timeout: float = 300.0,
) -> Path:
    """Generate audio, then optionally ingest it as a new source.

    ``backend=acestep`` (default): ACE-Step via ComfyUI.
    ``backend=music3``: MiniMax Music 3 (isolated venv or SGLang HTTP).
    """
    backend = (req.backend or "acestep").strip().lower()
    if backend == "music3":
        from studio_core.generate_music3 import generate_music3

        path = generate_music3(req, force=force)
    elif backend in {"acestep", "ace-step", "comfyui"}:
        path = generate_acestep(
            req, force=force, poll_interval=poll_interval, timeout=timeout
        )
    else:
        raise ValueError(f"Unknown generate backend '{req.backend}' (use acestep or music3)")

    if req.ingest:
        from studio_core.ingest import ingest

        ingest(path, force=force)
    return path


def generate_acestep(
    req: GenerateRequest,
    *,
    force: bool = False,
    poll_interval: float = 2.0,
    timeout: float = 300.0,
) -> Path:
    """Submit an ACE-Step generation to ComfyUI, wait for result, save to loops/.

    Returns the path to the generated audio file.
    """
    settings = get_settings()
    base = settings.comfyui_base_url.rstrip("/")

    workflow = _load_workflow()
    workflow = _inject_params(workflow, req)

    client_id = uuid.uuid4().hex
    payload = {"prompt": workflow, "client_id": client_id}

    audio_extensions = {".wav", ".mp3", ".ogg", ".flac", ".m4a", ".opus"}
    with httpx.Client(timeout=30.0) as client:
        # Queue the prompt
        logger.info("Submitting generate prompt to ComfyUI: %s", req.prompt[:80])
        resp = client.post(f"{base}/prompt", json=payload)
        resp.raise_for_status()
        result = resp.json()
        prompt_id = validate_path_component(result["prompt_id"], label="prompt ID")
        logger.info("Queued prompt_id=%s", prompt_id)

        # Poll /history until done
        start = time.monotonic()
        outputs: dict = {}
        while time.monotonic() - start < timeout:
            time.sleep(poll_interval)
            hist_resp = client.get(f"{base}/history/{prompt_id}")
            hist_resp.raise_for_status()
            hist = hist_resp.json()

            if prompt_id in hist:
                prompt_result = hist[prompt_id]
                status = prompt_result.get("status", {})
                if status.get("status_str") in {"error", "failed"}:
                    raise RuntimeError(f"ComfyUI failed to render prompt {prompt_id}")
                # Older servers may omit status entirely. An explicit in-progress
                # response can already include preview outputs.
                if status.get("completed") is True or (not status and "outputs" in prompt_result):
                    outputs = prompt_result.get("outputs", {})
                    break
        else:
            raise TimeoutError(
                f"ComfyUI did not complete prompt {prompt_id} within {timeout}s"
            )

        # Find audio outputs and download via /view
        audio_files: list[Path] = []
        for _node_id, node_out in outputs.items():
            for file_info in node_out.get("audio", []) + node_out.get("images", []):
                filename = validate_path_component(file_info.get("filename", ""), label="output")
                if Path(filename).suffix.lower() not in audio_extensions:
                    continue
                subfolder = file_info.get("subfolder", "")
                file_type = file_info.get("type", "output")

                view_resp = client.get(
                    f"{base}/view",
                    params={
                        "filename": filename,
                        "subfolder": subfolder,
                        "type": file_type,
                    },
                )
                view_resp.raise_for_status()

                if not view_resp.content:
                    raise RuntimeError("ComfyUI returned empty audio")
                safe_name = f"gen_{prompt_id[:8]}_{filename}"
                destination = shared_path("loops", safe_name, settings)
                out_path = store_original(BytesIO(view_resp.content), destination)
                audio_files.append(out_path)
                logger.info("Downloaded → %s", out_path)

    if not audio_files:
        raise RuntimeError(f"No audio files found in ComfyUI output for {prompt_id}")

    # Update manifest if source_id given
    if req.source_id:
        manifest = get_or_create_manifest(req.source_id, settings=settings)
        for af in audio_files:
            manifest = add_asset(
                manifest,
                AssetKind.LOOP,
                af,
                meta={"prompt": req.prompt, "duration": req.duration},
                settings=settings,
            )

    return audio_files[0]
