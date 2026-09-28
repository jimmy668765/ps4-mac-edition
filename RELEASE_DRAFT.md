# 0.1.2 Private Review 1 — unofficial Mac compatibility build

私有审阅稿，不是正式公开发行，也不是上游官方版本。

## 下载内容
- `PS4-Mac-Edition-0.1.2-Review.dmg`：通用默认目录、仅稳定核心的审核安装包。
- `PS4-Mac-Edition-source-v0.1.2-review.1.tar.gz.part001` 至 `.part011`：完整稳定核心、启动器及已初始化源码依赖快照的 11 个分卷；须全部下载后合并。
- 合并方法见仓库 `docs/SOURCE_DOWNLOAD.md`。只安装应用无需下载源码分卷。
- `SOURCE-MANIFEST.json`：源码文件 SHA-256 清单。
- `BUILD-MANIFEST.json`：运行组件及版本清单。
- `SHA256SUMS.txt`：附件校验值。

GUI 为 ARM64，核心为 x86_64/Rosetta；前置检查要求 macOS 26+。
已有试玩证据仅来自一个 M4 / macOS 26.5 的限定游戏样本。
本次新包通过 6 项原生 CLI 检查，工具/策略单元测试 15 项通过；不是新一轮游戏验收。

不包含游戏、固件、密钥、存档、个人配置或私人诊断日志。不要覆盖当前可用安装。
默认数据目录为 `~/Library/Application Support/PS4MacEdition`，不会自动使用旧的自定义目录。

**不能原样公开：** 可执行文件仍含编译路径；依赖许可/对应源码、干净环境安装、
下载后的系统行为、真实截图和最终人工批准仍待完成。未经 Developer ID 签名、未公证。
当前 ad-hoc 完整性通过不代表 Gatekeeper 接受；不建议关闭系统安全保护。

Review the README and docs/REVIEW_CHECKLIST.md before any public-release decision.
Source snapshot does not yet close Qt SDK and graphics-library source/license obligations.
