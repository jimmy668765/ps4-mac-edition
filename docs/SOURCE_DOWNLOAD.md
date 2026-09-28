# 完整源码分卷 / source snapshot parts

仅下载应用：选择 `PS4-Mac-Edition-0.1.2-Review.dmg` 即可，不需要源码分卷。

本次私有网络上传中，单个大型源码归档超时。因此将同一份已逐文件校验的源码归档分为
11 个不超过 32 MiB 的分卷；不是精简源码，也没有删掉依赖来缩小体积。

## 恢复源码快照

1. 下载 `.part001` 至 `.part011` 全部 11 个文件，放在同一目录。
2. 在该目录运行：

```sh
cat PS4-Mac-Edition-source-v0.1.2-review.1.tar.gz.part??? > PS4-Mac-Edition-source-v0.1.2-review.1.tar.gz
shasum -a 256 PS4-Mac-Edition-source-v0.1.2-review.1.tar.gz
```

将结果与 `SOURCE-MANIFEST.json` 中的 `archive_sha256` 或 `SHA256SUMS.txt` 的对应条目比对。
**校验相符后**再解压：

```sh
tar -xzf PS4-Mac-Edition-source-v0.1.2-review.1.tar.gz
```

如果下载了全部附件并完成合并，也可运行 `shasum -a 256 -c SHA256SUMS.txt` 验证全套文件。
快照包含 49,518 个普通文件及 23 个符号链接；归档中的所有者身份元数据已移除。
主代码与安装包的稳定核心变体对应，不包含候选核心的额外位移过滤变更。
后续下载说明的文档提交不改变此快照中的代码。

English: download all eleven numbered parts, concatenate in lexical order, verify the
result against SOURCE-MANIFEST.json, then extract. Ordinary app users only need the DMG.
This is the complete core/launcher source snapshot and initialized source dependencies,
not a certification that Qt SDK and graphics binary license/source obligations are closed.
