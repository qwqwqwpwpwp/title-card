<p align="right"><a href="README.md">English</a> | <b>简体中文</b></p>

# title-card

title_card.py —— 在一张无字静帧上排片名（主标题 + 副标题），输出 1920×1080 封面。

效果：主标题暖金渐变 + 一道「箭痕」斜切并错开字形；点题字暗红并做红蓝错位；
副标题拉开字距、两侧细线；标题周围撒余烬。横排 / 竖排都支持，竖排会按画面高度自动收字号。
字体默认 Noto Serif SC（可变字重）；别的系统用 --font 指定任意支持 CJK 的字体。

```powershell
python -I title_card.py still.png cover.jpg --title 恋人を射ち堕とした日 --subtitle 射杀恋人之日 --accent 堕
python -I title_card.py still.png cover.jpg --title ... --mode v --at .07 .07 --size 96
python -I title_card.py snow.png cover.jpg --title ... --palette light   # 浅色背景用深墨色字
```

依赖：Python 3.11+、Pillow。许可：MIT。
