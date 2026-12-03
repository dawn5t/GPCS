# 实验条件查询

`ExperimentQuery(config).search(hosts=None, conditions=None, pageSize=20, cursor=None, *, checkConditionFields=False)` 查询当前 `config.staticResource` 数据集。条件使用 `application.query.ExperimentSearch.ExperimentCondition(field, op, value, unit=None, scope='effective')`，返回 `ExperimentSearchPage` 及独立的实验、条件证据 DTO。

宿主按去除首尾空格、忽略大小写的等值匹配，多个宿主取并集。最多三个条件取交集。`experiment` 使用实验整体条件；`record` 使用单条测量的条件；`effective` 优先使用记录同名条件，否则使用整体条件。宿主和记录条件必须在同一条记录上成立。字段名称忽略大小写，原始名称和值用于展示。字符串支持 `eq`/`contains`，数值支持 `eq`/`lt`/`lte`/`gt`/`gte`。数值不进行单位换算，显式单位精确相等；省略单位仅匹配单位为空的数值，调用者应先明确所需单位。

返回的实验按 ID 升序去重，`total` 为同一授权数据集、同一 generation 的全部命中数。每个实验最多提供一条已核对的真实代表记录，`recordIds` 并非该实验全部测量记录。仅整体条件匹配且实验无测量时可无记录证据。宿主来自该记录所关联、仍存在的 Context，以 `conditions.name='host'`、`scope='context'` 表示。整体条件证据为 `scope='experiment'`；其 `recordId` 为 null 表示独立整体条件，为字符串表示该记录继承的有效整体条件。

游标绑定 generation、宿主、全部条件和 pageSize；继续查询必须保持这些参数。写入后的旧游标抛 `ExperimentCursorExpired`，索引不可用或页内源记录与投影不一致抛 `RelationshipIndexUnavailable`。输入无效抛 `ValueError`。pageSize 为 1–50；最多 20 个宿主、宿主及字段最多 128 字符、条件文本最多 512 字符、单位最多 64 字符。这些输入上限保证生成的续查游标可被后续请求读取。

开启 `checkConditionFields` 后，`conditionFieldChecks` 按不同原始请求字段名首次出现的顺序返回 `ExperimentConditionFieldCheck(field, state)`。例如 `Medium` 和 `medium` 各返回一项，取相同的字段状态。无条件时返回空列表，关闭时为 `None`。续查时可以切换此选项。

- `present` 表示字段见于当前数据集的整体或记录条件。实验命中时使用已有匹配证据，零项时在同一索引代次中补查。
- `absent` 表示本次补查遍历完当前数据集的投影，未见该字段。
- `unverified` 表示在补查限额内未见该字段。

字段状态覆盖该数据集内的所有宿主及条件层级。宿主、条件值、单位和作用域继续决定实验是否命中。新建或重建的索引在 `condition_fields` 表中物化所有归一化的条件字段名（`metadata.condition_fields_indexed = '1'`），零项补查直接通过主键查询在毫秒级确定 `present` 或 `absent`，无需逐条反序列化实验投影正文。若读取尚未重建的既有 schema 2 索引，则自动回退到有界投影扫描（最多读取 1,024 个投影、累计 64 MiB UTF-8 正文、单条 4 MiB、1.25 秒协作式时间限额，超限时返回 `unverified`）。开启 `infrastructure.relationship.Index` 的 DEBUG 日志可查看回退扫描的终止原因、读取正文量、耗时及超出截止点的时间。

## 索引与升级

本功能把 `.relationships` 索引升级为 schema 2。停写并备份源数据后，使用新版 Core 对每个数据集显式执行：

```shell
python -m cli.rebuild_relationships --static-path /path/to/dataset
```

成功后同时启用新版 Core/API。旧索引不会在 GET 时自动重建；未升级返回可重试错误。新的实验投影和已有关系在同一批次、同一协调锁下扫描和发布，包含实验元信息、整体条件及记录的 Context、宿主、条件和真实 record ID。不持久缓存完整测量值。相同 Context 与环境的重复测量仅保存一个代表，其适用范围限于本接口的宿主和环境条件谓词。

已就绪的 schema 2 实验投影可以直接用于字段核对。

查询持有同步读取协调锁，先筛宿主候选，再完成同记录条件与总数计算；当前页返回前读取源实验和关联 Context 验证证据。所有写入进程须遵守既有协调协议；外部直接修改源文件后必须停写并重建，不能依靠页内核对发现全库所有越过协议的修改。

回退需同时停止新旧进程，恢复旧代码及匹配的索引备份，或用旧 Core 重新构建旧索引；不要让 schema 1 和 schema 2 的写进程混用同一数据集。源实验存储格式没有变化。通用备份、恢复及协调文件要求见 [部署说明](deployment.md)。
