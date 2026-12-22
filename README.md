# Matcha Creator Edit · 达人短视频剪辑 Skill

[下载完整 ZIP](https://github.com/SammmCai/matcha-creator-edit/archive/refs/heads/main.zip) · [查看剪辑流程](SKILL.md)

用一条参考视频拆出镜头表、缩略图和可点播的复核页，再用自己的素材做预剪。适合 TikTok、Reels、Shorts 和产品演示。包内含脚本和字幕模板，素材、字体、软件和模型由使用者自行准备。

## 直接发给 Codex

下载并解压 ZIP，把含 `SKILL.md` 的文件夹从 `matcha-creator-edit-main` 改名为 `matcha-creator-edit`。用 Codex 打开该文件夹，发送下面这段话。

> 请读 README.md 和 SKILL.md，先在独立 Python 环境里配好基础剪辑依赖，检查 FFmpeg 和 FFprobe，运行自测。然后帮我拆解我提供的参考视频，列出开头 3 秒、每个切点、画面动作和节拍，生成可查看的逐镜复核页。先在本地处理，保留原片。

如需在某个项目里长期使用，可将整个 matcha-creator-edit 文件夹放进该项目的 `.agents/skills/`，再打开项目新会话，输入 `$matcha-creator-edit`。请一起保留 scripts 和 agents 两个目录。

## 基础安装

推荐 Python 3.12 或更新版本及带 libx264 的 [FFmpeg 和 FFprobe](https://ffmpeg.org/download.html)。确保两个程序都能在终端运行，或将它们放在本目录的 runtime/bin 内。Windows 用 .exe 文件。

从本目录打开终端，用独立环境执行以下命令。在 Windows 上可将 python 换成 py。

```text
python -m venv .venv
```

Windows PowerShell 中用 `.\.venv\Scripts\Activate.ps1` 激活，macOS 或 Linux 用 `source .venv/bin/activate`。随后运行

```text
python -m pip install -r requirements.txt
python scripts/edit.py doctor
python scripts/selftest.py --out outputs/test01
python scripts/edit.py analyze "参考.mp4" --out outputs/ref01
```

看到 Core ready 即可进行基础剪辑。Optional 提示对应下方的附加功能。每次都指定一个新输出目录。用浏览器打开 outputs/ref01/review.html，点镜头检查时间点，镜头表在同目录的 shots.csv。页面按相对路径读取原片，移动文件时注意保留目录关系。

## 两个镜头的预剪示例

将下面内容保存为 plan.json，与自己的 a.mp4、b.mp4 和 music.wav 放在一起。第一段取 a.mp4 的前两秒，第二段从 b.mp4 第 1 秒起取三秒，成片总长五秒。end 使用成片上的累计时间。此例仅保留配乐，若需现场声，把原声另行剪好加入 tracks。

```json
{
  "fps": 30,
  "size": [1080, 1920],
  "shots": [
    {"file": "a.mp4", "start": 0, "end": 2},
    {"file": "b.mp4", "start": 1, "end": 5}
  ],
  "tracks": [{"file": "music.wav", "start": 0, "at": 0, "db": -9}]
}
```

运行 `python scripts/edit.py assemble "plan.json" --out outputs/edit01` 后检查 rough.mp4 和 timeline.json。转写、字幕与导出检查的命令见 SKILL.md。

## 按需增加

- 语音识别使用 `python -m pip install faster-whisper`。将一个兼容 faster-whisper 的多语言模型完整下载到 runtime/asr，确保 model.bin、config.json 和 tokenizer.json 直接位于此目录。脚本按本地离线方式读取，分析时加 `--speech auto`。
- 动态字幕需要 Node.js 22 或更高版本。先建好 runtime/hf 目录，在本 Skill 根目录运行 `npm install --prefix runtime/hf hyperframes@0.9.56 gsap@3.14.2`。准备可用的 TTF 字体、风格说明和经校对的词表。当前模板适合 1080×1920 英文竖屏。渲染还需要可用的浏览器环境。
- 可选参考资料包括 [FFmpeg 视频剪辑 Skill](https://github.com/cecil-ia-labs/ffmpeg-dev/blob/master/skills/ffmpeg-video-editing/SKILL.md) 和 [HyperFrames Skill](https://skills.sh/heygen-com/hyperframes/hyperframes)。基础剪辑可直接使用本包脚本及上面的本地依赖。
