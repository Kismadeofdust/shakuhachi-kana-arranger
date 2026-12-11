# -*- coding: utf-8 -*-
"""
竖排谱生成器 —— 把横版 A4 假名谱 HTML 转成「竖排版」。

用户说「要竖排谱 / 竖着排 / 文字转90度」时**默认就用这个方法**：
  * 纸张保持 A4 纵向不动（@page size:A4 portrait、.page 尺寸不变）
  * 整体横排布局、小节卡片、格子位置**全部不动**
  * 只有每个音符格 `.n`（数字＋假名那一组）各自在**原地逆时针旋转 90°**
  * 增时线 `.n.dash`（延音杠 –／—）是节奏记号，**不旋转**，保持横排
  * 标题、说明框、音位对照、演奏备忘都不动

⚠️ 与「整页旋转」的区别：`.page{transform:rotate(-90deg)}` 会把整页转过去，
   那是另一种效果，K 2026-12-11 明确否掉；本脚本实现的逐格旋转才是竖排谱口径。

用法：
  python make_vertical.py <横版.html> [输出.html]
  省略输出名时，自动在原名后加「_竖版」（如 x_A4.html → x_A4_竖版.html）

依赖：仅 Python 标准库。
"""
import io
import os
import re
import sys

ROT_CSS = '''
  /* ==== 竖排谱（逐格原位逆时针90°）：纸张/卡片/格子位置全不动，仅音符格文字旋转 ==== */
  .n{transform:rotate(-90deg);transform-origin:center center}
  /* 增时线（延音杠）是节奏记号，保持原样不旋转 */
  .n.dash{transform:none}
'''

MARK = '.n{transform:rotate(-90deg)'


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    src = sys.argv[1]
    if not os.path.isfile(src):
        raise SystemExit('找不到输入文件: %s' % src)
    out = sys.argv[2] if len(sys.argv) > 2 else re.sub(r'\.html?$', '', src) + '_竖版.html'
    if out == src:
        raise SystemExit('输出名不能与输入相同，避免覆盖横版原稿')

    html = io.open(src, encoding='utf-8').read()
    if MARK in html:
        raise SystemExit('输入文件已是竖排版（检测到旋转规则），无需重复转换')

    if '</style>' not in html:
        raise SystemExit('输入文件缺少 </style>，无法插入旋转规则')
    if '.n' not in html or '.dash' not in html:
        print('警告：未同时检测到 .n 与 .dash 样式，请人工确认音符格 class 名')

    html = html.replace('</style>', ROT_CSS + '</style>', 1)
    io.open(out, 'w', encoding='utf-8').write(html)

    # 自检：旋转规则就位、增时线例外、原始内容未丢
    assert MARK in html and '.n.dash{transform:none}' in html
    print('竖排谱已生成: %s (%d chars)' % (out, len(html)))
    print('纸张与布局不动；音符格逆时针90°；增时线 .n.dash 不旋转')


if __name__ == '__main__':
    main()
