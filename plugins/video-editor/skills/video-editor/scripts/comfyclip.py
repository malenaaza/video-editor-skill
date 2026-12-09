"""Make a script's AI clips with ComfyUI on this computer (optional: only for users who chose it).

ComfyUI is never required. A user who picks it in the AI clips question (references/script.md) sets it up once,
with a text-to-video workflow they already ran in ComfyUI and exported with Workflow > Export (API).

Usage:
  python comfyclip.py check [--url URL]
        is ComfyUI running? prints its version and the GPU it uses
  python comfyclip.py setup --workflow <exported API workflow .json> [--url URL] [--prompt-node ID]
        checks the workflow, finds where the prompt goes, and saves both in ~/.video-editor/
  python comfyclip.py make <file-name> "<prompt>" [--versions 2] [--out clips] [--size 832x480] [--seed N]
        makes one clip; with --versions N, N versions named <file-name>-v1.mp4 ... to pick from
  python comfyclip.py make --script script.md [--versions 2] [--out clips] [--size 832x480]
        makes every [CLIP] line of the script that has no file in --out yet

  --config <path>   use this settings file instead of ~/.video-editor/comfyui.json

Never overwrites a file: a name that exists gets -2, -3... Uses only the Python standard library; FFmpeg turns a
clip that isn't MP4 (WebM, animated WebP, GIF) into one.
"""
import argparse
import json
import os
import random
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

DEFAULT_URL = "http://127.0.0.1:8188"
SETTINGS_DIR = os.path.join(os.path.expanduser("~"), ".video-editor")
DEFAULT_CONFIG = os.path.join(SETTINGS_DIR, "comfyui.json")
VIDEO_EXT = (".mp4", ".webm", ".mov", ".mkv", ".gif", ".webp")
# Inputs that pass the prompt along between nodes (sampler -> image-to-video node -> text encoder).
CONDITIONING_INPUTS = ("positive", "conditioning", "conditioning_to", "conditioning_1", "cond")
SEED_INPUTS = ("seed", "noise_seed")
CLIP_LINE = re.compile(r"^\s*\[CLIP\]\s*([a-z0-9][a-z0-9-]*)\s*:\s*(.+?)\s*$", re.I | re.M)


class ComfyError(Exception):
    pass


# ---- the workflow -----------------------------------------------------------------------------------------

def load_workflow(path):
    """The workflow in API format: {node id: {"class_type": ..., "inputs": {...}}}."""
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, dict) and "nodes" in data and "links" in data:
        raise ComfyError("this is the editable workflow, not the API one: in ComfyUI open it, then "
                         "Workflow > Export (API), and use that file")
    if isinstance(data, dict) and "prompt" in data and isinstance(data["prompt"], dict):
        data = data["prompt"]
    if not isinstance(data, dict) or not data or not all(
            isinstance(n, dict) and "class_type" in n and isinstance(n.get("inputs"), dict) for n in data.values()):
        raise ComfyError("not a ComfyUI API workflow: export it with Workflow > Export (API)")
    return data


def is_link(value):
    return isinstance(value, list) and len(value) == 2 and isinstance(value[0], str)


def text_nodes(wf):
    """Nodes that take the prompt as typed text."""
    return [nid for nid, n in wf.items() if isinstance(n["inputs"].get("text"), str)]


def prompt_node(wf):
    """The node that holds the positive prompt, found by following the sampler's `positive` input back to text.
    Returns (node id or None, the text nodes found), so the caller can ask when it can't tell."""
    texts = text_nodes(wf)
    found = []
    for nid, node in wf.items():
        if not is_link(node["inputs"].get("positive")):
            continue
        seen, todo = set(), [node["inputs"]["positive"][0]]
        while todo:
            cur = todo.pop()
            if cur in seen or cur not in wf:
                continue
            seen.add(cur)
            if cur in texts:
                found.append(cur)
                continue
            for key in CONDITIONING_INPUTS:
                if is_link(wf[cur]["inputs"].get(key)):
                    todo.append(wf[cur]["inputs"][key][0])
    found = sorted(set(found), key=found.index)
    if len(found) == 1:
        return found[0], texts
    if not found and len(texts) == 1:
        return texts[0], texts
    return None, texts


