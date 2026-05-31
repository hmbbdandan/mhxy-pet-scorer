#!/usr/bin/env python3
"""Regression tests for the local skill-icon template library."""

from __future__ import annotations

import importlib.util
import tempfile
from argparse import Namespace
from pathlib import Path

from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "skill_icon_library.py"
SPEC = importlib.util.spec_from_file_location("skill_icon_library", SCRIPT)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def make_icon(path: Path, color: tuple[int, int, int], shape: str) -> None:
    image = Image.new("RGB", (120, 120), (90, 0, 110))
    draw = ImageDraw.Draw(image)
    if shape == "circle":
        draw.ellipse((18, 18, 102, 102), fill=color)
    else:
        draw.rectangle((20, 20, 100, 100), fill=color)
    image.save(path)


def test_add_and_match() -> None:
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        library = root / "library"
        first = root / "first.png"
        second = root / "second.png"
        make_icon(first, (255, 60, 20), "circle")
        make_icon(second, (10, 190, 255), "square")
        MODULE.add_template(library, "高级必杀", first, None, "test")
        MODULE.add_template(library, "高级连击", second, None, "test")

        matches = MODULE.match_icon(library, MODULE.open_icon(first), top_k=2)
        assert matches[0].name == "高级必杀"
        assert matches[0].score > 0.99
        assert matches[1].name == "高级连击"


def test_grid_boxes() -> None:
    class Args:
        left = 10
        top = 20
        cell_width = 30
        cell_height = 40
        x_step = 35
        y_step = 45
        cols = 2
        rows = 2

    assert MODULE.grid_boxes(Args()) == [
        (1, (10, 20, 40, 60)),
        (2, (45, 20, 75, 60)),
        (3, (10, 65, 40, 105)),
        (4, (45, 65, 75, 105)),
    ]


def test_recognize_grid_honors_skill_count() -> None:
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        library = root / "library"
        icon = root / "icon.png"
        screenshot = root / "screenshot.png"
        make_icon(icon, (255, 60, 20), "circle")
        MODULE.add_template(library, "高级必杀", icon, None, "test")
        sheet = Image.new("RGB", (240, 120), (0, 0, 0))
        sheet.paste(Image.open(icon), (0, 0))
        sheet.paste(Image.open(icon), (120, 0))
        sheet.save(screenshot)
        args = Namespace(
            image=screenshot,
            library=str(library),
            top_k=3,
            threshold=0.78,
            min_margin=0.04,
            left=0,
            top=0,
            cell_width=120,
            cell_height=120,
            x_step=120,
            y_step=120,
            cols=2,
            rows=1,
            skill_count=1,
        )
        result = MODULE.recognize_grid(args)
        assert len(result["slots"]) == 1
        assert result["slots"][0]["recognized"] == "高级必杀"


def test_ambiguous_match_is_not_accepted() -> None:
    matches = [
        MODULE.Match(name="高级火属性吸收", score=0.91, variant="test", file="fire.png"),
        MODULE.Match(name="高级土属性吸收", score=0.89, variant="test", file="earth.png"),
    ]
    result = MODULE.recognition(matches, threshold=0.78, min_margin=0.04)
    assert result["recognized"] is None
    assert result["ambiguous"] is True
    assert result["margin"] == 0.02


def test_add_marks_catalog_template_bound() -> None:
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        library = root / "library"
        library.mkdir()
        MODULE.save_catalog(
            library,
            {"version": 1, "skills": [{"name": "高级必杀", "template_status": "pending"}]},
        )
        icon = root / "icon.png"
        make_icon(icon, (255, 60, 20), "circle")
        MODULE.add_template(library, "高级必杀", icon, None, "test")
        assert MODULE.load_catalog(library)["skills"][0]["template_status"] == "bound"


if __name__ == "__main__":
    tests = [
        test_add_and_match,
        test_grid_boxes,
        test_recognize_grid_honors_skill_count,
        test_ambiguous_match_is_not_accepted,
        test_add_marks_catalog_template_bound,
    ]
    for test in tests:
        test()
        print(f"PASS {test.__name__}")
