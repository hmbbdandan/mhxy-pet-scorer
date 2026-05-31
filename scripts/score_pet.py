#!/usr/bin/env python3
"""Rule-based scorer for 梦幻西游手游 summon pet data.

Input: normalized JSON on stdin or via a file path argument.
Output: scoring JSON on stdout.
"""

from __future__ import annotations

import json
import math
import sys
from typing import Any


PHYSICAL_SKILLS = {
    "高级必杀": 12, "必杀": 7, "高级偷袭": 10, "偷袭": 5,
    "高级连击": 10, "连击": 6, "高级强力": 7, "强力": 4,
    "高级突进": 8, "突进": 4, "高级吸血": 5, "吸血": 3,
}

SPELL_SKILLS = {
    "高级魔之心": 12, "魔之心": 7, "高级法术连击": 11, "法术连击": 6,
    "高级法术暴击": 9, "法术暴击": 6, "高级会心": 7, "会心": 4,
    "高级法术波动": 6, "法术波动": 3, "高级协力": 8, "协力": 5,
}

SURVIVAL_SKILLS = {
    "高级神佑复生": 12, "神佑复生": 8, "高级强壮": 9, "强壮": 5,
    "高级反震": 7, "反震": 4, "高级防御": 5, "防御": 3,
    "高级固法": 5, "固法": 3, "高级幸运": 5, "幸运": 3,
    "高级隐身": 8, "隐身": 4, "高级敏捷": 6, "敏捷": 3,
    "迟钝": 7, "高级迟钝": 10,
}


def get(data: dict[str, Any], path: str, default: Any = None) -> Any:
    cur: Any = data
    for part in path.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return default
        cur = cur[part]
    return cur


def num(data: dict[str, Any], path: str, default: float | None = None) -> float | None:
    value = get(data, path, default)
    if value is None or value == "":
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def clamp(value: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, value))


def norm(value: float | None, lo: float, hi: float) -> float:
    if value is None:
        return 50.0
    if hi == lo:
        return 50.0
    return clamp((value - lo) / (hi - lo) * 100.0)


def weighted(parts: list[tuple[float, float]]) -> float:
    total = sum(w for _, w in parts)
    if total <= 0:
        return 0.0
    return clamp(sum(score * weight for score, weight in parts) / total)


def skill_score(skills: list[str], skill_count: int, group: dict[str, int], survival: bool = False) -> float:
    base = min(skill_count, 10) * 5.5
    bonus = sum(group.get(skill, 0) for skill in skills)
    if survival:
        bonus += sum(SURVIVAL_SKILLS.get(skill, 0) for skill in skills)
    return clamp(base + bonus)


def ratio_score(current: float | None, max_value: float | None) -> float:
    if current is None or max_value is None or max_value <= 0:
        return 50.0
    return norm(current / max_value, 0.65, 1.0)


def infer_type(data: dict[str, Any], warnings: list[str]) -> str:
    purpose = str(get(data, "purpose", "") or "")
    for label in ("攻宠", "法宠", "血宠", "配速", "龟速"):
        if label in purpose:
            return label

    level = num(data, "level", 79) or 79
    hp = num(data, "panel.hp")
    pd = num(data, "panel.physical_damage")
    md = num(data, "panel.magic_damage")
    speed = num(data, "panel.speed")
    strength = num(data, "points.strength")
    magic = num(data, "points.magic")

    if pd is not None and md is not None:
        if pd >= md * 1.35 or (strength or 0) >= (magic or 0) * 1.4:
            return "攻宠"
        if md >= pd * 1.35 or (magic or 0) >= (strength or 0) * 1.4:
            return "法宠"
    # Low-level marketplace embryos often look "fast" relative to level. Only infer
    # speed roles automatically after damage/point roles fail.
    if speed is not None and speed <= level * 2.0 and hp is not None and hp >= level * 18:
        return "龟速"
    if speed is not None and speed >= level * 6.0 and hp is not None and hp >= level * 15:
        return "配速"
    if hp is not None and hp >= level * 22:
        return "血宠"

    warnings.append("无法高置信判断宠物类型，按综合用途评分。")
    return "综合"