def output_nodes(wf):
    return [nid for nid, n in wf.items()
            if re.search(r"Save|VideoCombine|Preview", n["class_type"]) and "Image" not in n["class_type"]]


NO_WORDS = re.compile(r"^\s*(no|without)\s+\w", re.I)
SHAPE = re.compile(r"^\s*\d+\s*:\s*\d+\s*$")


def local_prompt(prompt):
    """The prompt as a local model should get it. A script's prompt ends for online generators with the shape and
    "no text, no people"; a local model reads "people" as something to show (and with speed LoRAs, cfg 1, it ignores
    the negative prompt), so those parts go. The shape comes from the workflow's size or --size instead."""
    parts = [p.strip() for p in prompt.split(",")]
    kept = [p for p in parts if p and not NO_WORDS.match(p) and not SHAPE.match(p)]
    return ", ".join(kept) if kept else prompt.strip()


def fill(wf, node, prompt, seed, size=None):
    """A copy of the workflow with this prompt, this seed on every sampler and, if asked, this size."""
    wf = json.loads(json.dumps(wf))
    if node not in wf:
        raise ComfyError(f"the saved prompt node {node} is not in the workflow: run setup again")
    wf[node]["inputs"]["text"] = prompt
    for n in wf.values():
        for key in SEED_INPUTS:
            if isinstance(n["inputs"].get(key), int):
                n["inputs"][key] = seed
        if size and isinstance(n["inputs"].get("width"), int) and isinstance(n["inputs"].get("height"), int):
            n["inputs"]["width"], n["inputs"]["height"] = size
    return wf


def parse_size(text):
    m = re.fullmatch(r"(\d+)\s*[xX]\s*(\d+)", text or "")
    if not m:
        raise ComfyError(f"size must look like 832x480, not {text!r}")
    w, h = int(m.group(1)), int(m.group(2))
    if w % 16 or h % 16:
        raise ComfyError(f"video models need sizes divisible by 16: {w}x{h} is not")
    return w, h


def script_clips(path):
    """The [CLIP] <file-name>: <prompt> lines of a script, in order."""
    with open(path, encoding="utf-8") as f:
        return [(name.lower(), prompt) for name, prompt in CLIP_LINE.findall(f.read())]


# ---- talking to ComfyUI -----------------------------------------------------------------------------------

def request(url, path, body=None, timeout=15):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url.rstrip("/") + path, data=data,
                                 headers={"Content-Type": "application/json"} if data else {})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")
        raise ComfyError(f"ComfyUI answered {e.code}: {node_errors(detail) or detail[:400]}")
    except (urllib.error.URLError, OSError) as e:
        raise ComfyError(f"ComfyUI is not answering at {url} ({getattr(e, 'reason', e)}). Start ComfyUI, "
                         "or pass the address it shows with --url")
    return raw


def node_errors(text):
    """ComfyUI's validation errors in one readable line (a missing model is the usual one)."""
    try:
        data = json.loads(text)
    except ValueError:
        return None
    parts = [data.get("error", {}).get("message", "")] if isinstance(data.get("error"), dict) else []
    for nid, err in (data.get("node_errors") or {}).items():
        for e in err.get("errors", []):
            parts.append(f"node {nid} ({err.get('class_type', '?')}): {e.get('message', '')} {e.get('details', '')}")
    return "; ".join(p.strip() for p in parts if p.strip()) or None


def check(url):
    stats = json.loads(request(url, "/system_stats"))
    version = stats.get("system", {}).get("comfyui_version", "unknown version")
    devices = [f"{d.get('name', '?')} ({round(d.get('vram_total', 0) / 1024 ** 3, 1)} GB)"
               for d in stats.get("devices", [])]
    return version, devices


