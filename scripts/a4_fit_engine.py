# -*- coding: utf-8 -*-
"""
生成《故乡》《太阳照常升起》尺八假名谱（筒音作 2）· 横排 A4 · 单页

统一采用《红楼梦序曲》定下的「这个方法」：
  1. 半音位 = 假名加红色删除线，不再写「半」字
  2. 小节宽度 --f 按内容自动分配（密集小节自动变宽）
  3. 字号写成 CSS 变量，可命令行覆盖；--fit 注入自动求解脚本（无头浏览器实测）
  4. 保留各曲原有的主题装饰纹样，仅留双线框 + 朱印

用法：
  python a4_fit_engine.py 16            # 指定假名字号
  python a4_fit_engine.py 16 --fit      # 注入自动求解脚本，用 chrome --dump-dom 读回 FIT=
"""
import re, io, os, sys, unicodedata

OUTDIR = os.getcwd()

A = '<span class="k">甲</span>'

def S(kn):
    """半音位：假名加删除线（甲上标保留）"""
    return '<span class="h">%s</span>' % kn

D = '<i class="d"></i>'
FE = '<i class="fe"></i>'

def C(jp, kn, cls=''):
    return (jp, kn, cls)

# ============================================================================
# 《故郷》ふるさと —— 筒音作 2 · 1＝C · 3/4 · 16 小节
#   1＝リ、2＝ロ甲、3＝ツ甲(半)、4＝ツ甲、5＝レ甲、6＝チ甲、7＝ヒ(半)、1̇＝ヒ
#   低区 5̣＝レ、6̣＝チ、7̣＝リ(半)
# ============================================================================
GX_ROWS = [
 ("一　うさぎ追いし　かの山", [
  ("1", [C("1", "リ"), C("1", "リ"), C("1", "リ")]),
  ("2", [C("2·", "ロ" + A), C("3", S("ツ" + A), "e"), C("2", "ロ" + A)]),
  ("3", [C("3", S("ツ" + A)), C("3", S("ツ" + A)), C("4", "ツ" + A)]),
  ("4", [C("5 —", "レ" + A + " —"), C("0", "〇", "rest")]),
 ]),
 ("二　小鮒釣りし　かの川", [
  ("5", [C("4", "ツ" + A), C("5", "レ" + A), C("6", "チ" + A)]),
  ("6", [C("3·", S("ツ" + A)), C("4", "ツ" + A, "e"), C("3", S("ツ" + A))]),
  ("7", [C("2", "ロ" + A), C("2", "ロ" + A), C("7" + D, S("リ"))]),
  ("8", [C("1 —", "リ —"), C("0", "〇", "rest")]),
 ]),
 ("三　夢は今も　めぐりて", [
  ("9", [C("2", "ロ" + A, "e"), C("1", "リ", "e"), C("2", "ロ" + A), C("5" + D, "レ")]),
  ("10", [C("1", "リ", "e"), C("2", "ロ" + A, "e"), C("3", S("ツ" + A)), C("3", S("ツ" + A))]),
  ("11", [C("4", "ツ" + A, "e"), C("3", S("ツ" + A), "e"), C("4·", "ツ" + A), C("6" + D, "チ")]),
  ("12", [C("5", "レ" + A, "e"), C("4", "ツ" + A, "e"), C("3", S("ツ" + A)), C("0", "〇", "rest")]),
 ]),
 ("四　忘れがたき　ふるさと", [
  ("13", [C("5", "レ" + A), C("5", "レ" + A), C("5", "レ" + A)]),
  ("14", [C("1·", "リ"), C("2", "ロ" + A, "e"), C("3", S("ツ" + A))]),
  ("15", [C("4", "ツ" + A), C("4", "ツ" + A), C("2", "ロ" + A)]),
  ("16", [C("1 —", "リ —"), C("0", "〇", "rest")]),
 ]),
]

GX_HDR = '''    <div class="hd">
      <h1>《故郷》<small>ふるさと　岡野貞一 曲　尺八仮名譜</small></h1>
      <div class="meta">
        1.8 尺 本調 D 管 ｜ 筒音（全孔閉）＝ <b>2</b> ｜ 統一 <b>1＝C</b> 位置<br>
        原調 1＝G、整条上移完全四度発声 ｜ 3/4 ♩＝80 ｜ 全 16 小節<br>
        <b>⌒＝延音线</b> ｜ <b>〇＝気口</b> ｜ <b>假名带删除线＝半音位</b>
      </div>
    </div>

    <div class="rule">
      <b>筒音作 2 对照：</b>1＝リ ｜ 2＝ロ<span class="k">甲</span> ｜ 3＝<span class="h">ツ<span class="k">甲</span></span> ｜ 4＝ツ<span class="k">甲</span> ｜ 5＝レ<span class="k">甲</span> ｜ 6＝チ<span class="k">甲</span> ｜ 7＝<span class="h">ヒ</span> ｜ 1̇＝ヒ；
      低区 5̣＝レ、6̣＝チ、7̣＝<span class="h">リ</span>。<b>リ 的甲音写作「ヒ」</b>。<b>假名带删除线者＝半音位</b>（俯吹半音）。
    </div>
'''

GX_CHIPS = [
  ("1", "リ", ""), ("2", "ロ" + A, ""), ("3", S("ツ" + A), ""), ("4", "ツ" + A, ""),
  ("5", "レ" + A, ""), ("6", "チ" + A, ""), ("7", S("ヒ"), ""), ("1̇", "ヒ", ""),
  ("5", "レ", " lo"), ("6", "チ", " lo"), ("7", S("リ"), " lo"), ("0", '<span class="zero">〇</span>', ""),
]