def panel_formula_checks(data: dict[str, Any]) -> dict[str, float]:
    level = num(data, "level")
    growth = num(data, "other.growth")
    if level is None or growth is None:
        return {}
    apt = get(data, "aptitudes", {}) or {}
    pts = get(data, "points", {}) or {}
    checks: dict[str, float] = {}
    if apt.get("attack_apt") is not None and pts.get("strength") is not None:
        checks["physical_damage_est"] = level * float(apt["attack_apt"]) * 0.0025 + float(pts["strength"]) * growth * 1.6
    if apt.get("magic_apt") is not None and pts.get("magic") is not None:
        checks["magic_damage_est"] = level * float(apt["magic_apt"]) * 0.000845 + float(pts["magic"]) * growth * 1.3
    if apt.get("defense_apt") is not None and pts.get("endurance") is not None:
        checks["physical_defense_est"] = level * float(apt["defense_apt"]) * 0.003345 + float(pts["endurance"]) * growth * 2.4
    if apt.get("speed_apt") is not None and pts.get("agility") is not None:
        checks["speed_est"] = level * float(apt["speed_apt"]) * 0.002087 + float(pts["agility"]) * growth * 1.6
    if apt.get("health_apt") is not None and pts.get("constitution") is not None:
        checks["hp_est"] = level * float(apt["health_apt"]) * 0.00289 + float(pts["constitution"]) * growth * 7
    return {k: round(v, 3) for k, v in checks.items()}


def score_combat(data: dict[str, Any], type_guess: str, skills: list[str], skill_count: int) -> tuple[float, list[str]]:
    level = num(data, "level", 79) or 79
    panel = get(data, "panel", {}) or {}
    apt = get(data, "aptitudes", {}) or {}
    growth = num(data, "other.growth")
    reasons: list[str] = []

    hp = num(data, "panel.hp")
    pd = num(data, "panel.physical_damage")
    md = num(data, "panel.magic_damage")
    pdef = num(data, "panel.physical_defense")
    mdef = num(data, "panel.magic_defense")
    speed = num(data, "panel.speed")

    survival = weighted([
        (norm(hp, level * 12, level * 30), 0.45),
        (norm(pdef, level * 4, level * 10), 0.25),
        (norm(mdef, level * 4, level * 10), 0.25),
        (skill_score(skills, skill_count, {}, survival=True), 0.05),
    ])

    if type_guess == "攻宠":
        score = weighted([
            (norm(pd, level * 8.5, level * 15.5), 0.38),
            (norm(num(data, "aptitudes.attack_apt"), level * 10, 1600), 0.15),
            (norm(growth, 0.95, 1.30), 0.12),
            (skill_score(skills, skill_count, PHYSICAL_SKILLS, survival=True), 0.22),
            (survival, 0.08),
            (norm(speed, level * 2.5, level * 7), 0.05),
        ])
        reasons.append("按攻宠模板：物伤、攻资、成长、物理核心技能权重最高。")
    elif type_guess == "法宠":
        score = weighted([
            (norm(md, level * 7.0, level * 13.0), 0.36),
            (norm(num(data, "aptitudes.magic_apt"), level * 18, 3000), 0.13),
            (norm(growth, 0.95, 1.30), 0.12),
            (skill_score(skills, skill_count, SPELL_SKILLS, survival=True), 0.24),
            (survival, 0.10),
            (norm(speed, level * 2.0, level * 7), 0.05),
        ])
        reasons.append("按法宠模板：法伤、法资、成长、法系核心技能权重最高。")
    elif type_guess == "配速":
        score = weighted([
            (norm(speed, level * 5.5, level * 10), 0.35),
            (survival, 0.35),
            (skill_score(skills, skill_count, SURVIVAL_SKILLS, survival=True), 0.20),
            (ratio_score(num(data, "aptitudes.speed_apt"), num(data, "aptitudes.speed_apt_max")), 0.10),
        ])
        reasons.append("按配速模板：速度达标和生存能力优先。")
    elif type_guess == "龟速":
        low_speed_score = 100.0 - norm(speed, level * 1.0, level * 4.0)
        score = weighted([
            (low_speed_score, 0.35),
            (survival, 0.40),
            (skill_score(skills, skill_count, SURVIVAL_SKILLS, survival=True), 0.20),
            (100.0 - ratio_score(num(data, "aptitudes.speed_apt"), num(data, "aptitudes.speed_apt_max")), 0.05),
        ])
        reasons.append("按龟速模板：低速、生存和复活/防御技能优先。")
    elif type_guess == "血宠":
        score = weighted([
            (survival, 0.55),
            (norm(hp, level * 18, level * 35), 0.20),
            (skill_score(skills, skill_count, SURVIVAL_SKILLS, survival=True), 0.20),
            (norm(speed, level * 1.5, level * 8), 0.05),
        ])
        reasons.append("按血宠模板：气血、双防和生存技能优先。")
    else:
        score = weighted([
            (norm(pd, level * 8, level * 15), 0.18),
            (norm(md, level * 7, level * 13), 0.18),
            (survival, 0.24),
            (skill_score(skills, skill_count, {**PHYSICAL_SKILLS, **SPELL_SKILLS}, survival=True), 0.25),
            (norm(growth, 0.95, 1.30), 0.15),
        ])
        reasons.append("按综合模板：输出、生存、技能和成长均衡评分。")

    if not panel:
        reasons.append("缺少面板字段，战斗分可信度降低。")
    return round(score, 1), reasons


