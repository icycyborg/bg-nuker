import argparse
import ctypes
from ctypes import wintypes
import hashlib
import json
import logging
from logging.handlers import RotatingFileHandler
import msvcrt
import os
from pathlib import Path
import sqlite3
import time
from uuid import uuid4

LOG = logging.getLogger("BG nukeR")
WIN = ctypes.WinDLL("kernel32", use_last_error=True)
WIN.CreateFileW.argtypes = (
    wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
    wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE,
)
WIN.CreateFileW.restype = wintypes.HANDLE
WIN.CloseHandle.argtypes = (wintypes.HANDLE,)
INVALID_HANDLE = ctypes.c_void_p(-1).value


def available(path):
    for index in range(100000):
        candidate = path if index == 0 else path.with_name(f"{path.stem}_{index}{path.suffix}")
        if not candidate.exists():
            yield candidate


def archive(path, directory):
    for candidate in available(directory / path.name):
        try:
            path.rename(candidate)
            return
        except FileExistsError:
            continue
    raise OSError("No available archive name")


def claim(path, signature, pending):
    # Exclude open writers and block new ones while renaming the original.
    handle = WIN.CreateFileW(str(path), 0x80000000, 5, None, 3, 0, None)
    if handle == INVALID_HANDLE:
        return None
    try:
        if fingerprint(path) != signature:
            return None
        job = pending / uuid4().hex
        job.mkdir()
        try:
            path.rename(job / path.name)
        except OSError:
            job.rmdir()
            raise
        return job
    finally:
        WIN.CloseHandle(handle)


def fingerprint(path):
    stat = path.stat()
    return stat.st_size, stat.st_mtime_ns, stat.st_ino


def initialize(cfg, logs, verify):
    import onnxruntime as ort
    from rembg import new_session

    ort.preload_dlls(directory="")
    options = ort.SessionOptions()
    options.enable_profiling = verify
    options.profile_file_prefix = str(logs / "cuda-profile")
    gpu = str(cfg["cuda_device"])
    ai = new_session(cfg["model"], sess_opts=options, providers=[
        ("CUDAExecutionProvider", {
            "device_id": gpu,
            "arena_extend_strategy": "kSameAsRequested",
            "cudnn_conv_algo_search": "HEURISTIC",
            "cudnn_conv_use_max_workspace": "0",
        }),
        "CPUExecutionProvider",
    ])
    inner = ai.inner_session
    LOG.info("ONNX Runtime %s | %s", ort.__version__, inner.get_providers())
    if inner.get_providers()[0] != "CUDAExecutionProvider":
        raise RuntimeError("CUDA failed to initialize. See the ONNX Runtime diagnostics above.")
    inner.disable_fallback()
    run = inner.run
    run_options = ort.RunOptions()
    run_options.add_run_config_entry("memory.enable_memory_arena_shrinkage", f"gpu:{gpu}")

    def run_with_shrink(outputs, inputs, options=None):
        return run(outputs, inputs, run_options if options is None else options)

    inner.run = run_with_shrink
    return ai