GX_TIPS = '''<ul class="tips">
        <li><b>音区：</b>全曲在<b>甲音域</b>，只有三处落回乙音——第 9 小节 <b>レ</b>（5̣）、第 11 小节 <b>チ</b>（6̣）、第 7 小节 <span class="h">リ</span>（7̣）。</li>
        <li><b>删除线＝半音位：</b>本曲只有 <span class="h">ツ<span class="k">甲</span></span>（3）与 <span class="h">リ</span>（7̣）两处音位需要俯吹半音。</li>
        <li><b>记号：</b>假名右侧短横＝八分音符；〇＝気口，四句句末在此换气。</li>
        <li><b>奏法：</b>同音反复（第 1 小节 リ×3、第 13 小节 レ<span class="k">甲</span>×3）用<b>アタリ</b>点舌分开音头；句尾长音加<b>ゆり</b>，末句渐慢渐弱。</li>
        <li><b>难点：</b><span class="h">ツ<span class="k">甲</span></span>（3）是甲区半音、出现极多，单练第 2、6、10、14 小节。</li>
        <li><b>移调：</b>原曲 1＝G，本谱上移完全四度（1＝C）发声，旋律一字未改，只有假名与发声高度变。</li>
      </ul>'''

GX_KOTOBa = '''    <div class="kotoba">
      <p>うさぎおひしかのやま　こぶなつりしかのかは</p>
      <p>ゆめはいまもめぐりて　わすれがたきふるさと</p>
    </div>
'''

GX_FOOT = '原曲：岡野貞一《故郷》（ふるさと）· 筒音作 2 · 1.8 尺本調 D 管 · 学习者用改编对照谱，请勿商用 · 制谱：一音 · 2026-09-21'

# ============================================================================
# 《太陽照常升起》 —— 筒音作 2 · 1＝C · 4/4 · 17 小节
# ============================================================================
TY_ROWS = [
 ("一　主題起", [
  ("1", [C("6" + D, "チ"), C("3", S("ツ" + A)), C("3", S("ツ" + A)),
         C("3·", S("ツ" + A), "e"), C("4", "ツ" + A, "s")]),
  ("2", [C("3 ⌒", S("ツ" + A) + " —"), C("3", S("ツ" + A), "e"), C("3", S("ツ" + A), "e"),
         C("4", "ツ" + A, "e"), C("5", "レ" + A, "e")]),
  ("3", [C("6·", "チ" + A), C("6", "チ" + A, "e"), C("5", "レ" + A), C("5", "レ" + A)]),
  ("4", [C("3 — — —", S("ツ" + A) + " —"), C("0", "〇", "rest")]),
 ]),
 ("二", [
  ("5", [C("6" + D, "チ"), C("2", "ロ" + A), C("2", "ロ" + A),
         C("2·", "ロ" + A, "e"), C("3", S("ツ" + A), "s")]),
  ("6", [C("2 —", "ロ" + A + " —"), C("3 —", S("ツ" + A) + " —")]),
  ("7", [C("5" + D + "·", "レ", "e"), C("3", S("ツ" + A), "s"), C("5 —", "レ" + A + " —"),
         C("7" + D + "·", S("リ"), "e"), C("1", "リ", "s")]),
  ("8", [C("6" + D + " ⌒ — —", "チ —"), C("0", "〇", "rest")]),
 ]),
 ("三", [
  ("9", [C("6" + D, "チ"), C("6" + D, "チ"), C("1", "リ"), C("3", S("ツ" + A))]),
  ("10", [C("6·", "チ" + A, "e"), C("5", "レ" + A, "s"), C("6 ⌒ —", "チ" + A + " —"),
          C("6·", "チ" + A, "e"), C("5", "レ" + A, "s")]),
  ("11", [C("6·", "チ" + A, "e"), C("5", "レ" + A, "s"), C("6 —", "チ" + A + " —"),
          C("5·", "レ" + A, "e"), C("5", "レ" + A, "s")]),
  ("12", [C("3 — — —", S("ツ" + A) + " —"), C("0", "〇", "rest")]),
 ]),
 ("四　終句", [
  ("13", [C("3", S("ツ" + A)), C("2", "ロ" + A), C("6", "チ" + A), C("5", "レ" + A)]),
  ("14", [C("3·", S("ツ" + A), "e"), C("2", "ロ" + A, "s"), C("3 ⌒ — —", S("ツ" + A) + " —")]),
  ("15", [C("3", S("ツ" + A)), C("2", "ロ" + A), C("6", "チ" + A), C("4", "ツ" + A)]),
  ("16", [C("3·", S("ツ" + A), "e"), C("2", "ロ" + A, "s"), C("3", S("ツ" + A)),
          C("5", "レ" + A), C("7" + D + "·", S("リ"), "e"), C("1", "リ", "s")]),
  ("17", [C("6" + D + " — — —", "チ —"), C("0", "〇", "rest")]),
 ]),
]

def group(sections, n):
    """把每段的若干小节切成每行 n 小节；段内续行的标签只留段落标记。"""
    rows = []
    for title, bars in sections:
        head = title.split('　')[0]
        for i in range(0, len(bars), n):
            chunk = bars[i:i + n]
            rng = chunk[0][0] if len(chunk) == 1 else '%s–%s' % (chunk[0][0], chunk[-1][0])
            label = '%s <em>（%s）</em>' % (title if i == 0 else head, rng)
            rows.append((label, chunk))
    return rows

