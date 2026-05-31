#!/usr/bin/env python3
"""Maintain and query a local skill-icon template library."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from pathlib import Path
from typing import Any, NamedTuple

from PIL import Image, ImageChops, ImageStat


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_LIBRARY = ROOT / "assets" / "skill-icons"
INDEX_NAME = "index.json"
CATALOG_NAME = "catalog.json"
NORMALIZED_SIZE = (64, 64)


class Match(NamedTuple):
    name: str
    score: float
    variant: str
    file: str


def parse_box(value: str) -> tuple[int, int, int, int]:
    parts = [int(part.strip()) for part in value.split(",")]
    if len(parts) != 4 or parts[2] <= 0 or parts[3] <= 0:
        raise argparse.ArgumentTypeError("crop must be x,y,width,height")
    return parts[0], parts[1], parts[0] + parts[2], parts[1] + parts[3]


def normalize_icon(image: Image.Image) -> Image.Image:
    """Crop a small border and resize to make matching less layout-sensitive."""
    image = image.convert("RGB")
    width, height = image.size
    inset = max(1, round(min(width, height) * 0.08))
    if width > inset * 2 and height > inset * 2:
        image = image.crop((inset, inset, width - inset, height - inset))
    return image.resize(NORMALIZED_SIZE, Image.Resampling.LANCZOS)


def open_icon(path: Path, crop: tuple[int, int, int, int] | None = None) -> Image.Image:
    image = Image.open(path).convert("RGB")
    if crop:
        image = image.crop(crop)
    return normalize_icon(image)


def image_digest(image: Image.Image) -> str:
    return hashlib.sha256(image.tobytes()).hexdigest()[:16]


def safe_name(name: str) -> str:
    value = re.sub(r"[^\w\u4e00-\u9fff-]+", "-", name, flags=re.UNICODE).strip("-")
    return value or "skill"


def load_index(library: Path) -> dict[str, Any]:
    path = library / INDEX_NAME
    if not path.exists():
        return {"version": 1, "icons": []}
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("version") != 1 or not isinstance(data.get("icons"), list):
        raise ValueError(f"unsupported icon library format: {path}")
    return data


def save_index(library: Path, data: dict[str, Any]) -> None:
    library.mkdir(parents=True, exist_ok=True)
    (library / INDEX_NAME).write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def load_catalog(library: Path) -> dict[str, Any]:
    path = library / CATALOG_NAME
    if not path.exists():
        return {"version": 1, "skills": []}
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("version") != 1 or not isinstance(data.get("skills"), list):
        raise ValueError(f"unsupported skill catalog format: {path}")
    return data


def save_catalog(library: Path, data: dict[str, Any]) -> None:
    library.mkdir(parents=True, exist_ok=True)
    (library / CATALOG_NAME).write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def mark_template_bound(library: Path, name: str) -> None:
    catalog = load_catalog(library)
    changed = False
    for item in catalog["skills"]:
        if item.get("name") == name and item.get("template_status") != "bound":
            item["template_status"] = "bound"
            changed = True
    if changed:
        save_catalog(library, catalog)


def init_library(library: Path) -> None:
    library.mkdir(parents=True, exist_ok=True)
    save_index(library, load_index(library))


def add_template(
    library: Path,
    name: str,
    image_path: Path,
    crop: tuple[int, int, int, int] | None,
    variant: str,
) -> dict[str, Any]:
    init_library(library)
    index = load_index(library)
    icon = open_icon(image_path, crop)
    digest = image_digest(icon)
    filename = f"{safe_name(name)}--{safe_name(variant)}--{digest}.png"
    icon.save(library / filename)
    entry = {"name": name, "variant": variant, "file": filename}
    if entry not in index["icons"]:
        index["icons"].append(entry)
        index["icons"].sort(key=lambda item: (item["name"], item["variant"], item["file"]))
        save_index(library, index)
    mark_template_bound(library, name)
    return entry


def rms_similarity(left: Image.Image, right: Image.Image) -> float:
    diff = ImageChops.difference(left, right)
    rms = ImageStat.Stat(diff).rms
    distance = math.sqrt(sum(value * value for value in rms) / len(rms))
    return max(0.0, 1.0 - distance / 255.0)


def dhash(image: Image.Image) -> int:
    gray = image.convert("L").resize((9, 8), Image.Resampling.LANCZOS)
    pixels = list(gray.getdata())
    result = 0
    for row in range(8):
        for col in range(8):
            result <<= 1
            result |= pixels[row * 9 + col] > pixels[row * 9 + col + 1]
    return result


def similarity(left: Image.Image, right: Image.Image) -> float:
    hash_score = 1.0 - (dhash(left) ^ dhash(right)).bit_count() / 64.0
    return rms_similarity(left, right) * 0.7 + hash_score * 0.3


def match_icon(library: Path, icon: Image.Image, top_k: int = 3) -> list[Match]:
    matches: list[Match] = []
    for item in load_index(library)["icons"]:
        template_path = library / item["file"]
        if template_path.exists():
            matches.append(
                Match(
                    name=item["name"],
                    score=round(similarity(icon, Image.open(template_path).convert("RGB")), 4),
                    variant=item["variant"],
                    file=item["file"],
                )
            )
    matches.sort(key=lambda item: item.score, reverse=True)
    return matches[:top_k]


def recognition(matches: list[Match], threshold: float, min_margin: float) -> dict[str, Any]:
    best = matches[0] if matches else None
    second = matches[1] if len(matches) > 1 else None
    margin = round(best.score - second.score, 4) if best and second else None
    accepted = bool(
        best
        and best.score >= threshold
        and (margin is None or margin >= min_margin)
    )
    return {
        "recognized": best.name if accepted else None,
        "confidence": best.score if best else None,
        "margin": margin,
        "ambiguous": bool(best and best.score >= threshold and not accepted),
    }


def grid_boxes(args: argparse.Namespace) -> list[tuple[int, tuple[int, int, int, int]]]:
    boxes = []
    for row in range(args.rows):
        for col in range(args.cols):
            slot = row * args.cols + col + 1
            x = args.left + col * args.x_step
            y = args.top + row * args.y_step
            boxes.append((slot, (x, y, x + args.cell_width, y + args.cell_height)))
    return boxes


def recognize_grid(args: argparse.Namespace) -> dict[str, Any]:
    screenshot = Image.open(args.image).convert("RGB")
    slots = []
    for slot, box in grid_boxes(args):
        if args.skill_count is not None and slot > args.skill_count:
            break
        matches = match_icon(Path(args.library), normalize_icon(screenshot.crop(box)), args.top_k)
        decision = recognition(matches, args.threshold, args.min_margin)
        slots.append(
            {
                "slot": slot,
                "crop": list(box),
                **decision,
                "matches": [match._asdict() for match in matches],
            }
        )
    return {
        "image": str(args.image),
        "threshold": args.threshold,
        "min_margin": args.min_margin,
        "slots": slots,
    }


def extract_grid(args: argparse.Namespace) -> dict[str, Any]:
    screenshot = Image.open(args.image).convert("RGB")
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    slots = []
    for slot, box in grid_boxes(args):
        if args.skill_count is not None and slot > args.skill_count:
            break
        filename = f"slot-{slot:02d}.png"
        screenshot.crop(box).save(output_dir / filename)
        slots.append({"slot": slot, "crop": list(box), "file": filename})
    manifest = {"image": str(args.image), "slots": slots}
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return manifest


def add_grid_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--left", type=int, required=True)
    parser.add_argument("--top", type=int, required=True)
    parser.add_argument("--cell-width", type=int, required=True)
    parser.add_argument("--cell-height", type=int, required=True)
    parser.add_argument("--x-step", type=int, required=True)
    parser.add_argument("--y-step", type=int, required=True)
    parser.add_argument("--cols", type=int, required=True)
    parser.add_argument("--rows", type=int, required=True)
    parser.add_argument("--skill-count", type=int, help="only process the first N occupied slots")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--library", default=str(DEFAULT_LIBRARY))
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init", help="create an empty library")
    sub.add_parser("catalog", help="list registered skills and template status")

    add = sub.add_parser("add", help="add a labeled template image")
    add.add_argument("--name", required=True)
    add.add_argument("--image", required=True, type=Path)
    add.add_argument("--crop", type=parse_box, help="x,y,width,height")
    add.add_argument("--variant", default="default")

    match = sub.add_parser("match", help="match a single icon or crop")
    match.add_argument("--image", required=True, type=Path)
    match.add_argument("--crop", type=parse_box)
    match.add_argument("--top-k", type=int, default=3)
    match.add_argument("--threshold", type=float, default=0.78)
    match.add_argument("--min-margin", type=float, default=0.04)

    extract = sub.add_parser("extract-grid", help="crop a screenshot into icon slots")
    extract.add_argument("--image", required=True, type=Path)
    extract.add_argument("--output-dir", required=True, type=Path)
    add_grid_options(extract)

    recognize = sub.add_parser("recognize-grid", help="match every skill slot")
    recognize.add_argument("--image", required=True, type=Path)
    recognize.add_argument("--top-k", type=int, default=3)
    recognize.add_argument("--threshold", type=float, default=0.78)
    recognize.add_argument("--min-margin", type=float, default=0.04)
    add_grid_options(recognize)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    library = Path(args.library)
    if args.command == "init":
        init_library(library)
        result: Any = {"library": str(library), "icons": len(load_index(library)["icons"])}
    elif args.command == "catalog":
        result = load_catalog(library)
    elif args.command == "add":
        result = add_template(library, args.name, args.image, args.crop, args.variant)
    elif args.command == "match":
        matches = match_icon(library, open_icon(args.image, args.crop), args.top_k)
        result = {
            **recognition(matches, args.threshold, args.min_margin),
            "threshold": args.threshold,
            "min_margin": args.min_margin,
            "matches": [match._asdict() for match in matches],
        }
    elif args.command == "extract-grid":
        result = extract_grid(args)
    else:
        result = recognize_grid(args)
    json.dump(result, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
