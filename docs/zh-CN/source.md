# TB522FU 内核源码与构建说明 · v1.0.0

[English](../source.md) · [简体中文首页](../../README_zh-CN.md) · [来源与许可](provenance.md)

v1.0.0 的 96 MiB 启动镜像使用开发密钥签名，已在国行联想拯救者 Y900 13（TB522FU）上实测。

| 实测文件 | SHA-256 |
| --- | --- |
| 完整启动镜像 | `71663c22cf610b0e3704b425525aac5717040a7dd4881be58621577eaa68d132` |
| 镜像内未压缩的内核 `Image` | `420f6cd636ed3050e529b56689bdebfa1cdd40dd018135a8a9f042628a8a42ce` |

将 `PATH_TO_BOOT_IMG` 换成下载的启动镜像路径，离线核对这两个摘要。

```sh
python3 -B scripts/package.py verify-release PATH_TO_BOOT_IMG
```

## 源码树与源码包

在 [source 分支](https://github.com/kyndexx/tb522fu-droidspaces-kernel/tree/source)浏览内核源码，或查看 [TB522FU 相对 Google GKI 6.6.139 的改动](https://github.com/kyndexx/tb522fu-droidspaces-kernel/commit/7c908b88745dec9ae221d54d6b75cbccca7bc503)。
分支根目录与 [kernel-source-v1.0.0.tar.xz](https://github.com/kyndexx/tb522fu-droidspaces-kernel/releases/download/v1.0.0/kernel-source-v1.0.0.tar.xz) 里的 `source/` 目录一致。请在区分文件名大小写的 Linux 文件系统上解压。GitHub 为 `v1.0.0` 标签自动生成的压缩包只包含构建脚本、清单和补丁等仓库文件。

公开的源码树已包含 SYSVIPC 补丁。构建脚本会另行同步源码到 `work/src/`，编译适配版时在该目录应用补丁。

| `source/` 下的路径 | 内容 |
| --- | --- |
| `common/` | 已应用补丁的 Android 通用内核、接口头文件、Kbuild、Kconfig、许可证和模块验签公开证书 |
| `tb522fu/` | 设备配置片段和对应的 Bazel 规则 |
| `build/kernel/`、`build/bazel_common_rules/`、`kernel/configs/` | Android 构建规则、配置和清单指定的四个符号链接 |
| `tools/mkbootimg/` | 封装启动镜像用到的四个脚本 |
| `avb/avbtool.py` | AOSP avbtool 1.4.0，用于写入外层 AVB 页脚 |

源码包根目录的 `configs/tested.config` 保存了实测镜像的完整配置。
`sched.h` 末尾的修改声明及头文件还原方法见[来源与许可](provenance.md)。
Kleaf 的 `sysroot` 和 `cxx_extractor` 链接指向的预编译工具只在同步后的 `work/src/` 中提供。

源码包省略了两个与构建无关的测试文件，即 x86 SGX 自测密钥 `tools/testing/selftests/sgx/sign_key.pem` 和 perf 测试程序 `tools/perf/tests/pe-file.exe`。包内不含设备分区转储或签名私钥。

## 使用固定版本的输入构建

构建需要联网的 x86_64 Linux 主机、Bash、Git、Python 3.10 或更高版本、Android Repo 和 OpenSSL。环境配置见 [AOSP 内核构建指南](https://source.android.com/docs/setup/build/building-kernels)。

在 `main` 分支的仓库根目录或解压后的源码包根目录执行。只编译适配版时，将 `pair` 换成 `candidate`。

```sh
python3 -B scripts/prepare.py --fetch
python3 -B scripts/sync.py
bash scripts/build.sh pair
```

1. `prepare.py` 校验 Google CI 构建 16023396 的文件，提取原版内核配置和公开的 X.509 证书。
2. `sync.py` 按清单检出 34 个项目到 `work/src/`，包括主机依赖、Clang r510928、用于 GKI 内层签名的 avbtool 1.3.0 和 Kleaf 写入版本号所需的 Git 元数据。
3. `build.sh pair` 使用 `--config=stamp --lto=none` 依次编译原版（`baseline`）和适配版（`candidate`）。编译适配版时，脚本在干净的源码树上应用一次补丁，退出时撤销临时改动。

`work/out/<mode>/comparison.json` 记录符号表、配置和部分结构体的 BTF 布局对比结果。
未压缩的 `Image` 必须包含 `vmlinux` 的完整 `.BTF` 段。重新编译前移走整个输出目录，避免混用构建产物。

这套脚本整理于 v1.0.0 构建之后，已通过输入和补丁检查，尚未验证完整的重编译和签名流程。

## 封装独立的开发镜像

将两把不同的 RSA-4096 私钥以 PEM 格式保存在本机工作区之外。文件归当前用户所有，权限设为 `0600`。
`GKI_KEY` 和 `BOOT_KEY` 分别指定内层和外层签名私钥的路径。

```sh
python3 -B scripts/package.py build --gki-key "$GKI_KEY" --boot-key "$BOOT_KEY"
```

从源码包构建时，可加上 `--avbtool source/avb/avbtool.py` 使用随包提供的外层签名工具。
脚本用同目录的 `vmlinux` 和符号表核对适配版 `Image`，封装并验证签名后输出 `work/out/tb522fu/boot.img`。

本地构建使用不同的密钥和盐值，元数据也可能与发布版不同。新镜像需单独实测。

v1.0.0 实测时使用标准 fastboot 客户端手动指定单个启动分区，未使用自定义安装脚本。
**使用开发签名镜像期间，须保持引导加载程序解锁。切勿刷入 Kleaf 生成的通用启动镜像或裸内核文件 `Image`。**

## 生成源码包

运行过 `python3 -B scripts/prepare.py --fetch` 后，即可生成源码包。

```sh
python3 -B scripts/source.py --fetch
```

`work/kernel-source-v1.0.0.tar.xz` 仅包含清单指定的项目文件、公开证书、指定版本的上游 Git 对象和已校验的封装工具。打包无需设备、签名私钥、已编译镜像或完整工具链。