def plan_rows(sections, plan):
    """按 --plan=4,2,2,4,4 逐行指定小节数（须与总小节数一致、不跨段）。"""
    flat = []
    for si, (title, bars) in enumerate(sections):
        for b in bars:
            flat.append((si, b))
    if sum(plan) != len(flat):
        raise SystemExit('plan 合计 %d ≠ 总小节数 %d' % (sum(plan), len(flat)))
    rows, i = [], 0
    for k in plan:
        chunk = flat[i:i + k]; i += k
        si0 = chunk[0][0]
        title = sections[si0][0]
        if chunk[-1][0] != si0:
            print('  ! 第 %d 行跨越段边界：%s' % (len(rows) + 1, [b[0] for _, b in chunk]))
        bars = [b for _, b in chunk]
        rng = bars[0][0] if len(bars) == 1 else '%s–%s' % (bars[0][0], bars[-1][0])
        first = bars[0] is sections[si0][1][0]
        label = '%s <em>（%s）</em>' % (title if first else title.split('　')[0], rng)
        rows.append((label, bars))
    return rows

TY_HDR = '''    <div class="hd">
      <h1>《太陽照常升起》<small>久石譲 曲　尺八仮名譜</small></h1>
      <div class="meta">
        1.8 尺 本調 D 管 ｜ 筒音（全孔閉）＝ <b>2</b> ｜ <b>1＝C</b> 位置<br>
        原調 1＝F、整条上移純五度発声 ｜ 4/4 中速 ｜ 全 17 小節<br>
        <b>⌒＝延音线</b> ｜ <b>〇＝気口</b> ｜ <b>假名带删除线＝半音位</b>
      </div>
    </div>

    <div class="rule">
      <b>筒音作 2 对照：</b>1＝リ ｜ 2＝ロ<span class="k">甲</span> ｜ 3＝<span class="h">ツ<span class="k">甲</span></span> ｜ 4＝ツ<span class="k">甲</span> ｜ 5＝レ<span class="k">甲</span> ｜ 6＝チ<span class="k">甲</span>；
      低区 5̣＝レ、6̣＝チ、7̣＝<span class="h">リ</span>。<b>假名带删除线者＝半音位</b>（俯吹半音）。
    </div>
'''

TY_CHIPS = [
  ("1", "リ", ""), ("2", "ロ" + A, ""), ("3", S("ツ" + A), ""), ("4", "ツ" + A, ""),
  ("5", "レ" + A, ""), ("6", "チ" + A, ""),
  ("5", "レ", " lo"), ("6", "チ", " lo"), ("7", S("リ"), " lo"), ("0", '<span class="zero">〇</span>', ""),
]

TY_TIPS = '''<ul class="tips">
        <li><b>音区：</b>整条旋律落在<b>甲音区</b>，只有四处落回乙音——5̣＝レ（第 7 小节）、6̣＝チ（第 1、5、8–9、17 小节）、7̣＝<span class="h">リ</span>（第 7、16 小节）。</li>
        <li><b>删除线＝半音位：</b>全曲只有两个音位需俯吹半音——<span class="h">ツ<span class="k">甲</span></span>（3，全曲核心音）与 <span class="h">リ</span>（7̣）。练熟 <span class="h">ツ<span class="k">甲</span></span> 就练熟了这首曲子。</li>
        <li><b>记号：</b>⌒＝延音线，相连同音只起一次音、气不断（第 2、8–9、10、14–15 小节）；〇＝気口（第 4、8、12、17 小节换气）。</li>
        <li><b>奏法：</b>原曲 1＝F（D 小调，主题雄浑），作 2 后上移純五度发声——气势改用 <b>息づかい</b> 与 <b>アタリ</b> 做出来；同音反复（第 9 小节 チ×2）点舌分音头，第 4、12 小节长音 <span class="h">ツ<span class="k">甲</span></span> 加<b>ゆり</b>。</li>
        <li><b>换气：</b>全曲一气呵成的四句，句末〇处深吸；終句（13–17）渐慢渐弱，末音气息收尽。</li>
      </ul>'''

TY_FOOT = '原曲：久石譲《太陽照常升起》（姜文映画音楽）· 筒音作 2 · 1.8 尺本調 D 管 · 学习者用改编对照谱，请勿商用 · 制谱：一音 · 2026-09-21'

# ============================================================================
# 装饰纹样（各曲主题）
# ============================================================================
PAT = '''  <svg class="pat" viewBox="0 0 210 297" preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg">
    <defs>
      <pattern id="shippo" width="7.2" height="7.2" patternUnits="userSpaceOnUse">
        <g fill="none" stroke="#c9b892" stroke-width=".17">
          <circle cx="3.6" cy="3.6" r="3.6"/>
          <circle cx="0" cy="0" r="3.6"/><circle cx="7.2" cy="0" r="3.6"/>
          <circle cx="0" cy="7.2" r="3.6"/><circle cx="7.2" cy="7.2" r="3.6"/>
        </g>
      </pattern>
      <path id="petal" d="M0,0 C2.2,-2.6 2.2,-6.4 0,-8 C-2.2,-6.4 -2.2,-2.6 0,0 Z"/>
    </defs>
    <rect width="210" height="297" fill="url(#shippo)" opacity=".45"/>
    <g fill="#d8a89c" opacity=".3">
      <use href="#petal" transform="translate(22,44) rotate(18) scale(1.05)"/>
      <use href="#petal" transform="translate(96,26) rotate(-32) scale(.9)"/>
      <use href="#petal" transform="translate(168,62) rotate(58) scale(1)"/>
      <use href="#petal" transform="translate(40,132) rotate(-14) scale(.85)"/>
      <use href="#petal" transform="translate(186,158) rotate(40) scale(.95)"/>
      <use href="#petal" transform="translate(16,196) rotate(72) scale(.9)"/>
      <use href="#petal" transform="translate(120,214) rotate(-48) scale(.8)"/>
      <use href="#petal" transform="translate(196,240) rotate(12) scale(1)"/>
    </g>
  </svg>
'''

