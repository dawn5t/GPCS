# 序列标注的读取与修改

当前 feature 以值记录随序列保存，包含 label、type、strand、segments、coordinateSystem、qualifiers、status 和 source。通过 features 集合中的零起点位置定位，并携带读取时的原值确认修改。

## 编辑入口

```python
from copy import deepcopy

sequence.annotate(0, 4, "示例标注")
index = 0
original = deepcopy(sequence.features[index])
sequence.editAnnotation(index, expectedFeature=original, label="更新后的名称")

# 每次操作后重新取得原值。删除会移除整条 feature，包括所有区间。
original = deepcopy(sequence.features[index])
sequence.removeAnnotation(index, expectedFeature=original)
```

坐标采用从零开始、左闭右开区间。index 必须是范围内的整数，负数和布尔值会被拒绝。expectedFeature 与当前位置的完整值不符时抛出 ValueError，调用者需重新读取后决定操作。

`editAnnotation` 支持 label、segments、strand、featureType、qualifiers。省略或传入 None 的字段保持原值。通过校验后先保存独立历史快照，再替换当前记录。无实际变化的编辑正常返回。非法编辑和原值冲突在修改前拒绝。

修改序列使用 `updateSequence`，它保存旧序列与标注快照，并将原标注设为 stale。失效标注可按原值确认删除。原始来源用于追溯，编辑历史记录后续修改。`annotate` 沿用已有追加约定，忽略重复或无效区间。

## 存取与并发

Repository 保存元件时，由 SequenceFactory 将序列、当前标注、来源和历史写入同一个 sequence.json。写入采用同目录临时文件与原子替换。整个元件的多文件写入由现有批次和失败状态协调。

在多进程环境中，将读取、修改和保存全部放入同一个 `relationshipBatch(config, eager=True)` 范围，在读取前就取得写入锁。expectedFeature 校验的是当前内存对象，文件并发由批次协调。features 仍为字典列表，直接修改会绕过校验和历史记录，应使用显式修改方法。

## 旧调用与旧数据

- 旧 `editAnnotation(featureID, ...)` 和 `removeAnnotation(featureID)` 调用需改为上面的 index 与 expectedFeature。
- `regions` 为只读快照，条目有 start、stop、text。编辑后重新读取。旧 RegionAnnotation 构造输入、合法 regions JSON 以及 HTTP regions 数组继续可读。旧 regions 坐标约定未知时保留 unverified 状态。
- 已知旧格式在读取时转换，原文件到显式保存时才更新。旧 feature 序列摘要失配转为 stale，来源扩展字段与历史内容保留。未知版本、损坏 JSON、缺字段的 regions 或显式 features 为 null 会报告 UnsupportedSequenceData。
- 当前保存及查询输出移除 feature.id、featuresVersion、sequenceSha256。旧历史快照可以保留原有字段。网页按响应中的位置生成选择 key，刷新后重新选择。
- 原件 sha256 继续服务于来源与下载完整性，默认展示配置中的序列摘要继续用于元件身份匹配。

升级和回退步骤见[部署说明](deployment.md)。
