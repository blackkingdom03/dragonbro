# dragonbro · 打包成手机 App 的上手教程

这个文件夹传到 GitHub 以后，GitHub 会在云端自动做三件事，你不用在电脑上装任何开发软件：

1. 打出安卓安装包 `dragonbro.apk`，发给他就能直接装。
2. 打出 iPhone 安装包 `dragonbro-unsigned.ipa`（可选，要配 Apple ID 安装，见第 5 步）。
3. 发布一个网址。iPhone 用 Safari 打开它，"添加到主屏幕"后就是全屏 App；两个安装包也能从这个网址下载。

整个过程第一次大约 20–30 分钟，以后改了内容再上传，几分钟后自动更新。

---

## 第 1 步：注册 GitHub 账号

打开 https://github.com ，点右上角 Sign up，按提示用邮箱注册（免费）。

## 第 2 步：新建一个仓库

1. 登录后点右上角 `+` → `New repository`。
2. Repository name 填 `dragonbro`。
3. 选 **Public**（公开）。仓库里只有软件本身，没有任何训练记录；记录都存在各自的手机里。公开仓库用 GitHub 的云端打包是免费的。
4. 其他选项都不用动，点 `Create repository`。

## 第 3 步：上传这个文件夹

1. 在新仓库页面点 `uploading an existing file`（或 `Add file` → `Upload files`）。
2. 把解压后 `dragonbro` 文件夹**里面的所有内容**拖进去（`www`、`assets`、`server`、`.github`、`package.json` 等）。
   - 注意：`.github` 是隐藏文件夹。Mac 上在访达里按 `Cmd + Shift + .` 就能看到它；Windows 上在资源管理器的"查看"里勾选"隐藏的项目"。**一定要把它也拖进去**，自动打包就写在里面。
3. 拉到页面底部，点 `Commit changes`。

## 第 4 步：打开网页发布（只需要做一次）

1. 仓库页面点 `Settings` → 左边栏 `Pages`。
2. `Source` 选 **GitHub Actions**。
3. 点仓库上方的 `Actions` 标签，左边选"dragonbro 打包安卓和苹果安装包，并发布网页版"，点右边 `Run workflow` → `Run workflow`。
4. 等它跑完（绿色对勾，大约 10–20 分钟）。点进去，最上面会显示网址，形如 `https://你的用户名.github.io/dragonbro/`。

如果出现红色叉号：点进失败的那一步，把红色报错文字复制给 Claude，我帮你改。

## 第 5 步：装到手机上

**安卓（推荐）**

- 手机浏览器打开上面的网址 → 底部"我的" → "安装到手机" → "下载安卓安装包"。
- 或者直接打开 `https://你的用户名.github.io/dragonbro/dragonbro.apk` 下载。
- 第一次安装会提示"未知来源"或"禁止安装"，在提示里点"设置"→ 允许这个浏览器安装应用，再回来点安装。
- 也可以把 apk 文件通过微信发给他（微信可能会改文件名，改回 `.apk` 结尾就能装）。

**电脑上用**

- 电脑浏览器（Chrome、Edge 都行）直接打开上面的网址就能用，界面按手机屏幕的宽度显示在中间。
- 记录存在这台电脑的这个浏览器里。清理浏览器数据之前，先在"我的 → 备份与恢复"导出备份文件。

**iPhone 方式一：添加到主屏幕（推荐，永不过期）**

- 用 **Safari** 打开网址（微信里打开不行，要点右上角"在浏览器打开"）。
- 点底部中间的"分享"按钮 → 往下找"添加到主屏幕"→ 点"添加"。

**iPhone 方式二：安装包（可选，每 7 天要重签一次）**

1. 下载 `dragonbro-unsigned.ipa`（网址后面加 `/dragonbro-unsigned.ipa`）。
2. 电脑上安装 Sideloadly（https://sideloadly.io ，Windows 和 Mac 都有）。
3. 用数据线连上 iPhone，把 ipa 拖进 Sideloadly，填他自己的 Apple ID，点 Start。
4. 手机上：设置 → 通用 → VPN 与设备管理 → 点他的 Apple ID → 信任。
5. 免费 Apple ID 装的 App **7 天后会打不开**，要再连电脑用 Sideloadly 重签一次。重签前先在 App 里"我的 → 备份与恢复"复制一份数据。不要删掉 App 再装，直接重签就不会丢数据。

## 以后怎么更新

在 Claude 那里改好以后，把新的 `www/index.html` 上传到仓库的 `www` 文件夹覆盖旧文件，提交后会自动重新打包：

- iPhone"添加到主屏幕"的版本：下次联网打开会自动更新。
- 安卓：重新下载 `dragonbro.apk` 直接覆盖安装，记录不会丢。从 1.1 版开始安装包用固定签名，以后每次都能直接覆盖。
- 注意：如果手机上装的是 1.1 之前的旧版（11 月 30 日打包的那个），新版没法直接覆盖。先在旧版"我的 → 备份与恢复 → 复制全部数据"，粘贴到备忘录，再卸载旧版、装新版，然后粘贴导入。

## 关于数据

- 所有记录默认只存在手机里，不需要账号，断网也能用。
- **网页版、安卓 App、iPhone 安装包的记录是分开存的**。换方式之前，先在旧的那边"我的 → 备份与恢复 → 导出备份文件"，到新的那边"从文件导入"。
- 两周没备份时，首页会出现一张"该备份一下了"的提醒卡片（开了云同步就不提醒）。
- 想让你也能看到他的记录，可以开"云同步"，服务器部署方法见 `server/部署说明.md`。

## 文件说明

| 路径 | 作用 |
|---|---|
| `www/` | 软件本体（网页版和 App 共用这一份） |
| `assets/` | App 图标、启动图和通知小图标的原图 |
| `scripts/patch-android.cjs` | 打包安卓时补上通知权限、固定签名和版本号 |
| `scripts/guide.py` | 38 个动作的演示动画和要点文字。改这里，再运行 `python3 scripts/guide.py`，会自动写进 `www/index.html` |
| `signing/` | 安卓安装包的固定签名（只用于这个自用 App） |
| `.github/workflows/build.yml` | GitHub 自动打包的步骤 |
| `package.json`、`capacitor.config.json` | 打包配置（App 名称 dragonbro，包名 com.dragonbro.app） |
| `server/` | 可选的同步服务器 |