MIST = '''  <div class="mist">
    <i style="top:36mm"></i>
    <i style="top:96mm;opacity:.7"></i>
    <i style="top:152mm;opacity:.55"></i>
    <i style="top:206mm;opacity:.75"></i>
  </div>
'''

SCENE_DEFS = '''    <defs>
      <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stop-color="#f7f2e6" stop-opacity="0"/>
        <stop offset="1" stop-color="#eadfc4" stop-opacity=".7"/>
      </linearGradient>
      <linearGradient id="water" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stop-color="#cfdce8" stop-opacity=".85"/>
        <stop offset="1" stop-color="#b2c4d6" stop-opacity=".9"/>
      </linearGradient>
      <pattern id="ripple" width="44" height="13" patternUnits="userSpaceOnUse">
        <g fill="none" stroke="#6d88a3" stroke-width="1" opacity=".45">
          <path d="M0,13 A22,22 0 0,1 44,13"/>
          <path d="M-22,0 A22,22 0 0,1 22,0"/>
          <path d="M22,0 A22,22 0 0,1 66,0"/>
        </g>
      </pattern>
      <g id="susuki" fill="none" stroke="#8b9463" stroke-width="1.6" opacity=".85">
        <path d="M0,0 C-5,-26 1,-48 10,-66"/>
        <path d="M4,1 C10,-22 8,-42 3,-60"/>
        <path d="M8,2 C14,-22 20,-40 29,-56"/>
      </g>
      <g id="susukiseed" fill="#a6ae7a" opacity=".8">
        <ellipse cx="11" cy="-70" rx="3.2" ry="6" transform="rotate(14 11 -70)"/>
        <ellipse cx="4" cy="-64" rx="2.8" ry="5.4" transform="rotate(-6 4 -64)"/>
        <ellipse cx="26" cy="-60" rx="3" ry="5.6" transform="rotate(24 26 -60)"/>
        <ellipse cx="17" cy="-64" rx="2.6" ry="5" transform="rotate(6 17 -64)"/>
      </g>
      <g id="bird" fill="none" stroke="#6b7a8c" stroke-width="2" stroke-linecap="round" opacity=".7">
        <path d="M0,0 q8,-7 16,0"/>
        <path d="M16,0 q8,-7 16,0"/>
      </g>
'''

SCENE_COMMON_TAIL = '''    <rect x="0" y="0" width="840" height="232" fill="url(#sky)"/>

    <!-- 远山 -->
    <path d="M0,168 C58,122 108,98 168,120 C228,142 250,158 300,132 C358,102 400,68 468,96
             C528,122 560,150 620,126 C678,102 720,86 778,112 C808,126 826,140 840,148 L840,204 L0,204 Z"
          fill="#c6d1dc" opacity=".8"/>
    <!-- 中山 -->
    <path d="M0,192 C48,160 92,142 150,160 C210,178 240,188 300,164 C348,144 390,112 440,134
             C500,160 540,184 600,168 C660,152 700,134 758,154 C798,168 820,182 840,186 L840,204 L0,204 Z"
          fill="#a0b2c5" opacity=".85"/>
    <!-- 近丘 -->
    <path d="M0,202 C70,188 122,178 190,190 C258,202 322,202 392,192 C462,182 522,184 592,194
             C662,204 722,200 792,192 C812,190 828,192 840,194 L840,232 L0,232 Z"
          fill="#7d8da2" opacity=".9"/>

    <!-- 川 -->
    <rect x="0" y="200" width="840" height="32" fill="url(#water)"/>
    <rect x="0" y="200" width="840" height="32" fill="url(#ripple)"/>
'''

SCENE_GX = '''  <svg class="scene" viewBox="0 0 840 232" preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg">
''' + SCENE_DEFS + '''      <g id="funa" opacity=".85">
        <path d="M0,0 q13,-9 26,0 q-13,9 -26,0 Z" fill="#7f9ab0"/>
        <path d="M0,0 l-10,-5 l0,10 Z" fill="#6f8ba2"/>
        <circle cx="20" cy="-1" r="1.2" fill="#4a5b6b"/>
      </g>
    </defs>

''' + SCENE_COMMON_TAIL + '''
    <!-- 月 -->
    <circle cx="686" cy="50" r="30" fill="#f0e5c8" opacity=".9"/>
    <circle cx="686" cy="50" r="30" fill="none" stroke="#cbb489" stroke-width="1" opacity=".75"/>

    <!-- 鸟 -->
    <use href="#bird" transform="translate(96,52) scale(.85)"/>
    <use href="#bird" transform="translate(150,34) scale(.62)"/>
    <use href="#bird" transform="translate(118,76) scale(.5)"/>

    <!-- 小鮒 -->
    <use href="#funa" transform="translate(150,216) scale(.8)"/>
    <use href="#funa" transform="translate(560,222) scale(.62) scale(-1,1) translate(-26,0)"/>
    <g fill="none" stroke="#8fa8c0" stroke-width=".9" opacity=".6">
      <ellipse cx="176" cy="214" rx="13" ry="3.2"/>
      <ellipse cx="536" cy="224" rx="10" ry="2.6"/>
    </g>

    <!-- 芒 -->
    <use href="#susuki" transform="translate(44,196) scale(1)"/>
    <use href="#susukiseed" transform="translate(44,196) scale(1)"/>
    <use href="#susuki" transform="translate(96,192) scale(.72)"/>
    <use href="#susukiseed" transform="translate(96,192) scale(.72)"/>
    <use href="#susuki" transform="translate(800,194) scale(.92) scale(-1,1)"/>
    <use href="#susukiseed" transform="translate(800,194) scale(.92) scale(-1,1)"/>

    <!-- 兎（立在山脊上） -->
    <g transform="translate(322,170) scale(1.15)" fill="#f3ecdc" stroke="#8e8368" stroke-width="1.2">
      <ellipse cx="15" cy="22" rx="15" ry="9.5"/>
      <circle cx="32" cy="12" r="7.6"/>
      <ellipse cx="22" cy="1" rx="3.1" ry="10" transform="rotate(-14 22 1)"/>
      <ellipse cx="28" cy="0" rx="3.1" ry="10" transform="rotate(9 28 0)"/>
      <circle cx="1" cy="19" r="4.4" fill="#faf6ec"/>
      <circle cx="35" cy="10" r="1.3" fill="#5b5343" stroke="none"/>
    </g>

    <!-- 前景草 -->
    <g fill="none" stroke="#93a06a" stroke-width="1.3" opacity=".7">
      <path d="M0,232 C40,222 70,224 110,232"/>
      <path d="M700,232 C740,220 780,222 840,230"/>
    </g>
  </svg>
'''