def run_one(url, wf, timeout_s, poll=2.0):
    """Queue the workflow and wait for it. Returns the first video file ComfyUI made: (filename, subfolder, type)."""
    reply = json.loads(request(url, "/prompt", {"prompt": wf, "client_id": uuid.uuid4().hex}))
    if reply.get("node_errors"):
        raise ComfyError(node_errors(json.dumps(reply)) or "ComfyUI refused the workflow")
    pid = reply["prompt_id"]
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        history = json.loads(request(url, f"/history/{pid}")).get(pid)
        if history:
            status = history.get("status", {})
            if status.get("status_str") == "error":
                msgs = [m[1].get("exception_message", "") for m in status.get("messages", [])
                        if m and m[0] == "execution_error"]
                raise ComfyError("ComfyUI stopped with an error: " + ("; ".join(msgs) or "see its window"))
            files = [f for out in history.get("outputs", {}).values()
                     for key in ("videos", "gifs", "images") for f in out.get(key, [])
                     if f.get("filename", "").lower().endswith(VIDEO_EXT)]
            if files:
                return files[0]
            if status.get("completed"):
                raise ComfyError("the workflow finished but saved no video: does it end in a Save Video node?")
        time.sleep(poll)
    raise ComfyError(f"no clip after {round(timeout_s / 60)} minutes. ComfyUI keeps working on it: look in its "
                     "output folder, or raise --timeout")


def free_name(folder, stem, ext=".mp4"):
    path, n = os.path.join(folder, stem + ext), 2
    while os.path.exists(path):
        path, n = os.path.join(folder, f"{stem}-{n}{ext}"), n + 1
    return path


def download(url, file, dest_stem, out):
    query = urllib.parse.urlencode({"filename": file["filename"], "subfolder": file.get("subfolder", ""),
                                    "type": file.get("type", "output")})
    data = request(url, "/view?" + query, timeout=300)
    ext = os.path.splitext(file["filename"])[1].lower()
    if ext == ".mp4":
        path = free_name(out, dest_stem)
        with open(path, "wb") as f:
            f.write(data)
        return path, None
    raw = free_name(out, dest_stem + "-original", ext)
    with open(raw, "wb") as f:
        f.write(data)
    if not shutil.which("ffmpeg"):
        return raw, f"kept as {ext}: FFmpeg is needed to turn it into MP4"
    path = free_name(out, dest_stem)
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-c:v", "libx264", "-crf", "16", "-pix_fmt",
                        "yuv420p", "-movflags", "+faststart", "-an", path], capture_output=True, text=True)
    if r.returncode:
        return raw, f"kept as {ext}: FFmpeg could not convert it ({r.stderr.strip()[:200]})"
    os.remove(raw)
    return path, None


# ---- settings ---------------------------------------------------------------------------------------------

def load_config(path):
    if not os.path.exists(path):
        raise ComfyError("ComfyUI isn't set up for clips yet: run setup first (references/script.md)")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def cmd_setup(args):
    wf = load_workflow(args.workflow)
    node, texts = (args.prompt_node, text_nodes(wf)) if args.prompt_node else prompt_node(wf)
    if not texts:
        raise ComfyError("this workflow has no text prompt node: use a text-to-video workflow")
    if node is None:
        options = ", ".join(f"{t} ({wf[t]['class_type']}: {wf[t]['inputs']['text'][:40]!r})" for t in texts)
        raise ComfyError(f"can't tell which node holds the prompt. Run setup again with --prompt-node and one of: "
                         f"{options}")
    if node not in wf or not isinstance(wf[node]["inputs"].get("text"), str):
        raise ComfyError(f"node {node} doesn't take a text prompt")
    outputs = output_nodes(wf)
    if not outputs:
        raise ComfyError("this workflow saves no video: add a Save Video node, run it once, and export again")
    os.makedirs(os.path.dirname(os.path.abspath(args.config)), exist_ok=True)
    saved_wf = os.path.join(os.path.dirname(os.path.abspath(args.config)), "comfyui-workflow.json")
    with open(saved_wf, "w", encoding="utf-8") as f:
        json.dump(wf, f, indent=1)
    config = {"url": args.url, "workflow": saved_wf, "prompt_node": node,
              "workflow_name": os.path.basename(args.workflow), "saved": time.strftime("%Y-%m-%d")}
    with open(args.config, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)
    seeds = sum(isinstance(n["inputs"].get(k), int) for n in wf.values() for k in SEED_INPUTS)
    sizes = [n["class_type"] for n in wf.values()
             if isinstance(n["inputs"].get("width"), int) and isinstance(n["inputs"].get("height"), int)]
    print(f"Saved: {args.config}")
    print(f"Workflow: {args.workflow} (copied to {saved_wf})")
    print(f"Prompt goes in node {node} ({wf[node]['class_type']})")
    print(f"Video saved by: {', '.join(wf[o]['class_type'] for o in outputs)}")
    print(f"Seeds changed for each version: {seeds}" + ("" if seeds else " (every version will look the same)"))
    print("Size: " + (f"--size sets {', '.join(sizes)}" if sizes else "fixed by the workflow (--size does nothing)"))
    try:
        version, devices = check(args.url)
        print(f"ComfyUI {version} is running at {args.url}" + (f" on {', '.join(devices)}" if devices else ""))
    except ComfyError as e:
        print(f"Note: {e}. Setup is saved; start ComfyUI before making clips.")


