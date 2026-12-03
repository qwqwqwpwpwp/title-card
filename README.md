<p align="right"><b>English</b> | <a href="README.zh-CN.md">简体中文</a></p>

# title-card

Typeset a title (main title + subtitle) onto a text-free still and output a 1920×1080 cover.

Effects: a warm gold gradient on the main title, cut diagonally by an "arrow slash" that offsets the glyphs; one accent character in dark crimson with a red/blue chromatic split; a tracked-out subtitle with thin rules on both sides; embers around the title. Horizontal and vertical layouts are both supported, and vertical titles shrink automatically to fit the frame height.

The default font is Noto Serif SC (variable weight) at `C:\Windows\Fonts\NotoSerifSC-VF.ttf`. On other systems, pass any CJK-capable font with `--font`.

```powershell
python -I title_card.py still.png cover.jpg --title 恋人を射ち堕とした日 --subtitle 射杀恋人之日 --accent 堕
python -I title_card.py still.png cover.jpg --title ... --mode v --at .07 .07 --size 96
python -I title_card.py snow.png cover.jpg --title ... --palette light   # dark ink text for bright backgrounds
```

Requirements: Python 3.11+, Pillow. License: MIT.
