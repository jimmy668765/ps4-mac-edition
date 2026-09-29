# 0.1.3 私有审阅包与对应源码

安装包：`PS4-Mac-Edition-0.1.3-Review.dmg`。
源码：同一 `v0.1.3-review.1` 草稿中的所有 `PS4-Mac-Edition-source-v0.1.3-review.1.tar.gz.part???`。
它们是一个归档的顺序分卷，不是多个产品版本。发布草稿只有上传与校验完成后才算交付；
本文是文件命名与复原方式，不是上传成功证明。

下载全部分卷、`SOURCE_PARTS_SHA256SUMS.txt`、`SOURCE_SHA256SUMS.txt`、
`SHA256SUMS.txt` 和源码 manifest 后，在同一目录执行：

```sh
shasum -a 256 -c SOURCE_PARTS_SHA256SUMS.txt
cat PS4-Mac-Edition-source-v0.1.3-review.1.tar.gz.part??? > PS4-Mac-Edition-source-v0.1.3-review.1.tar.gz
shasum -a 256 -c SOURCE_SHA256SUMS.txt
tar -xzf PS4-Mac-Edition-source-v0.1.3-review.1.tar.gz
```

源码包带当前统一核心、启动器、已固定源码子模块、构建工具和逐文件校验 manifest。
不含游戏、固件、密钥、存档、本地适配配置或运行日志，也不是完整公开发行合规证明。
图形运行库、Qt SDK 等单独供应组件的许可/对应源码仍待闭环，详见 BUILD 与第三方声明。
旧 0.1.2 草稿继续保留，不能把它的源码分卷与此版本混合。
