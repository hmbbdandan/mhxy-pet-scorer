#!/usr/bin/env python3
"""Minimal regression tests for score_pet.py."""

from __future__ import annotations

import copy
import importlib.util
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "score_pet.py"
SPEC = importlib.util.spec_from_file_location("score_pet", SCRIPT)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def test_fox_magic_formula() -> None:
    data = {
        "purpose": "法宠",
        "level": 79,
        "skill_count": 0,
        "skills": [],
        "points": {"constitution": 98, "magic": 496, "strength": 105, "endurance": 91, "agility": 100},
        "aptitudes": {"attack_apt": 867, "defense_apt": 1315, "health_apt": 4276, "magic_apt": 1600, "speed_apt": 1000},
        "other": {"growth": 1.0},
    }
    checks = MODULE.panel_formula_checks(data)
    assert abs(checks["magic_damage_est"] - 751.608) < 0.001


def test_yuanbao_physical_formula() -> None:
    data = {
        "purpose": "攻宠",
        "level": 79,
        "skill_count": 0,
        "skills": [],
        "points": {"constitution": 97, "magic": 99, "strength": 499, "endurance": 104, "agility": 91},
        "aptitudes": {"attack_apt": 1400, "defense_apt": 784, "health_apt": 3354, "magic_apt": 1414, "speed_apt": 833},
        "other": {"growth": 1.0},
    }
    checks = MODULE.panel_formula_checks(data)
    assert abs(checks["physical_damage_est"] - 1074.9) < 0.001


def test_missing_price_is_explicit() -> None:
    result = MODULE.score({"purpose": "攻宠", "level": 79, "skill_count": 0, "skills": []})
    assert result["value_score"] is None
    assert "缺少金币价格，无法计算性价比分。" in result["warnings"]


def test_market_sample_infers_attack_pet() -> None:
    data = {
        "purpose": "买卖估值",
        "level": 8,
        "skill_count": 7,
        "skills": [],
        "panel": {"hp": 268, "physical_damage": 85, "physical_defense": 104, "magic_damage": 48, "magic_defense": 61, "speed": 48},
        "points": {"constitution": 26, "magic": 28, "strength": 33, "endurance": 33, "agility": 20, "potential": 40},
        "aptitudes": {"attack_apt": 1451, "defense_apt": 784, "health_apt": 3354, "magic_apt": 1414, "speed_apt": 833},
        "other": {"growth": 1.045},
    }
    result = MODULE.score(data)
    assert result["type_guess"] == "攻宠"


def test_skill_book_price_affects_value_only() -> None:
    data = {
        "purpose": "攻宠",
        "level": 79,
        "price_gold": 800000,
        "skill_count": 1,
        "skills": ["高级必杀"],
        "panel": {"hp": 1800, "physical_damage": 1100, "physical_defense": 480, "magic_damage": 250, "magic_defense": 450, "speed": 320},
        "aptitudes": {"attack_apt": 1400},
        "other": {"growth": 1.1},
    }
    without_price = MODULE.score(data)
    with_price_data = copy.deepcopy(data)
    with_price_data["market"] = {"skill_book_prices": {"高级必杀": 1000000}}
    with_price = MODULE.score(with_price_data)

    assert with_price["combat_score"] == without_price["combat_score"]
    assert with_price["potential_score"] == without_price["potential_score"]
    assert with_price["overall_score"] == without_price["overall_score"]
    assert without_price["skill_book_market"]["skill_book_adjustment_gold"] == 49000
    assert with_price["skill_book_market"]["skill_book_adjustment_gold"] == 350000
    assert with_price["fair_price_reference_gold"] == without_price["fair_price_reference_gold"] + 301000
    assert with_price["value_score"] > without_price["value_score"]


def test_advanced_collaboration_counts_for_attack_pet() -> None:
    data = {
        "purpose": "攻宠",
        "level": 79,
        "skill_count": 1,
        "panel": {"hp": 1800, "physical_damage": 1100, "physical_defense": 480, "magic_damage": 250, "magic_defense": 450, "speed": 320},
        "aptitudes": {"attack_apt": 1400},
        "other": {"growth": 1.1},
    }
    without_skill = MODULE.score(data)
    data["skills"] = ["高级协力"]
    with_skill = MODULE.score(data)
    assert with_skill["combat_score"] > without_skill["combat_score"]


def test_skill_book_alias_and_missing_price() -> None:
    result = MODULE.score(
        {
            "purpose": "血宠",
            "level": 79,
            "skill_count": 2,
            "skills": ["高级固发", "高级幸运"],
        }
    )
    market = result["skill_book_market"]
    assert market["recognized_high_skills"] == ["高级固法", "高级幸运"]
    assert market["known_skill_book_prices"] == {"高级固法": 20000.0}
    assert market["missing_skill_book_prices"] == ["高级幸运"]
    assert "部分技能书缺少区服价格，性价比只计入已知书价。" in result["warnings"]


def test_active_spell_book_price_is_counted() -> None:
    result = MODULE.score(
        {
            "purpose": "法宠",
            "level": 79,
            "skill_count": 1,
            "skills": ["奔雷咒"],
        }
    )
    market = result["skill_book_market"]
    assert market["recognized_skill_books"] == ["奔雷咒"]
    assert market["recognized_high_skills"] == []
    assert market["skill_book_total_gold"] == 30000.0


if __name__ == "__main__":
    tests = [
        test_fox_magic_formula,
        test_yuanbao_physical_formula,
        test_missing_price_is_explicit,
        test_market_sample_infers_attack_pet,
        test_skill_book_price_affects_value_only,
        test_advanced_collaboration_counts_for_attack_pet,
        test_skill_book_alias_and_missing_price,
        test_active_spell_book_price_is_counted,
    ]
    for test in tests:
        test()
        print(f"PASS {test.__name__}")