SCENE_TY = '''  <svg class="scene" viewBox="0 0 840 232" preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg">
''' + SCENE_DEFS + '''    </defs>

''' + SCENE_COMMON_TAIL + '''
    <!-- 朝日（带光芒） -->
    <g>
      <circle cx="686" cy="54" r="30" fill="#f2c178" opacity=".92"/>
      <circle cx="686" cy="54" r="30" fill="none" stroke="#d99a4e" stroke-width="1.2" opacity=".8"/>
      <g stroke="#d99a4e" stroke-width="1.6" stroke-linecap="round" opacity=".65">
        <line x1="686" y1="8" x2="686" y2="-2"/>
        <line x1="726" y1="24" x2="734" y2="16"/>
        <line x1="646" y1="24" x2="638" y2="16"/>
        <line x1="740" y1="54" x2="752" y2="54"/>
        <line x1="632" y1="54" x2="620" y2="54"/>
      </g>
    </g>

    <!-- 鸟 -->
    <use href="#bird" transform="translate(96,52) scale(.85)"/>
    <use href="#bird" transform="translate(150,34) scale(.62)"/>
    <use href="#bird" transform="translate(118,76) scale(.5)"/>

    <!-- 水中朝日倒影 -->
    <g stroke="#e8b96a" stroke-width="2" stroke-linecap="round" opacity=".55">
      <line x1="672" y1="206" x2="700" y2="206"/>
      <line x1="678" y1="213" x2="694" y2="213"/>
      <line x1="682" y1="220" x2="690" y2="220"/>
    </g>

    <!-- 芒 -->
    <use href="#susuki" transform="translate(44,196) scale(1)"/>
    <use href="#susukiseed" transform="translate(44,196) scale(1)"/>
    <use href="#susuki" transform="translate(96,192) scale(.72)"/>
    <use href="#susukiseed" transform="translate(96,192) scale(.72)"/>
    <use href="#susuki" transform="translate(800,194) scale(.92) scale(-1,1)"/>
    <use href="#susukiseed" transform="translate(800,194) scale(.92) scale(-1,1)"/>

    <!-- 前景草 -->
    <g fill="none" stroke="#93a06a" stroke-width="1.3" opacity=".7">
      <path d="M0,232 C40,222 70,224 110,232"/>
      <path d="M700,232 C740,220 780,222 840,230"/>
    </g>
  </svg>
'''

# ============================================================================
# 宽度测量（生成时按内容比例分配小节宽度）
# ============================================================================
def clean(s):
    s = re.sub(r'<i class="(?:d|u|fe)"></i>', '', s)
    s = re.sub(r'<sup>[^<]*</sup>', '', s)
    s = re.sub(r'<span class="k">[^<]*</span>', '', s)
    s = re.sub(r'<[^>]+>', '', s)
    return s

def text_em(s):
    em = 0.0
    for ch in s:
        if unicodedata.combining(ch):
            continue
        if ch == ' ':
            em += 0.32
        elif ord(ch) > 0x2e80:
            em += 1.0
        else:
            em += 0.56
    return em

def sup_count(s):
    return len(re.findall(r'<sup>[^<]*</sup>', s)) + len(re.findall(r'<span class="k">[^<]*</span>', s))

def cell_pt(jp, kn, cls, jp_sz, kn_sz, sup_sz):
    w_jp = text_em(clean(jp)) * jp_sz + sup_count(jp) * 0.55 * sup_sz
    w_kn = text_em(clean(kn)) * kn_sz + sup_count(kn) * 0.60 * sup_sz
    pad = 2 * (0.55 * 2.8346)
    if 'e' in cls or 's' in cls:
        pad += 1.4 * 2.8346
    return max(w_jp, w_kn) + pad

def bar_weight(cells, jp_sz, kn_sz, sup_sz):
    return sum(cell_pt(jp, kn, cls, jp_sz, kn_sz, sup_sz) for jp, kn, cls in cells) + 12.2

KN, JP, SUP = 16.0, 8.96, 8.0
FIT = '--fit' in sys.argv
DIAG = 0.0
NROWS = 4
P1 = P2 = None
ONLY = 0
for a in sys.argv[1:]:
    if a.startswith('--diag='):
        DIAG = float(a.split('=', 1)[1])
    elif a.startswith('--rows='):
        NROWS = int(a.split('=', 1)[1])
    elif a.startswith('--only='):
        ONLY = int(a.split('=', 1)[1])
    elif a.startswith('--p1='):
        P1 = [int(x) for x in a.split('=', 1)[1].split(',')]
    elif a.startswith('--p2='):
        P2 = [int(x) for x in a.split('=', 1)[1].split(',')]
    elif not a.startswith('--'):
        KN = float(a); JP = round(KN * 0.56, 2); SUP = round(KN * 0.50, 2)

