---
name: mhxy-pet-scorer
description: Score and evaluate 梦幻西游手游 summon pets from pet detail, aptitude, attribute, skill, or marketplace screenshots. Use when the user uploads or describes a 梦幻西游手游宝宝/召唤灵 image and wants a rule-based 100-point assessment, combat score, growth/aptitude potential, skill quality, price/value judgment, buying advice, or comparison between pets.
---

# 梦幻西游手游宝宝评分

## Workflow

1. Extract fields from the screenshot(s): price, level, game score, skill count, skills, panel stats, five attribute points, aptitude values and maxima, growth, lifespan, 元宵, 炼兽珍经, 如愿丹, and 生宵元宵 when visible.
2. For visible skill icons, query `assets/skill-icons/` with `scripts/skill_icon_library.py`. Read `references/skill-icon-library.md` for commands. Use only matches above the configured threshold; report lower-confidence candidates for manual review.
3. When estimating price/value, collect current server prices for recognized advanced skill books when available. Pass them as `market.skill_book_prices`; never invent missing prices.
4. Normalize the extracted data to the schema in `references/field-schema.md`.
5. Run `scripts/score_pet.py` with the normalized JSON whenever enough numeric fields are available. Use the script output as the scoring baseline.
6. Explain the result in Chinese with conclusions first. Put important summary sentences in blue bold HTML:
   `<span style="color:#1677ff"><strong>...</strong></span>`.
7. Always show a short recognition confidence section before the final evaluation. Mark fields as high/medium/low confidence and ask for corrections only for fields that materially affect the score.

## Output Format

Use this order:

1. Blue bold one-sentence conclusion.
2. Score table:
   - 综合强度分
   - 战斗强度分
   - 培养潜力分
   - 性价比分, or `无法计算` if price is missing
   - 类型判断
3. Recognition confidence and extracted fields.
4. Main reasons: 优点, 短板, 适合用途.
5. Buying/training advice. Keep price advice cautious unless the user provides server-market samples.

## References

- Read `references/field-schema.md` when standardizing screenshot fields or combining multiple screenshots.
- Read `references/scoring-rules.md` when explaining formulas, weights, thresholds, or why a score changed.
- Read `references/skill-icon-library.md` when identifying skill icons or adding labeled templates.
- Use `scripts/skill_icon_library.py` to maintain and query the local icon library instead of guessing icon names.
- Use `scripts/score_pet.py` for deterministic scoring instead of hand-calculating repeated formulas.

## Scoring Defaults

- Default purpose is `综合用途` when the user does not specify PVP, task, buying, selling, or training.
- Overall strength never includes price. Price only affects `value_score`.
- If skills are not recognized, still score panel stats, aptitudes, growth, and skill count; warn that skill quality confidence is low.
- If multiple screenshots disagree, prefer the clearest and most complete numeric field, and mention the conflict.
