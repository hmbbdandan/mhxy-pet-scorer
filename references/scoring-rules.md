# Scoring Rules

Scores are deterministic guides, not official game ratings or guaranteed market prices. Keep explanations transparent and mention low-confidence fields.

## Panel Formulas

Use these formulas to verify extracted fields or reconstruct missing panel values:

- `物伤 = 等级 × 攻资 × 0.0025 + 力量 × 成长 × 1.6`
- `法伤 = 等级 × 法资 × 0.000845 + 魔力 × 成长 × 1.3`
- `物防 = 等级 × 防资 × 0.003345 + 耐力 × 成长 × 2.4`
- `速度 = 等级 × 速资 × 0.002087 + 敏捷 × 成长 × 1.6`
- `气血 ≈ 等级 × 体资 × 0.00289 + 体质 × 成长 × 7`
- `法防 ≈ 等级 × 法资 × 0.000605 + 成长 × (体质×0.3 + 魔力×0.8 + 力量×0.48 + 耐力×0.16)`; this is a screenshot-calibrated approximation.

Reference conversions at 79:

- Full-strength attack pet around 499 strength: `+100攻资≈+19.75物伤`, `+0.01成长≈+8物伤`, so `+0.01成长≈40攻资`.
- Full-magic spell pet around 496 magic: `+100法资≈+6.68法伤`, `+0.01成长≈+6.45法伤`, so `+0.01成长≈97法资`.

## Type Guessing

Respect an explicit user purpose first. Otherwise infer:

- 攻宠: physical damage and strength dominate.
- 法宠: magic damage and magic points dominate.
- 配速: speed is high relative to level, with survival stats.
- 龟速: speed is very low relative to level, with survival stats.
- 血宠: hp and defenses dominate while damage is secondary.

## Score Components

Output all scores on a 0-100 scale.

- `combat_score`: current battle usefulness for the guessed type.
- `potential_score`: future training value from skill count, aptitude/growth ceiling, and unused training resources.
- `overall_score`: `combat_score × 0.65 + potential_score × 0.35`; price is excluded.
- `value_score`: price/value reference only; omit when price is missing.
- `skill_book_market`: recognized catalog skill books, recognized advanced skills, known server book prices, missing prices, coverage, total book cost, retained-value adjustment, and `skill_book_value_score`.
- `fair_price_reference_gold`: transparent heuristic reference price used by `value_score`; it is not a guaranteed listing or transaction price.

## Template Emphasis

- 攻宠: physical damage, attack aptitude, growth, core physical skills, speed fit, survival.
- 法宠: magic damage, magic aptitude, growth, core spell skills, speed fit, survival.
- 血宠: hp, physical defense, magic defense, speed fit, survival skills.
- 配速: speed target, hp, defenses, survival skills.
- 龟速: low speed, hp, defenses, survival skills.

## Skill Groups

Physical core: `高级必杀`, `必杀`, `高级偷袭`, `偷袭`, `高级连击`, `连击`, `高级强力`, `强力`, `高级突进`, `突进`, `高级吸血`, `吸血`.

Spell core: `高级魔之心`, `魔之心`, `高级法术连击`, `法术连击`, `高级法术暴击`, `法术暴击`, `高级会心`, `会心`, `高级法术波动`, `法术波动`, `高级协力`, `协力`.

Survival/core utility: `高级神佑复生`, `神佑复生`, `高级强壮`, `强壮`, `高级反震`, `反震`, `高级防御`, `防御`, `高级固法`, `固法`, `高级幸运`, `幸运`, `高级隐身`, `隐身`, `高级敏捷`, `敏捷`, `迟钝`, `高级迟钝`.

Universal utility: `高级感知`, `感知`. `高级协力` applies to both physical and spell pets because it can raise either physical or spell damage.

## Price Guidance

`value_score` is a rough relative score. Do not claim it is a market price. Explain value as:

- high value: price is low for the computed strength and potential.
- medium value: price roughly matches rule score.
- low value: price is high unless user needs this exact role.

Skill-book prices are server-market inputs. Read default values from
`assets/skill-icons/catalog.json`, then override them with
`market.skill_book_prices` from the normalized JSON when the user provides
current server prices. Missing prices remain unknown.

Use a conservative retained-value adjustment:

- `skill_book_adjustment_gold = known_skill_book_total_gold × skill_book_value_retention`
- default `skill_book_value_retention = 0.35`
- add this adjustment only to `fair_price_reference_gold` and `value_score`
- never add book prices to `combat_score`, `potential_score`, or `overall_score`