def emit_rows(rows):
    out = []
    for label, bars in rows:
        ws = [bar_weight(cells, JP, KN, SUP) for mn, cells in bars]
        tot = sum(ws)
        out.append('<div class="band">')
        if label:
            out.append('  <div class="plabel">%s</div>' % label)
        out.append('  <div class="row">')
        for i, (mn, cells) in enumerate(bars):
            f = round(ws[i] / tot * len(bars), 4)
            out.append('    <div class="bar" style="--f:%s"><span class="mn">%s</span>' % (f, mn))
            out.append('      <div class="notes">')
            for jp, kn, cls in cells:
                cls_n = (' ' + cls) if cls else ''
                out.append('        <div class="n%s"><span class="jp">%s</span><span class="kn%s">%s</span></div>'
                           % (cls_n, jp, ' rest' if cls == 'rest' else '', kn))
            out.append('      </div>')
            out.append('    </div>')
        out.append('  </div>')
        out.append('</div>')
    return '\n'.join(out)

def chips_html(chips):
    out = ['      <div class="chips" style="grid-template-columns:repeat(%d,1fr)">' % len(chips)]
    for jp, kn, cls in chips:
        out.append('        <div class="chip%s"><b>%s</b><span>%s</span></div>' % (cls, jp, kn))
    out.append('      </div>')
    return '\n'.join(out)

