# 序列标注的读取与修改

`PartSequence.regions` 是兼容旧读取方式的只读快照，返回条目包含 start、stop、text。遍历和索引读取保持可用，追加、修改条目、删除或重新赋值会报错；编辑后需重新读取 regions。旧 RegionAnnotation 输入及存储中的 regions JSON 仍支持，HTTP 中仍返回数组。

## 编辑入口

```python
sequence.annotate(0, 4, "示例标注")
sequence.editAnnotation(featureID, label="更新后的名称")
sequence.editAnnotation(featureID, segments=[{"start": 0, "stop": 4}], strand=-1)
sequence.removeAnnotation(featureID)
```

坐标采用从零开始、左闭右开区间。featureID 应使用 `sequence.features` 中的完整 ID，不用 regions 的位置编号。删除操作作用于整条 feature，包括多段标注。

`editAnnotation` 可修改 label、segments、strand、featureType、qualifiers；省略或传入 None 的字段保持不变。编辑保留原 ID、来源信息、序列绑定和状态；成功编辑或删除会保存独立的修改前快照，无实际变化时不增加历史。

`annotate` 保持原有追加行为：重复或无效区间会被忽略，不额外创建历史快照。

## 来源与限制

来源信息描述原始导入，后续修改通过 annotationHistory 区分。文本修改不会把旧的、不完整或不确定的坐标自动认证为有效坐标。修改坐标和链向要求标注已导入且具有明确的局部坐标。

不存在的 ID 抛出 KeyError；空 ID、歧义 ID 和非法值在修改前拒绝。失效或与当前序列不匹配的标注不能编辑，但可按 ID 显式删除。

features 为兼容保留字典列表，直接修改字典会绕过校验和历史记录。应通过上述方法编辑，再由 Repository 保存元件。这些方法不提供并发更新保护或自动重新标注；HTTP API 也没有新增标注编辑路由。共享记录定义见 `src/model/part/Annotation.py`。
