# 技能图标库

使用 `scripts/skill_icon_library.py` 维护本地技能图标模板库。模板存放在
`assets/skill-icons/`，索引文件为 `assets/skill-icons/index.json`。技能目录和高级技能书
价格字段存放在 `assets/skill-icons/catalog.json`。

## 查看目录状态

```powershell
python scripts/skill_icon_library.py catalog
```

`template_status=pending` 表示已经登记技能名称，但还没有绑定可匹配的 PNG 模板。
`template_status=bound` 表示至少已经录入一个模板。

## 录入模板

优先使用清晰截图中的单个技能图标。每个技能可以录入多个分辨率或界面来源的变体。

```powershell
python scripts/skill_icon_library.py add `
  --name "高级必杀" `
  --image screenshot.png `
  --crop 44,568,123,123 `
  --variant detail-1172x914
```

## 识别单个图标

```powershell
python scripts/skill_icon_library.py match `
  --image screenshot.png `
  --crop 44,568,123,123
```

## 批量裁剪与标注

截图布局不固定时，先确定左上角、单格尺寸、横纵步长、行列数，再批量裁剪。

```powershell
python scripts/skill_icon_library.py extract-grid `
  --image screenshot.png `
  --output-dir samples `
  --left 44 --top 568 `
  --cell-width 123 --cell-height 123 `
  --x-step 145 --y-step 128 `
  --cols 4 --rows 3 `
  --skill-count 7
```

标注后用 `add --name ... --image samples/slot-01.png` 逐个加入图标库。
录入后，对应技能的 `template_status` 会自动变为 `bound`。

## 批量识别

```powershell
python scripts/skill_icon_library.py recognize-grid `
  --image screenshot.png `
  --left 44 --top 568 `
  --cell-width 123 --cell-height 123 `
  --x-step 145 --y-step 128 `
  --cols 4 --rows 3 `
  --skill-count 7
```

只把 `recognized` 非空且置信度达到阈值的结果写入评分 JSON。低置信匹配应在回复中
列为待复核候选，不要猜测技能名称。默认还要求第一名与第二名的相似度差距达到
`0.04`；差距不足时返回 `ambiguous=true`。属性吸收等外观相近的技能尤其需要保留
人工复核。
