# LRime Public

自然码双拼、粤拼、日语和英文候选共用一套键盘；西语重音候选也可直接输入。此仓库是独立公开版，不是任何设备 Rime 目录的备份。

## 安装

需要带 librime-lua 的小狼毫（Windows）或鼠须管（macOS）、Python 3.10+、curl，以及能下载 GitHub 和 PyPI 公开依赖的网络。先备份 Rime 用户目录。运行：

    python tools/prepare.py LRime-Install --platform windows

Mac 将命令改为 python3，并将 windows 改为 mac。命令只生成新目录，不覆盖现有输入法。将生成的配置合并到 Rime 用户目录后重新部署，选择「LRime Public」。若已有 default.custom.yaml、weasel.custom.yaml 或 squirrel.custom.yaml，请合并所需项，不要整份覆盖。Windows 用户目录通常在 %APPDATA%/Rime；Mac 在 ~/Library/Rime。

## 键位

- 1–5 选词；有候选时逗号上一页、句号下一页。没有候选时直接输出中文标点。
- 正在拼写时，6 / 7 / 8 / 9 标一至四声；0 / - 标粤拼五、六声。双拼词可以打完整编码，再从左至右逐个补调。例如 vsgorf677 → 中国人；退格先撤最后添加的声调。
- 日语用 Kagiroi（支持独立方案和混输），简体模式不转换日语字形。例如 toukyoudaigaku → 東京大学。
- 西语：manana → mañana、cancion → canción。无候选时，Ctrl+; 再按 a/e/i/o/u/n/v 可输入重音字母，? / ! 对应倒问号、倒叹号。
- Windows 默认「靛青」、竖排五候选，也带 Catppuccin 配色。Mac 提供 Macchiato。未附加私人字体或字体文件。
- Windows Ctrl+F8；Mac Control+Shift+F8：打开本机统计。只写入各文字类别数量、提交次数、按键数和活跃秒数，不写原文、按键内容或应用名。只统计 Rime 上屏。
- tools/stats_sync.py 可交换已汇总的每日数字；本项目不自带远程服务、账号绑定或定时任务。

## 词库与隐私

普通话使用朙月拼音和雾凇公开词表，音调使用 Terra Pinyin；粤拼和日语分别下载上游公开字典。详见 THIRD_PARTY.md。依赖只在本地生成安装目录时下载，仓库本身不附私人历史频率、用户数据库、短语、统计数据、账号、机器路径、预编译缓存或输入记录。私有方案未公开，安装后产生的本机学习数据不属于发布内容。
