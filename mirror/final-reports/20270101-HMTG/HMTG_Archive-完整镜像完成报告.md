# HMTG_Archive 完整镜像与遗留项复核报告

生成时间：2027-01-01 05:03（北京时间）

## 1. 本次主任务：YuanChu-Tec/HMTG_Archive

- 上游仓库：<https://github.com/YuanChu-Tec/HMTG_Archive>
- 目标仓库：<https://github.com/Xihuan520/HMTG_Archive>
- 主归档 Release：<https://github.com/Xihuan520/HMTG_Archive/releases/tag/mirror-archive-20270101-044359>
- 上游默认分支：`main`
- 上游 HEAD：`4f503e90f6f7da6d120362af503602593d398932`
- 镜像元数据最终提交：`72340adc62272be309f3bf03374b918f3ddff3dc`
- 许可证：GPL-3.0

### 已保留内容

- 17 个 Git 提交、1 个分支、3 个标签、1 个 PR 引用。
- Issue 1 个、PR 1 个；正文、评论、时间线、Review、Review 评论、改动文件和提交记录均已归档。
- 2 个上游 Release HAP 安装包：
  - `HMTG1.0.2.hap`，89,626,286 字节；
  - `HMTG1.0.4.hap`，103,956,935 字节。
- 3 个标签中，`HMTG1.0.2`、`HMTG1.0.3`、`HMTG1.0.4` 均指向同一提交 `03d0fd0a1195a8ef6030a5c52629cea93a7554f9`。已上传一份去重的原始标签源码包，并在 JSON 中保留完整标签映射。
- Git LFS：
  - 780 个 LFS 文件；
  - 已推送至目标仓库；
  - 离线对象包 `HMTG_Archive-git-lfs-objects.tar.gz` 为 537,710,477 字节；
  - `RESTORE-LFS-OBJECTS.sh` 可恢复对象并执行 `git lfs fsck`。
- 主 Release 共 28 个资产，包含 Git Bundle、源码包、GitHub 元数据包、HAP、LFS 对象、校验和、验证 JSON、补查证据和恢复脚本。

### 校验结果

主流程 `VERIFY.json` 状态为 `complete`：

- 远端引用与本地待比较引用无 mismatch；
- 上游提交是镜像提交的祖先；
- `git bundle verify` 通过；
- 主归档校验和全部通过；
- Release 主资产无缺失；
- 初次抓取的 8 个外部/Release 附件全部成功，失败数为 0。

补充资产的 11 个文件通过 `SUPPLEMENTAL-SHA256SUMS.txt` 校验。追加的 v1.0.3 说明文件另有独立校验清单。

### 唯一确认的官方附件缺口

`HMTG1.0.3` 官方 Release 存在，但 GitHub Release API 和 Release 展开页均显示附件数为 0。已完成：

- 11 个常见 HAP/APK/ZIP 文件名的 HTTP 探测；
- `gh release download HMTG1.0.3` 复现；
- 2 个 fork 的 Release 检查；
- 标签源码、Git 历史和 LFS 对象保留；
- 对空标准输出文件的 GitHub 400 限制进行说明，并保留原始空文件记录。

没有用其他版本的 HAP 冒充 `HMTG1.0.3.hap`。若之后从作者官网、网盘、群文件或其他可信来源取得该安装包，应先校验 SHA-256、签名和版本号，再作为新的恢复资产上传。

## 2. 历史批处理未完成项复核

### go-hashids

- 最终修复 Release：<https://github.com/Xihuan520/go-hashids/releases/tag/archive-repair-20270101-020150>
- 最终 `VERIFY.json`：`ok=true`。
- Git 引用、4 个校验文件、5 个 Release 资产和 Bundle 校验均通过。

### pool

- 最终修复 Release：<https://github.com/Xihuan520/pool/releases/tag/archive-finalrepair-20270101-043940>
- 最终 `VERIFY.json`：`ok=true`。
- Git 引用、4 个校验文件、5 个 Release 资产和 Bundle 校验均通过；`mirror/archive` 元数据分支也已推送。

### netpulse

- Release：<https://github.com/Xihuan520/netpulse/releases/tag/mirror-archive-20261231-200712>
- 初次报告中的 6 个 Actions Jobs 接口错误已重新处理。
- 6 个 Job 日志全部补取并上传：
  - 49210631159、49206774271、49204073031、49203659879、49203204271、49203148541。
- 复核清单和日志恢复说明已上传到同一 Release。

### iDock-Pro-Max

- Release：<https://github.com/Xihuan520/iDock-Pro-Max/releases/tag/mirror-archive-20270101-040057>
- 12 条历史警告已分类并上传 `legacy-warning-review.json` / `legacy-warning-review.md`：
  - 8 条是包含 `$VAR` 或 `${VAR}` 的 CI 构建模板 URL，不是可直接下载的固定 Release 附件；
  - 3 条是 Sourcegraph 徽章 URL，当前返回 403 HTML；
  - 1 条使用 `.invalid` 保留测试域名，本身不是真实下载地址。
- 这些项目的工作流定义、源码、Release 元数据和已有附件仍保留在原归档中；没有伪造依赖二进制或第三方徽章。

## 3. 安全与保留策略

本次操作：

- 未强制推送已有分支或标签；
- 未删除任何 GitHub Release、Release 资产、仓库、分支、标签或本地历史目录；
- 对已存在的同名归档文件仅使用新增 Release 资产或 `--clobber` 同名覆盖；
- 所有失败响应、空文件说明和无法恢复的外部资源均保留为 JSON/Markdown 证据。

## 4. 关键本地目录

- HMTG 运行目录：`/home/user/HMTG_Archive-mirror-20261231-203927Z`
- HMTG 聊天报告副本：`/home/user/Doubao/chats/38463027843696642/HMTG_Archive-mirror-report`
- 历史警告复核脚本：
  - `/home/user/mirror-automation/close_legacy_warnings.py`
  - `/home/user/mirror-automation/recover_netpulse_actions_logs.py`

## 5. 追加 GitHub 归档

最终报告、46 个证据文件、自动化脚本、运行日志、校验和与 v1.0.3 补查记录已提交到目标仓库 `main`：

- 追加提交：`6585a771019fe4971d81df1a24a733d5d18eb854`
- 提交目录：`mirror/final-reports/20270101-HMTG/`
- 证据压缩包：`HMTG_Archive-final-evidence-20270101.tar.gz`（37,124 字节）
- 压缩包校验文件：`HMTG_Archive-final-evidence-20270101.sha256`
- 上述文件已上传至原 Release，Release 资产总数为 30。