CSS = '''<style>
  @page{size:A4 portrait;margin:0}
  :root{--kn:__KN__pt;--jp:__JP__pt;--sup:__SUP__pt}
  *{box-sizing:border-box}
  html,body{margin:0;padding:0}
  body{background:#e8e4da;font-family:"Yu Mincho","游明朝","Hiragino Mincho ProN","MS PMincho","Songti SC","STSong","SimSun",serif;color:#2b2825;-webkit-print-color-adjust:exact;print-color-adjust:exact}

  .page{position:relative;width:210mm;height:297mm;margin:0 auto;background:#fdfcf8;overflow:hidden;
        box-shadow:0 3px 18px rgba(60,50,30,.22)}

  /* ---- 装饰层 ---- */
  .pat{position:absolute;inset:0;width:100%;height:100%;z-index:0}
  .mist{position:absolute;left:0;right:0;top:0;height:297mm;z-index:1;pointer-events:none}
  .mist i{position:absolute;left:-5%;width:110%;height:13mm;border-radius:50%;
    background:linear-gradient(90deg,rgba(255,255,255,0),rgba(255,255,255,.72) 30%,rgba(255,255,255,.72) 70%,rgba(255,255,255,0))}
  .scene{position:absolute;left:0;bottom:0;width:100%;height:52mm;z-index:2}
  .frame{position:absolute;inset:5.5mm;border:.45mm solid #b9a67e;z-index:3;pointer-events:none}
  .frame::after{content:"";position:absolute;inset:1.2mm;border:.18mm solid #d8cbaa}

  .inner{position:relative;z-index:4;padding:9.5mm 11mm 8mm;display:flex;flex-direction:column;height:100%}
  
  /* ---- 头部 ---- */
  .hd{display:flex;align-items:flex-end;justify-content:space-between;gap:5mm;flex:0 0 auto;
      border-bottom:.35mm solid #b9a67e;padding-bottom:2mm;margin-bottom:2.6mm}
  h1{margin:0;font-size:20pt;font-weight:600;letter-spacing:.04em;line-height:1.12;white-space:nowrap}
  h1 small{font-size:8.6pt;font-weight:400;color:#7d6a4e;letter-spacing:.03em;margin-left:2mm}
  .meta{font-size:8pt;color:#5c5346;text-align:right;line-height:1.62;white-space:nowrap}
  .meta b{color:#a4553f;font-weight:600}
  .rule{font-size:8.8pt;color:#4a4234;border:.2mm solid #d8cbaa;border-radius:1.2mm;flex:0 0 auto;
        padding:1.8mm 3mm;margin-bottom:2.6mm;line-height:1.7;background:#faf7ee}
  .rule b{color:#a4553f}

  /* ---- 谱面 ---- */
  .band{display:flex;flex-direction:column;justify-content:center;flex:1 1 auto;min-height:0;padding:.7mm 0}
  .plabel{text-align:left;font-size:8.4pt;color:#a4553f;letter-spacing:.08em;margin-bottom:.8mm}
  .plabel em{font-style:normal;color:#a08e6b;font-size:7.2pt}
  .row{display:flex;gap:2.1mm;align-items:stretch}
  .bar{position:relative;border:.2mm solid #ddd0b2;border-radius:1.4mm;
       padding:.9mm 1.1mm 1.1mm;display:flex;flex-direction:column;background:#fff;
       flex:var(--f,1) 1 0;min-width:0}
  .mn{font-family:Georgia,"Times New Roman",serif;font-size:7.4pt;color:#a2946f;margin-bottom:.7mm;
      display:flex;align-items:center;gap:1.4mm}
  .mn::after{content:"";flex:1;height:.15mm;background:#e6dcc2}
  .notes{display:flex;justify-content:space-around;align-items:flex-end;flex:1;padding-top:.4mm}
  .n{position:relative;display:flex;flex-direction:column;align-items:center;min-width:0;flex:0 1 auto;padding:0 .55mm}
  .jp{position:relative;font-family:Georgia,"Times New Roman",serif;font-size:var(--jp);color:#96814f;line-height:1.15;white-space:nowrap}
  .jp .d{position:absolute;left:50%;bottom:-1.6mm;transform:translateX(-50%);width:1mm;height:1mm;border-radius:50%;background:#96814f}
  .jp .u{position:absolute;left:50%;top:-1.7mm;transform:translateX(-50%);width:1mm;height:1mm;border-radius:50%;background:#96814f}
  .kn{font-size:var(--kn);line-height:1.08;margin-top:1.3mm;white-space:nowrap}
  .kn .k{font-size:var(--sup);vertical-align:super}
  .kn sup{font-size:var(--sup);vertical-align:super;font-weight:400}
  .kn.rest{font-size:calc(var(--kn) * .78);color:#8ea7bf}
  /* ★ 半音位 = 假名加红色删除线（不再写「半」字） */
  .h{text-decoration:line-through;text-decoration-color:#a4553f;
     text-decoration-thickness:.3mm;text-decoration-skip-ink:none}
  /* 八分：假名右侧短横；十六分：双短横 */
  .n.e .kn::after,.n.s .kn::after{content:"";position:absolute;right:-1.3mm;top:50%;width:1.6mm;height:.34mm;background:#2b2825;border-radius:.2mm;transform:translateY(-50%)}
  .n.s .kn::before{content:"";position:absolute;right:-1.3mm;top:calc(50% + 1.5mm);width:1.6mm;height:.34mm;background:#2b2825;border-radius:.2mm}
  /* 自由延长记号 */
  .fe{position:absolute;top:-2.8mm;left:50%;transform:translateX(-50%);width:3.2mm;height:1.8mm;
      border:.22mm solid #a4553f;border-bottom:none;border-radius:3.2mm 3.2mm 0 0;pointer-events:none}
  .fe::after{content:"";position:absolute;left:50%;bottom:0;transform:translateX(-50%);width:.8mm;height:.8mm;border-radius:50%;background:#a4553f}

  /* ---- 下方说明 ---- */
  .info{margin-top:3mm;flex:0 0 auto}
  h2{font-size:9.2pt;margin:0 0 1.8mm;font-weight:600;letter-spacing:.08em;color:#3c3529}
  h2.mt{margin-top:3mm}
  h2 em{font-style:normal;font-weight:400;font-size:7.4pt;color:#a08e6b;letter-spacing:0}
  h2::before{content:"";display:inline-block;width:1.3mm;height:3.2mm;background:#a4553f;margin-right:2mm;vertical-align:-.5mm}
  .chips{display:grid;gap:.9mm}
  .chip{border:.18mm solid #d5c8a8;background:#faf7ee;border-radius:1mm;padding:.9mm 0 .7mm;text-align:center}
  .chip b{display:block;font-family:Georgia,serif;font-size:calc(var(--jp) * 1.05);color:#a2946f;font-weight:400}
  .chip span{font-size:calc(var(--kn) * .92)}
  .chip .k{font-size:calc(var(--sup) * 1.1);vertical-align:super}
  .chip span.zero{font-size:calc(var(--kn) * .8);color:#8ea7bf}
  .chip.lo b{text-decoration:underline;text-underline-offset:1mm}
  ul.tips{margin:2.6mm 0 0;padding-left:4.4mm;font-size:8.4pt;line-height:1.62;color:#463f34;
          column-count:2;column-gap:8mm;column-rule:.15mm solid #e6dcc2}
  ul.tips li{margin-bottom:1.6mm;break-inside:avoid}
  ul.tips b{color:#a4553f}
  ul.tips .h{text-decoration-color:#a4553f}

  /* ---- 歌词（横排装饰）---- */
  .kotoba{position:relative;z-index:4;text-align:center;opacity:.62;flex:0 0 auto;margin-bottom:1.5mm}
  .kotoba p{margin:0;font-size:10pt;letter-spacing:.35em;color:#7a6547}
  .kotoba p+p{margin-top:1.2mm}

  .foot{position:relative;z-index:4;font-size:6.8pt;color:#6f6553;flex:0 0 auto;align-self:flex-start;
        background:rgba(253,252,248,.86);border:.15mm solid #ddd0b2;border-radius:.8mm;padding:1mm 2.4mm}
  .seal{position:absolute;right:11mm;bottom:8mm;width:10mm;height:10mm;background:#b0503c;color:#fdf8ec;
        z-index:6;border-radius:1mm;display:flex;align-items:center;justify-content:center;
        writing-mode:vertical-rl;text-orientation:upright;font-size:4.4mm;line-height:1.02;letter-spacing:.06em;
        box-shadow:0 0 0 .3mm rgba(120,50,38,.32)}
  .screenhint{max-width:210mm;margin:0 auto 5mm;font-size:12.5px;color:#6b6252;background:#fff8e6;
              border:1px solid #e2d3ac;border-radius:6px;padding:9px 13px;line-height:1.6}
  .printbtn{display:inline-block;margin-left:12px;vertical-align:middle;padding:6px 16px;font-size:13px;
            font-family:inherit;color:#fff;background:#a4553f;border:none;border-radius:5px;cursor:pointer;
            box-shadow:0 1px 3px rgba(0,0,0,.18)}
  .printbtn:hover{background:#8c4129}
  .printbtn:active{transform:translateY(1px)}
  @media print{.screenhint{display:none}body{background:#fff}.page{margin:0;box-shadow:none}}
</style>'''

