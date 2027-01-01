# HMTG v1.0.3 附件补查记录

- 上游 Release：`HMTG1.0.3`（Release ID `328627750`）
- 补查时间：2026-12-31T20:59 UTC
- 结论：GitHub Release API 与 Release 展开页均显示该版本没有上传资产；按常见命名探测的 11 个候选下载地址均未取得安装包。
- 已保留的替代材料：
  - `HMTG1.0.3` 标签 Git 引用、提交历史和源码快照；
  - 三个标签均指向同一提交 `03d0fd0a1195a8ef6030a5c52629cea93a7554f9`；
  - Git LFS 对象归档 `HMTG_Archive-git-lfs-objects.tar.gz`；
  - 两个 fork 的 Release 检查结果；
  - 原始 HTTP 探测、GitHub CLI 下载错误和 Release 展开页 HTML。

本次没有用其他版本的 HAP 冒充 `HMTG1.0.3.hap`。若后续从作者官网、网盘、群文件或其他可信来源取得原始包，应校验 SHA-256、签名和版本号后再作为新的恢复资产上传。
