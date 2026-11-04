# 配套升级与关系索引维护

Core 与 GPCS-API 需要使用配套版本。本说明针对已有服务的升级，不替代各环境的安装、启动配置。

## 升级顺序

1. 停止 API worker，以及会写入同一数据集的导入、维护脚本；记录当前两库版本。
2. 备份数据集、展示配置和上传原件，保留原来的存放路径。
3. 更新 Core 和 API。新旧读写进程不能同时操作同一数据集。
4. 为每个已有数据集重建关系索引，确认成功后再启动服务。
5. 用一个已有元件检查详情和关系分页；查看 API 时还应检查原件下载。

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

Python 调用入口仍是 `rebuildRelationships(config)`，不负责命令行输出。

重建失败时先检查数据路径、权限和源文件是否完整。源保存曾中断时，应先修复或恢复源数据，再重建；不能靠反复重建掩盖不完整源数据。

## 兼容与回退

旧脚本如果直接追加或修改 `sequence.regions`，需按[序列标注说明](sequence-annotations.md)迁移到显式编辑方法。HTTP 中的 regions 仍为数组。

回退前同样停止相关进程，先保留当前数据副本，再配套恢复旧版本和升级前的数据、配置及原件。旧版本写入新数据可能丢失新增的标注和历史字段。恢复升级前备份会撤销升级后的数据改动，这些改动需先另行保存和处理。

关系索引是可重建的派生数据，不能代替源数据备份。原件目录的位置及备份要求见配套 API 的 `docs/deployment.md`。