CSS = (CSS.replace('__KN__', '%.2f' % KN)
          .replace('__JP__', '%.2f' % JP)
          .replace('__SUP__', '%.2f' % SUP))

FIT_JS = '''
<script>
(function(){
  var root = document.documentElement;
  var inner = document.querySelector('.page .inner');
  var DIAG = __DIAG__;
  function stats(){
    var v = 1, h = 0, worst = '';
    var bs = document.querySelectorAll('.band');
    for (var i = 0; i < bs.length; i++){
      var r = bs[i].scrollHeight / bs[i].clientHeight;
      if (r > v) v = r;
    }
    if (inner.scrollHeight > inner.clientHeight + 1) v = Math.max(v, inner.scrollHeight / inner.clientHeight);
    var ns = document.querySelectorAll('.notes');
    for (var i = 0; i < ns.length; i++){
      var box = ns[i], c = box.children.length, sum = 0;
      for (var j = 0; j < c; j++) sum += box.children[j].scrollWidth;
      var r = (sum + 5 * c) / box.clientWidth;
      if (r > h){ h = r; var b = box.closest('.bar'); worst = b ? b.querySelector('.mn').textContent : '?'; }
    }
    return [v, h, worst];
  }
  function set(s){
    root.style.setProperty('--kn', s + 'pt');
    root.style.setProperty('--jp', (s * 0.56).toFixed(2) + 'pt');
    root.style.setProperty('--sup', (s * 0.50).toFixed(2) + 'pt');
  }
  if (DIAG > 0){
    set(DIAG);
    var d = stats();
    document.title = 'D v=' + d[0].toFixed(3) + ' h=' + d[1].toFixed(3) + ' worstbar=' + d[2];
    return;
  }
  var best = 6;
  for (var s = 30; s >= 6; s -= 0.25){
    set(s);
    var st = stats();
    if (st[0] <= 1.001 && st[1] <= 1.0){ best = s; break; }
  }
  set(best);
  document.title = 'FIT=' + best;
})();
</script>
'''

FIT_JS = FIT_JS.replace('__DIAG__', ('%.2f' % DIAG) if DIAG > 0 else '0')

# 打印按钮：始终注入。脚本绑定 addEventListener，并移除内联 onclick 兜底，避免双重触发；
# 若平台在渲染时过滤了用户脚本，内联 onclick 仍可作为兜底。按钮位于 .screenhint 内，打印时随提示条一并隐藏。
PRINT_JS = '''
<script>
(function(){
  var b=document.getElementById('printBtn');
  if(b){
    b.onclick=null;
    b.addEventListener('click',function(){ window.print(); });
  }
})();
</script>
'''

TPL = '''<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="UTF-8">
<title>@@TITLE@@</title>
@@CSS@@
</head>
<body>

<div class="screenhint">打印提示：A4 纵向、缩放 <b>100%（实际大小）</b>，并勾选 <b>「背景图形 / Background graphics」</b>，花纹才会印出来。<button id="printBtn" class="printbtn" onclick="window.print()">打印此页</button></div>

<div class="page">
@@PAT@@@@MIST@@@@SCENE@@
  <div class="frame"></div>

  <div class="inner">

@@HDR@@
@@BODY@@

    <div class="info">
      <h2>本谱音位对照 <em>（带删除线者＝半音位）</em></h2>
@@CHIPS@@

      <h2 class="mt">演奏备忘</h2>
@@TIPS@@
    </div>

@@KOTOBA@@
    <div class="foot">@@FOOT@@</div>

  </div>
  <div class="seal">一音</div>
</div>
@@FITJS@@
@@PRINTJS@@
</body>
</html>
'''

SONGS = [
  dict(title='《故郷》尺八仮名譜 · 筒音作2 · A4', out='故乡_尺八假名谱_筒音作2_A4.html',
       hdr=GX_HDR, rows=GX_ROWS, chips=GX_CHIPS, tips=GX_TIPS, kotoba=GX_KOTOBa,
       scene=SCENE_GX, pat=PAT, mist=MIST, foot=GX_FOOT),
  dict(title='《太陽照常升起》尺八仮名譜 · 筒音作2 · A4', out='太阳照常升起_尺八假名谱_筒音作2_A4.html',
       hdr=TY_HDR, rows=TY_ROWS, chips=TY_CHIPS, tips=TY_TIPS, kotoba='',
       scene=SCENE_TY, pat=PAT, mist=MIST, foot=TY_FOOT),
]

for si, s in enumerate(SONGS):
    if ONLY and si + 1 != ONLY:
        continue
    plan = (P1, P2)[si] if si < 2 else None
    rows = plan_rows(s['rows'], plan) if plan else group(s['rows'], NROWS)
    body = emit_rows(rows)
    html = (TPL.replace('@@TITLE@@', s['title'])
               .replace('@@CSS@@', CSS)
               .replace('@@PAT@@', s['pat'])
               .replace('@@MIST@@', s['mist'])
               .replace('@@SCENE@@', s['scene'])
               .replace('@@HDR@@', s['hdr'])
               .replace('@@BODY@@', body)
               .replace('@@CHIPS@@', chips_html(s['chips']))
               .replace('@@TIPS@@', s['tips'])
               .replace('@@KOTOBA@@', s['kotoba'])
               .replace('@@FOOT@@', s['foot'])
               .replace('@@FITJS@@', FIT_JS if (FIT or DIAG) else '')
               .replace('@@PRINTJS@@', PRINT_JS))
    path = os.path.join(OUTDIR, s['out'])
    io.open(path, 'w', encoding='utf-8').write(html)
    print('written %-44s kn=%.2f jp=%.2f sup=%.2f  %d chars' % (s['out'], KN, JP, SUP, len(html)))
