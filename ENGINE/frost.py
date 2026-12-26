"""BG nukeR: local, non-destructive frosted-glass artwork previews."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import perf_counter

from PIL import Image, ImageFilter, ImageOps

ROOT = Path(__file__).resolve().parents[1]
EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}


def frost(source: Path, size: int = 512, strength: float = 0.012) -> Image.Image:
    """Soften fine detail without replacing, cropping or recoloring the subject."""
    with Image.open(source) as image:
        image = ImageOps.exif_transpose(image).convert("RGBA")
        image.thumbnail((size, size), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (size, size), (244, 245, 246, 255))
    canvas.alpha_composite(image, ((size - image.width) // 2, (size - image.height) // 2))
    base = canvas.convert("RGB")
    softened = base.filter(ImageFilter.GaussianBlur(radius=size * strength))
    # Retain a portion of the original detail and mix a soft, neutral veil.
    softened = Image.blend(softened, base, 0.25)
    return Image.blend(softened, Image.new("RGB", base.size, (250, 250, 251)), 0.09)


def collect(paths: list[Path]) -> list[Path]:
    candidates = []
    for path in paths:
        if path.is_dir():
            candidates.extend(p for p in path.iterdir() if p.is_file())
        elif path.is_file():
            candidates.append(path)
        else:
            raise FileNotFoundError(path)
    return sorted({p.resolve() for p in candidates if not p.is_symlink() and p.suffix.lower() in EXTENSIONS},
                  key=lambda p: str(p).casefold())


def run_one(source: Path, target: Path, size: int, strength: float, overwrite: bool) -> tuple[str, str]:
    if target.exists() and not overwrite:
        return "SKIPPED", f"{target.name} already exists"
    temp = None
    try:
        with NamedTemporaryFile(dir=target.parent, suffix=".tmp", delete=False) as stream:
            temp = Path(stream.name)
        frost(source, size, strength).save(temp, format="WEBP", quality=92, method=2)
        if overwrite:
            os.replace(temp, target)
        else:
            # An exclusive hard-link prevents races from overwriting a prior export.
            try:
                os.link(temp, target)
            except FileExistsError:
                return "SKIPPED", f"{target.name} already exists"
        return "DONE", f"{source.name} -> {target.name}"
    except (OSError, ValueError, SyntaxError) as exc:
        return "FAILED", f"{source.name}: {exc}"
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="BG nukeR | FROST — non-destructive artwork previews")
    parser.add_argument("sources", nargs="*", type=Path, help="Files or folders (default: FROST_INPUT)")
    parser.add_argument("--output", type=Path, default=ROOT / "FROST_OUTPUT")
    parser.add_argument("--size", type=int, default=512, help="Square output size in pixels")
    parser.add_argument("--strength", type=float, default=0.012, help="Soft-focus radius as fraction of width (0.004–0.018)")
    parser.add_argument("--workers", type=int, default=min(4, os.cpu_count() or 1))
    parser.add_argument("--overwrite", action="store_true", help="Replace existing frost exports only")
    args = parser.parse_args(argv)
    if not 64 <= args.size <= 2048 or not 0.004 <= args.strength <= 0.018 or not 1 <= args.workers <= 16:
        parser.error("size must be 64–2048, strength 0.004–0.018, and workers 1–16")
    sources = args.sources or [ROOT / "FROST_INPUT"]
    if not args.sources:
        sources[0].mkdir(exist_ok=True)
    output = args.output.resolve()
    try:
        images = collect(sources)
    except OSError as exc:
        parser.error(str(exc))
    output.mkdir(parents=True, exist_ok=True)
    jobs = []
    names = set()
    for source in images:
        target = output / f"{source.stem}.webp"
        key = target.name.casefold()
        if source.parent == output or target.resolve() in images:
            parser.error(f"Output would overlap a source: {source}. Choose a separate output directory.")
        if key in names:
            parser.error(f"Duplicate output name: {target.name}. Rename the source files first.")
        names.add(key)
        jobs.append((source, target))
    print(f"BG nukeR | FROST | {len(jobs)} images | {args.size}px | {args.workers} workers")
    if not jobs:
        print(f"Drop normalized images into {sources[0]}, then run Frost.bat again.")
        return 0
    start = perf_counter()
    counts = {"DONE": 0, "SKIPPED": 0, "FAILED": 0}
    def work(job):
        return run_one(*job, args.size, args.strength, args.overwrite)
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for number, (status, description) in enumerate(pool.map(work, jobs), 1):
            counts[status] += 1
            print(f"[{number}/{len(jobs)}] {status} | {description}")
    print(f"{counts['DONE']} exported | {counts['SKIPPED']} skipped | {counts['FAILED']} failed | {perf_counter()-start:.1f}s")
    print(f"Output: {output}")
    return 1 if counts['FAILED'] else 0


if __name__ == "__main__":
    raise SystemExit(main())
