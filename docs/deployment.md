# 配套升级与关系索引维护

Core 与 GPCS-API 需要使用配套版本。本说明针对已有服务的升级，不替代各环境的安装、启动配置。

## 升级顺序

1. 停止 API worker，以及会写入同一数据集的导入、维护脚本；记录当前两库版本。
2. 备份数据集、展示配置和上传原件，保留原来的存放路径。
3. 更新 Core 和 API。新旧读写进程不能同时操作同一数据集。
4. 为每个已有数据集重建关系索引，确认成功后再启动服务。
5. 用一个已有元件检查详情和关系分页；查看 API 时还应检查原件下载。

## 数据与索引的分工

业务数据继续保存在数据集文件中。每个数据集的 `.relationships/index.sqlite3` 保存可重建的关系索引，`coordination.sqlite3` 协调跨进程读写，`state.json` 记录发布状态。DELETE 日志模式的要求针对 SQLite 协调库。

## 初始化和重建索引

在 Core 的 `src` 已加入 `PYTHONPATH` 的环境中运行：

```sh
python -m cli.rebuild_relationships --static-path /path/to/dataset
```

参数必须是该数据集实际的 `config.staticResource.staticPath`，不是仓库根目录，也不是包含多个数据集的上级目录。多数据集需分别执行。成功时输出含 `status: "ready"` 的 JSON，失败时以非零状态退出。

正常保存会自动维护索引；首次升级、外部脚本直接改过源文件，或需要修复索引时，才使用显式重建。关系 GET 不会扫描源库或自动重建。

协调库使用默认的 DELETE 日志模式，不支持改为 WAL。若原有实验环境已改成 WAL，先停止所有相关进程，再离线检查、切回 DELETE；不要在运行中删除或替换协调文件。

旧命令仍可使用：

```sh
python -m application.maintenance.RebuildRelationships --static-path /path/to/dataset
```

Python 重建入口是 `application.maintenance.RebuildRelationships.rebuildRelationships(config)`。直接使用基础设施索引的写入脚本需迁移到此入口，或用 `model.relationship.Maintenance.createRelationshipIndex(config.staticResource)` 组装扫描回调。只读索引可以直接构造；缺少扫描回调的重建和修改会在写入前报错。

新 generation 采用 UTC 时间及随机后缀，例如 `20261106T082005123456Z-` 后接完整 UUID 十六进制值。旧纯 UUID 标识仍可读取。时间用于人工核查，相等比较和写入协调决定发布状态。

重建失败时先检查数据路径、权限和源文件是否完整。源保存曾中断时，应先修复或恢复源数据，再重建；不能靠反复重建掩盖不完整源数据。

## 兼容与回退

本次需要同步更新 Core、API 和网页消费者。Core 列表查询使用 `propertyDetails` 返回当前页的全部属性，替代 `strengthDetails`。API 在通用属性中选取默认强度，继续返回列表 strengthSummary 和详情 strengthDisplayDefault。

measurementID 改为十六进制摘要，移除 `content-v1:` 前缀。保存过旧标识的外部调用者需要重新获取当前标识。strength-display.json 按元件与测量条件配置，现有条件配置可继续使用。

活动标注及详情响应移除 feature.id、featuresVersion 和 sequenceSha256。旧文件读取时转换，显式保存时写入新格式；旧 feature 摘要失配转换为 stale。未知版本或非法结构明确报错，API 返回 422。转换前先备份源数据。

旧脚本如果直接追加或修改 `sequence.regions`，需按[序列标注说明](sequence-annotations.md)迁移到显式编辑方法。HTTP 中的 regions 仍为数组。

回退前同样停止相关进程，先保留当前数据副本，再配套恢复旧版本和升级前的数据、配置及原件。旧版本写入新数据可能丢失新增的标注和历史字段。恢复升级前备份会撤销升级后的数据改动，这些改动需先另行保存和处理。

关系索引是可重建的派生数据，不能代替源数据备份。原件目录的位置及备份要求见配套 API 的 `docs/deployment.md`。

StrengthSelection.reason 已改名为 selectionOutcome，表示默认强度的选择结果。直接调用该 Python 接口的脚本需更新属性名，并配套升级 API。HTTP 的 strengthSummary.reason 保持兼容；数据文件无需迁移。