def score_potential(data: dict[str, Any], skills: list[str], skill_count: int) -> tuple[float, list[str]]:
    growth = num(data, "other.growth")
    ratios = [
        ratio_score(num(data, "aptitudes.attack_apt"), num(data, "aptitudes.attack_apt_max")),
        ratio_score(num(data, "aptitudes.magic_apt"), num(data, "aptitudes.magic_apt_max")),
        ratio_score(num(data, "aptitudes.defense_apt"), num(data, "aptitudes.defense_apt_max")),
        ratio_score(num(data, "aptitudes.health_apt"), num(data, "aptitudes.health_apt_max")),
        ratio_score(num(data, "aptitudes.speed_apt"), num(data, "aptitudes.speed_apt_max")),
    ]
    apt_score = sum(ratios) / len(ratios)
    skill_capacity = norm(skill_count, 3, 10)
    growth_score = norm(growth, 0.95, 1.30)
    resource_score = 50.0
    for path in ("other.yuanxiao", "other.lianshou", "other.ruyuan", "other.shengxiao_yuanxiao"):
        value = str(get(data, path, "") or "")
        if value.startswith("0/"):
            resource_score += 8
    score = weighted([
        (skill_capacity, 0.35),
        (apt_score, 0.30),
        (growth_score, 0.25),
        (clamp(resource_score), 0.10),
    ])
    reasons = [
        f"技能格潜力按 {skill_count} 格计入。",
        "资质潜力优先使用当前值/上限比；缺上限时按中性处理。",
    ]
    if not skills:
        reasons.append("未识别技能名称，潜力分只按技能数量计入。")
    return round(score, 1), reasons


def score_value(overall: float, potential: float, price: float | None, warnings: list[str]) -> float | None:
    if price is None or price <= 0:
        warnings.append("缺少金币价格，无法计算性价比分。")
        return None
    # Transparent v1 heuristic: estimate a relative fair-price band from score and skill potential.
    fair_price = 120_000 + (overall / 100.0) ** 2 * 1_200_000 + (potential / 100.0) * 250_000
    value = 50.0 + (fair_price - price) / max(fair_price, 1.0) * 55.0
    return round(clamp(value), 1)


def score(data: dict[str, Any]) -> dict[str, Any]:
    warnings: list[str] = []
    raw_skills = get(data, "skills", []) or []
    skills = [str(s).strip() for s in raw_skills if str(s).strip()]
    skill_count = int(num(data, "skill_count", len(skills)) or len(skills))
    if skill_count == 0 and skills:
        skill_count = len(skills)
    if not skills:
        warnings.append("未提供或未识别技能名称，技能质量按低置信处理。")

    type_guess = infer_type(data, warnings)
    combat, combat_reasons = score_combat(data, type_guess, skills, skill_count)
    potential, potential_reasons = score_potential(data, skills, skill_count)
    overall = round(clamp(combat * 0.65 + potential * 0.35), 1)
    price = num(data, "price_gold")
    value = score_value(overall, potential, price, warnings)

    confidence = get(data, "confidence", {}) or {}
    if confidence:
        for key, value_conf in confidence.items():
            if str(value_conf).lower() in {"low", "低"}:
                warnings.append(f"{key} 识别置信度低，请人工复核。")

    result = {
        "type_guess": type_guess,
        "combat_score": combat,
        "potential_score": potential,
        "overall_score": overall,
        "value_score": value,
        "panel_formula_checks": panel_formula_checks(data),
        "reasons": combat_reasons + potential_reasons,
        "warnings": warnings,
    }
    return result


def main() -> int:
    if len(sys.argv) > 1:
        with open(sys.argv[1], "r", encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = json.load(sys.stdin)
    json.dump(score(data), sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
