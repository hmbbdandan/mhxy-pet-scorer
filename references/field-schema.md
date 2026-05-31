# Field Schema

Use this schema for normalized pet data passed to `scripts/score_pet.py`. Omit unknown fields or set them to `null`; do not invent values.

## Top-Level Fields

```json
{
  "name": "string",
  "purpose": "综合用途 | PVP | 任务 | 买卖估值 | 培养潜力 | 攻宠 | 法宠 | 血宠 | 配速 | 龟速",
  "level": 79,
  "price_gold": 550000,
  "game_score": 1873,
  "skill_count": 5,
  "skills": ["高级法术连击", "高级魔之心"],
  "panel": {
    "hp": 1445,
    "mp": 728,
    "physical_damage": 1075,
    "physical_defense": 457,
    "magic_damage": 222,
    "magic_defense": 432,
    "speed": 283
  },
  "points": {
    "constitution": 97,
    "magic": 99,
    "strength": 499,
    "endurance": 104,
    "agility": 91,
    "potential": 0
  },
  "aptitudes": {
    "attack_apt": 1400,
    "attack_apt_max": 1560,
    "defense_apt": 784,
    "defense_apt_max": 1080,
    "health_apt": 3354,
    "health_apt_max": 4950,
    "magic_apt": 1414,
    "magic_apt_max": 1920,
    "speed_apt": 833,
    "speed_apt_max": 1200
  },
  "other": {
    "growth": 1.0,
    "growth_max": 1.15,
    "lifespan": 8000,
    "yuanxiao": "0/10",
    "lianshou": "0/5",
    "ruyuan": "0/5",
    "shengxiao_yuanxiao": "0/5"
  },
  "market": {
    "skill_book_prices": {
      "高级必杀": 650000,
      "高级连击": 480000
    },
    "skill_book_value_retention": 0.35
  },
  "confidence": {
    "numeric_fields": "high",
    "skills": "medium",
    "price": "high"
  }
}
```

## Missing Field Defaults

- Missing `price_gold`: do not calculate `value_score`; output `null` and warn.
- Missing `skills`: use only `skill_count` for skill potential; warn that skill quality is unscored.
- Missing `purpose`: use `综合用途`.
- Missing `market.skill_book_prices`: use the user-provided snapshot in `assets/skill-icons/catalog.json` where available. Keep other skill-book prices unknown; do not invent a server price.
- `market.skill_book_value_retention`: defaults to `0.35`. It is the conservative retained-value ratio used when adding known advanced skill-book prices to the price/value reference.
- Missing aptitude maxima: score aptitude by absolute range only.
- Missing panel stats: score from aptitudes, growth, points, and skill count where possible.
- Missing level: use no level-based formula and warn; do not guess from pet icon.

## Multi-Screenshot Merge

- Prefer explicit numeric text over visual bars.
- Prefer attribute/add-point screenshot for five attribute points.
- Prefer aptitude/basic screenshot for aptitudes and growth.
- Prefer marketplace/detail screenshot for price, skill count, visible skills, lifespan, and game score.