def cmd_make(args):
    config = load_config(args.config)
    url = args.url or config["url"]
    wf = load_workflow(config["workflow"])
    size = parse_size(args.size) if args.size else None
    os.makedirs(args.out, exist_ok=True)
    if args.script:
        jobs = script_clips(args.script)
        if not jobs:
            raise ComfyError(f"no [CLIP] lines in {args.script}")
        todo = []
        for n, p in jobs:
            if os.path.exists(os.path.join(args.out, n + ".mp4")):
                print(f"{n}: already in {args.out}, skipped")
            else:
                todo.append((n, p))
        if not todo:
            print("Every clip is already made.")
            return
    else:
        if not args.name or not args.prompt:
            raise ComfyError('give a file name and a prompt, or --script script.md')
        todo = [(args.name, args.prompt)]
    version, devices = check(url)
    print(f"ComfyUI {version} at {url}" + (f" on {', '.join(devices)}" if devices else ""))
    made, failed = [], []
    for name, prompt in todo:
        local = local_prompt(prompt)
        if local != prompt.strip():
            print(f"{name}: prompt sent without the shape and \"no ...\" words: {local}")
        prompt = local
        for v in range(1, args.versions + 1):
            stem = name if args.versions == 1 else f"{name}-v{v}"
            seed = (args.seed + v - 1) if args.seed is not None else random.randrange(2 ** 32)
            start = time.time()
            print(f"{stem}: generating (seed {seed})...", flush=True)
            try:
                file = run_one(url, fill(wf, config["prompt_node"], prompt, seed, size), args.timeout * 60)
                path, note = download(url, file, stem, args.out)
            except ComfyError as e:
                print(f"{stem}: FAILED: {e}")
                failed.append(stem)
                continue
            made.append(path)
            print(f"{stem}: {path} ({round(time.time() - start)} s)" + (f". {note}" if note else ""))
    print(f"\nDone: {len(made)} made" + (f", {len(failed)} failed: {', '.join(failed)}" if failed else ""))
    if args.versions > 1 and made:
        print("Look at the versions, keep the best one and rename it to <file-name>.mp4 for the edit.")
    if failed:
        sys.exit(1)


def main():
    p = argparse.ArgumentParser(description="Make AI clips with ComfyUI on this computer.")
    p.add_argument("--config", default=DEFAULT_CONFIG)
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("--url", default=DEFAULT_URL)
    s = sub.add_parser("setup")
    s.add_argument("--workflow", required=True)
    s.add_argument("--url", default=DEFAULT_URL)
    s.add_argument("--prompt-node")
    m = sub.add_parser("make")
    m.add_argument("name", nargs="?")
    m.add_argument("prompt", nargs="?")
    m.add_argument("--script")
    m.add_argument("--versions", type=int, default=1)
    m.add_argument("--out", default="clips")
    m.add_argument("--size")
    m.add_argument("--seed", type=int)
    m.add_argument("--url")
    m.add_argument("--timeout", type=float, default=30, help="minutes to wait for each clip")
    args = p.parse_args()
    try:
        if args.cmd == "check":
            version, devices = check(args.url)
            print(f"ComfyUI {version} is running at {args.url}")
            print(f"GPU: {', '.join(devices) or 'none reported'}")
        elif args.cmd == "setup":
            cmd_setup(args)
        else:
            if args.versions < 1:
                raise ComfyError("--versions must be 1 or more")
            cmd_make(args)
    except ComfyError as e:
        print(f"ERROR: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
