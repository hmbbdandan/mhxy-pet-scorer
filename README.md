# 梦幻西游手游宝宝评分 Skill

`mhxy-pet-scorer` 是一个 Codex skill：输入梦幻西游手游召唤灵截图，抽取资质、成长、面板、技能和金币价格，再使用透明规则给出强度、培养潜力和性价比评分。

## 当前能力

- 覆盖攻宠、法宠、血宠、配速、龟速五类模板。
- 从标准化 JSON 计算战斗分、潜力分、综合分和相对性价比分。
- 使用游戏截图实测数据回归验证面板公式。
- 当价格或技能名称缺失时，保守降级并输出警告。

详细需求、进度和待开发任务见 [docs/REQUIREMENTS.md](docs/REQUIREMENTS.md)。

## 使用方式

将仓库目录安装到 `~/.codex/skills/mhxy-pet-scorer`，重启 Codex 后上传宝宝截图并使用：

```text
用 $mhxy-pet-scorer 评估这只宝宝，主要看值不值得买。
```

评分脚本也可以单独运行：

```bash
python3 scripts/score_pet.py pet.json
```

## 本地验证

```bash
python3 tests/test_score_pet.py
python3 ~/.codex/skills/.system/skill-creator/scripts/quick_validate.py .
```

## 协作原则

- OCR/视觉识别与规则评分分开：截图识别可迭代，`score_pet.py` 对同一 JSON 必须稳定输出。
- 调整权重前先增加或更新测试样例。
- 市场价格按区服和时间变化，v1 的 `value_score` 只能作为相对参考，不应宣传为成交价预测。
