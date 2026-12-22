---
name: matcha-creator-edit
description: 拆解达人短视频、分析切点和节拍、按参考节奏用自己的实拍素材做竖屏预剪、生成字幕工程或检查导出的成片。适合 TikTok、Reels 和 Shorts。
---

# 达人短视频拆解与剪辑

先确认用户需要拆解、预剪还是成片。分析任务交付镜头表和逐镜复核页即可。使用本 Skill 目录中的 scripts，命令示例从本目录执行，素材与输出使用项目中的绝对路径。依赖和安装见 README.md。先运行 `python scripts/edit.py doctor`，每次输出使用新的目录，保留源文件。

## 拆解参考片

- 先看用户给的参考片。无法播放时说明缺少的内容。记录开头三秒的动作、构图、机位、切点、变速、节拍、环境音、字幕进出、产品露出和购买引导，区分画面事实与效果推测。
- 运行 `python scripts/edit.py analyze "参考.mp4" --out "outputs/ref01"`。查看 review.html、shots.csv、analysis.json 和关键帧。检查短切、闪光、同机位跳剪和渐变附近的原帧。特征点位移也可能来自手或物体的动作。
- 配置离线转写后可加 `--speech auto`、`--speech en` 或 `--speech zh`，有声素材会生成 words.json 和 captions.srt。校对词句和时间码，尤其是中文分词、品牌及数字。
- 用 `python scripts/edit.py beats "配乐.wav"` 估计拍速。分析时可加 `--music "配乐.wav" --offset -8.18` 让配乐第 8.18 秒对齐画面开头。已知速度可加 `--bpm 120`。CSV 中正数表示切镜晚于最近拍点。强弱拍、混合人声和变速段需听审。

## 实拍预剪

按切点匹配用户有权使用的素材，标出缺镜动作与补拍建议。核对实际产品及包装。优先用已有实拍。若涉及外部上传或付费生成，先说明素材、数量和成本并核实授权。

根据 README.md 的示例编写计划，运行 `python scripts/edit.py assemble "计划.json" --out "outputs/edit01"`，交付 rough.mp4 和 timeline.json。每个 end 是成片中累计的出点秒数。crop 可选，顺序为宽、高、左、上。grade 可选，依次为伽马、饱和度和对比度。镜头原声会被 tracks 替换，需要原声时另行剪好并混入。仅在需要静音时加入 silent=true。

## 字幕及复核

- 可选动态字幕使用 1080×1920 竖屏模板。校对 words.json，首词可加 show、尾词可加 hide 表示字幕进出秒。运行 `python scripts/edit.py titles "rough.mp4" "words.json" --groups 5,6,7 --design "风格.md" --font "字体.ttf" --out "outputs/studio01"`。按句修改分组，词数总和等于词表长度。工程目录名用英文。视觉样式需调整工程 CSS 和字体。
- 运行 `python scripts/hf.py "outputs/studio01" check` 和 `python scripts/hf.py "outputs/studio01" snapshot --at 0.8,2.9` 检查字幕。导出示例为 `python scripts/hf.py "outputs/studio01" render --fps 30 --workers 2 --quality high --output "../final01.mp4"`。帧率按剪辑计划选择。
- 对导出的成片再执行 analyze。用 `python scripts/edit.py compare "timeline.json" "analysis.json" --tolerance 0.034` 比较切点和时长，容差按帧率调整。再用 `python scripts/qa.py "成片.mp4" "analysis.json" --out "outputs/qc01"` 检查解码、冻结与黑帧。若使用相同音轨，可加 `--rough "预剪.mp4"` 比对前 45 秒音频。
- 查看 qa.json、frames-*.jpg、corners-*.jpg、decode.log。播放核对音画同步、动作、文字安全区、尾帧和产品信息。静态镜头可能触发冻结提示。说明哪些项目已复核，列出仍需人工确认的地方。
