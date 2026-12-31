# HMTG_Archive 完整镜像归档

- 上游仓库：https://github.com/YuanChu-Tec/HMTG_Archive
- 镜像仓库：https://github.com/Xihuan520/HMTG_Archive
- 归档生成时间：2026-12-31 20:48:52 UTC
- 上游默认分支：`main`
- 上游 HEAD：`4f503e90f6f7da6d120362af503602593d398932`
- 镜像归档 Release：https://github.com/Xihuan520/HMTG_Archive/releases/tag/mirror-archive-20270101-044359

## 已保留内容

- Git 提交总数（含全部可达引用）：**17**
- 分支：**1**；标签：**3**；PR 引用：**1**
- Issue：**1**；PR：**1**；评论、时间线、Review、Review 评论、改动文件和提交均已导出。
- 外部链接：**48**；成功下载的可识别附件：**8**；失败：**0**。
- Wiki：`上游无可用 Wiki 或已关闭`。
- GitHub Actions 运行记录、工作流定义和可取得的日志已保存。
- 归档 Release 包含 Git Bundle、源码包、完整元数据包、SHA256 校验和与机器可读验证报告。

## 目录

```text
mirror/github/           # 仓库、Release、标签、分支、Actions 等 API 元数据
mirror/issues/           # Issue 正文、评论和时间线
mirror/pulls/            # PR 正文、评论、Review、文件和提交
mirror/attachments/       # 可直接下载的图片、文档、压缩包和 Release 附件
mirror/wiki/             # Wiki Git 历史（如存在）
mirror/external-urls.json # 源码中提取的全部外部 URL
mirror/INDEX.md          # Issue/PR 总索引
mirror/scripts/          # 可复跑的自动化脚本
```

## 复跑与校验

```bash
python3 mirror/scripts/hmtg_full_github_mirror.py \
  --up YuanChu-Tec/HMTG_Archive --target Xihuan520/HMTG_Archive --repo HMTG_Archive \
  --run-root /home/user
sha256sum -c SHA256SUMS.txt
git bundle verify <bundle-file>
```

## 边界与失败记录

本镜像不在线创建或改写上游 Issue/PR；协作数据以 JSON、补丁和 Git 引用形式归档。
若附件因上游删除、签名过期、权限不足或第三方限流无法取得，会保留 URL、HTTP 错误和失败清单，不会伪造文件或删除既有归档。

本次自动化抓取没有记录失败项。

## 许可证

上游许可证：**GPL-3.0**；源码与历史的版权归属原作者，详见上游 `LICENSE`。

## 最终镜像提交

`e74cb8d43d875669942826fa7dee7efad32d8761`