def render(source, destination, cfg, ai):
    from PIL import Image, ImageChops, ImageOps
    from rembg import remove

    with Image.open(source) as image:
        rgba = ImageOps.exif_transpose(image).convert("RGBA")
    mask = remove(rgba.convert("RGB"), session=ai, only_mask=True,
                  post_process_mask=cfg["post_process_mask"]).convert("L")
    alpha = ImageChops.multiply(rgba.getchannel("A"), mask)
    alpha = alpha.point(lambda pixel: pixel if pixel > cfg["alpha_threshold"] else 0)
    bbox = alpha.getbbox()
    if bbox is None:
        raise ValueError("No foreground detected")
    rgba.putalpha(alpha)
    product = rgba.crop(bbox)
    size = cfg["canvas_size"]
    scale = round(size * cfg["product_fill"]) / max(product.size)
    product = product.resize(tuple(max(1, round(d * scale)) for d in product.size),
                             Image.Resampling[cfg["resampling"]])
    canvas = Image.new("RGBA", (size, size))
    canvas.paste(product, ((size - product.width) // 2, (size - product.height) // 2))
    canvas.save(destination, format="WEBP", quality=cfg["webp_quality"],
                method=cfg["webp_method"], lossless=cfg["webp_lossless"])


def process(job, root, cfg, ai, db, settings):
    source = next((p for p in job.iterdir() if p.name != ".state"), None)
    state = job / ".state"
    if source is None:
        if state.exists():
            for item in state.iterdir():
                item.unlink()
            state.rmdir()
        job.rmdir()
        return
    state.mkdir(exist_ok=True)
    rendered = state / "rendered.webp"
    target_file = state / "target.json"
    failure = state / "failure.txt"
    if failure.exists():
        archive(source, root / "FAILED")
        return
    with source.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    receipt = db.execute("SELECT output FROM completed WHERE hash=? AND settings=?",
                         (digest, settings)).fetchone()
    if receipt and (root / "OUTPUT" / receipt[0]).is_file():
        archive(source, root / "PROCESSED")
        LOG.info("Duplicate archived | %s | %s", source.name, receipt[0])
        return

    if not rendered.exists():
        temp = state / "render.tmp"
        try:
            render(source, temp, cfg, ai)
        except (OSError, ValueError, SyntaxError) as exc:
            if isinstance(exc, OSError) and exc.errno is not None:
                raise
            LOG.exception("Failed | %s", source.name)
            failure.write_text(str(exc), encoding="utf-8")
            archive(source, root / "FAILED")
            return
        temp.replace(rendered)

    output = root / "OUTPUT"
    destination = output / json.loads(target_file.read_text()) if target_file.exists() else None
    if destination is None or not destination.exists() or not destination.samefile(rendered):
        for candidate in available(output / f"{source.stem}.webp"):
            temp = state / "target.tmp"
            temp.write_text(json.dumps(candidate.name), encoding="ascii")
            temp.replace(target_file)
            try:
                os.link(rendered, candidate)
                destination = candidate
                break
            except FileExistsError:
                continue
        else:
            raise OSError("No available output name")
    with db:
        db.execute("INSERT OR REPLACE INTO completed VALUES (?, ?, ?)",
                   (digest, settings, destination.name))
    archive(source, root / "PROCESSED")
    LOG.info("Done | %s -> %s", source.name, destination.name)


def load_settings(root):
    from PIL import Image

    cfg = json.loads((root / "config.json").read_text(encoding="utf-8-sig"))
    for key, low, high in (
        ("canvas_size", 1, 16383), ("alpha_threshold", 0, 254),
        ("webp_quality", 0, 100), ("webp_method", 0, 6), ("cuda_device", 0, 64),
    ):
        if type(cfg[key]) is not int or not low <= cfg[key] <= high:
            raise ValueError(f"{key} must be an integer from {low} to {high}")
    if not 0 < cfg["product_fill"] <= 1 or round(cfg["canvas_size"] * cfg["product_fill"]) < 1:
        raise ValueError("product_fill must be in (0, 1] and produce at least one pixel")
    Image.Resampling[cfg["resampling"]]
    for key in ("webp_lossless", "post_process_mask"):
        if type(cfg[key]) is not bool:
            raise ValueError(f"{key} must be true or false")
    if not (0.1 <= cfg["poll_seconds"] <= 60 and 1 <= cfg["settle_seconds"] <= 3600):
        raise ValueError("Invalid poll_seconds or settle_seconds")
    return cfg


def watch(root, pending, cfg, ai, db):
    settings = json.dumps({key: value for key, value in cfg.items()
                           if key not in {"poll_seconds", "settle_seconds", "extensions", "cuda_device"}},
                          sort_keys=True)
    observed = {}
    supported = {ext.lower() for ext in cfg["extensions"]}
    while True:
        for job in sorted(pending.iterdir()):
            try:
                process(job, root, cfg, ai, db, settings)
            except Exception:
                LOG.exception("Queue item retained for retry | %s", job.name)
        current = {}
        for path in sorted((root / "INPUT").iterdir(), key=lambda p: p.name.casefold()):
            if path.is_symlink() or path.suffix.lower() not in supported or not path.is_file():
                continue
            try:
                signature = fingerprint(path)
                now = time.monotonic()
                previous, since = observed.get(path, (None, now))
                if previous != signature:
                    since = now
                if now - since >= cfg["settle_seconds"] and claim(path, signature, pending):
                    continue
                current[path] = signature, since
            except FileNotFoundError:
                continue
            except OSError:
                LOG.exception("Could not claim | %s", path.name)
        observed = current
        time.sleep(cfg["poll_seconds"])


def main():
    parser = argparse.ArgumentParser(description="BG nukeR | Drop. Nuke. Normalize.")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--no-explorer", action="store_true")
    parser.add_argument("--verify-cuda", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve()
    logs = root / "LOGS"
    pending = root / "ENGINE" / "queue"
    for folder in (logs, pending, *(root / n for n in ("INPUT", "OUTPUT", "PROCESSED", "FAILED"))):
        folder.mkdir(parents=True, exist_ok=True)
    with (logs / "watcher.lock").open("a+b") as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            print("BG nukeR is already running.")
            return 0
        logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                            handlers=[logging.StreamHandler(),
                                      RotatingFileHandler(logs / "BG nukeR.log", maxBytes=5_000_000,
                                                          backupCount=3, encoding="utf-8")])
        try:
            LOG.info("BG nukeR | Drop. Nuke. Normalize.")
            cfg = load_settings(root)
            if not (args.no_explorer or args.verify_cuda):
                for name in ("INPUT", "OUTPUT"):
                    os.startfile(root / name)
            ai = initialize(cfg, logs, args.verify_cuda)
            if args.verify_cuda:
                from PIL import Image
                ai.predict(Image.new("RGB", (256, 256), "white"))
                trace = Path(ai.inner_session.end_profiling())
                events = json.loads(trace.read_text(encoding="utf-8"))
                count = sum(event.get("args", {}).get("provider") == "CUDAExecutionProvider"
                            for event in events if event.get("cat") == "Node")
                if not count:
                    raise RuntimeError("Profiler recorded no CUDA node executions")
                LOG.info("Verified %d CUDA node executions | %s", count, trace.name)
                return 0
            LOG.info("Ready | %s", root / "INPUT")
            with sqlite3.connect(logs / "completed.sqlite3") as db:
                db.execute("CREATE TABLE IF NOT EXISTS completed (hash TEXT, settings TEXT, "
                           "output TEXT, PRIMARY KEY(hash, settings))")
                watch(root, pending, cfg, ai, db)
        except KeyboardInterrupt:
            LOG.info("Stopped")
        except Exception:
            LOG.exception("BG nukeR stopped")
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

