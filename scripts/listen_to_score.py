#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
听音记谱器 → 尺八假名谱 · 数据桥

读取《听音记谱器》导出的「尺八谱数据」JSON（assets/listen-recorder.html 的
「下载尺八谱数据 .json」/「导出尺八谱数据」产物），按本技能权威规则
（references/notation-rules.md，而非页面 JS 的映射）**重算**假名与半音分级，
产出三样东西：

  1. stdout 摘要 —— 音名/简谱/假名序列、音域与出管核算、常规/非常规半音统计、
     六把管长的读法对比与推荐（供第三步「移调/选筒音」直接引用）
  2. --json-out —— 规范化中间数据（bars/notes/半音位清单），供人工校对与再加工
  3. 默认一份 A4 草案 HTML（筒音作 N · 逐小节卡片 · 打印按钮 · 字号实测脚本）

⚠ 听音只保证「有哪些音、什么顺序」，**节奏与分小节是草案**：给了拍号＋速度才按拍
  排小节，否则按「每 N 个音一组」临时成小节，出谱后必须对照原曲人工校对。

用法：
  python3 listen_to_score.py <尺八谱数据.json> [选项]
  cat data.json | python3 listen_to_score.py - [选项]

选项：
  --title 名称     覆盖曲名（默认取 JSON 的 title）
  --key  C|D|E♭..  覆盖调号 1=X（默认取 JSON 的 key.pc）
  --tube 1.5|1.6|1.8|2.0|2.1|2.2   覆盖管长（默认取 JSON 的 tube）
  --meter 4/4|3/4|2/4|6/8          覆盖拍号
  --bpm 80         覆盖速度；有拍号＋速度才按拍分小节、标八分/长音
  --per-bar 4      无速度时每组 N 个音临时成小节（默认 4）
  --rows 4,3,2     每行小节数（默认每行 4 小节，自动截断）
  --pickup         首组按弱起处理
  --out 路径       草案 HTML 输出路径
  --json-out 路径  规范化 JSON 输出路径
  --no-html        只出摘要与 JSON，不出草案谱
  --kn 13.25       固定假名字号（默认注入自动求解脚本，用 a4_shot.js 读 FIT=）
"""
import io, json, os, re, sys, datetime

# ============================================================================
# 权威映射（逐字对齐 references/notation-rules.md，不得按音高理论重推）
# ============================================================================
NOTE_NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
NOTE_DISP = ['C', 'D♭', 'D', 'E♭', 'E', 'F', 'F♯', 'G', 'A♭', 'A', 'B♭', 'B']
DEG = {0: '1', 1: '#1', 2: '2', 3: '#2', 4: '3', 5: '4', 6: '#4', 7: '5', 8: '#5', 9: '6', 10: '#6', 11: '7'}
MAJOR = [0, 2, 4, 5, 7, 9, 11]                      # 度数 → 相对 1 的半音数

TUBES = {'1.5': 65, '1.6': 64, '1.8': 62, '2.0': 60, '2.1': 59, '2.2': 58}
TUBE_LABEL = {'1.5': '1.5 尺（F 管）', '1.6': '1.6 尺（E 管）', '1.8': '1.8 尺（D 管 · 本调）',
              '2.0': '2.0 尺（C 管）', '2.1': '2.1 尺（B 管）', '2.2': '2.2 尺（B♭ 管）'}

# 偏移量（相对筒音的半音数）→ (假名, 是否半音位)；五声骨架落在 0/3/5/7/10
KANA = {0: ('ロ', 0), 2: ('ツ', 1), 3: ('ツ', 0), 4: ('レ', 1), 5: ('レ', 0),
        6: ('チ', 1), 7: ('チ', 0), 9: ('リ', 1), 10: ('リ', 0)}
KANA_UNDEF = {1, 8, 11}          # 无既定写法：先问用户，禁止自行发明
REGULAR_HALF = {'ツ', 'リ'}      # 常规半音＝<s>ツ</s>、<s>リ</s>；非常规＝<s>レ</s>、<s>チ</s>、<s>ヒ</s>
MAX_OFF = 22                     # ヒ（リ 的甲音）＝ 筒音 + 22，常用音域上限

DOT_HI, DOT_LO = '̇', '̣'       # 简谱高/低音点（文本场合：rule 行、chips、摘要）

A = '<span class="k">甲</span>'


def S(kn):
    return '<span class="h">%s</span>' % kn


def midi_to_name(m):
    r = int(round(m))
    return NOTE_NAMES[r % 12] + str(r // 12 - 1)


def freq_note_name(m):
    return midi_to_name(m)


def kana_of(midi, root):
    """按权威规则算假名。返回 dict(off, base, sup, half, level, low, undef, high, ok)"""
    off = midi - root
    if off < 0:
        return dict(off=off, base=None, sup=0, half=False, level=None,
                    low=True, undef=False, high=False, ok=False)
    undef = (off % 12) in KANA_UNDEF
    high = off > MAX_OFF
    if undef:
        return dict(off=off, base=None, sup=0, half=False, level=None,
                    low=False, undef=True, high=high, ok=False)
    octv = off // 12
    base, half = KANA[off % 12]
    if base == 'リ' and octv >= 1:      # ★ ヒ 规则：リ 的甲音写作 ヒ
        base, octv = 'ヒ', octv - 1
    level = None
    if half:
        level = '常规' if base in REGULAR_HALF else '非常规'
    return dict(off=off, base=base, sup=octv, half=bool(half), level=level,
                low=False, undef=False, high=high, ok=True)


def kana_text(k):
    if k['low']:
        return '↓'
    if k['undef']:
        return '?'
    return k['base'] + ('甲' * k['sup']) + ('(半)' if k['half'] else '') + ('(高)' if k['high'] else '')


def kana_html(k):
    if k['low']:
        return '<i class="low">↓</i>'
    if k['undef']:
        return '<i class="low">?</i>'
    body = k['base'] + (A * k['sup'])
    return S(body) if k['half'] else body


def jp_disp(num):
    return num.replace('#', '♯')


def jp_text(num, octv):
    return jp_disp(num) + (DOT_HI * octv if octv > 0 else DOT_LO * (-octv))


def jp_html(num, octv):
    s = num.replace('#', '<i class="acc">♯</i>')
    if octv > 0:
        s += '<i class="u"></i>' * octv
    if octv < 0:
        s += '<i class="d"></i>' * (-octv)
    return s


def detect_key(mids):
    """简化版调号判断（与记谱器同思路：大调音级加权）。"""
    hist = [0] * 12
    for m in mids:
        hist[m % 12] += 1
    best, score = 0, -1
    for r in range(12):
        s = sum(hist[(r + iv) % 12] for iv in MAJOR)
        s += hist[r] * 0.9 + hist[(r + 7) % 12] * 0.5 + hist[(r + 4) % 12] * 0.3
        if s > score:
            best, score = r, s
    return best


def compute_base(mids, root_pc):
    best, cnt = 60, -1
    for octv in range(2, 8):
        base = (octv + 1) * 12 + root_pc
        c = sum(1 for m in mids if base <= m <= base + 11)
        if c > cnt:
            best, cnt = base, c
    return best


def deg_of(midi, root_pc, base_midi):
    d = midi - base_midi
    return DEG[d % 12], d // 12


def reading_of(tube_pc, root_pc):
    """筒音作 N：N = 筒音在该调下的度数。"""
    return DEG[(tube_pc - root_pc) % 12]


def parse_key(s):
    s = s.strip().replace('♯', '#').replace('♭', 'b')
    table = {'C': 0, 'C#': 1, 'Db': 1, 'D': 2, 'D#': 3, 'Eb': 3, 'E': 4, 'F': 5, 'F#': 6,
             'Gb': 6, 'G': 7, 'G#': 8, 'Ab': 8, 'A': 9, 'A#': 10, 'Bb': 10, 'B': 11}
    if s.upper() not in table:
        raise SystemExit('认不得这个调号：%s（可写 C/D/E♭/F♯…）' % s)
    return table[s.upper()]


METER_BEATS = {'4/4': 4, '3/4': 3, '2/4': 2, '6/8': 3, '12/8': 6}   # 每小节的四分音符数


# ============================================================================
# 主流程
# ============================================================================
def load(path):
    if path == '-':
        raw = sys.stdin.read()
    else:
        raw = io.open(path, encoding='utf-8').read()
    raw = raw.strip()
    # 容错：允许从聊天里直接粘贴（可能带 ```json 围栏或前后说明文字）
    m = re.search(r'\{.*\}|\[.*\]', raw, re.S)
    if not m:
        raise SystemExit('没找到 JSON 内容。请把《听音记谱器》导出的「尺八谱数据」整个粘进来或给文件路径。')
    data = json.loads(m.group(0))
    if isinstance(data, list):
        data = {'notes': data}
    if not data.get('notes'):
        raise SystemExit('JSON 里没有 notes（音符序列），没法排谱。')
    return data


def main():
    argv = sys.argv[1:]
    if not argv or argv[0] in ('-h', '--help'):
        print(__doc__)
        return
    src = argv[0]
    opt = {}
    for i, a in enumerate(argv[1:]):
        if a.startswith('--'):
            opt[a[2:]] = (argv[i + 2] if i + 2 < len(argv) and not argv[i + 2].startswith('--') else True)

    data = load(src)
    notes_in = data['notes']

    title = opt.get('title') or data.get('title') or '听音草案'
    if isinstance(opt.get('title'), str) and opt.get('title') is True:
        title = '听音草案'
    key_pc = parse_key(opt['key']) if isinstance(opt.get('key'), str) else int(data.get('key', {}).get('pc', detect_key([n['midi'] for n in notes_in])))
    tube_size = opt.get('tube') if isinstance(opt.get('tube'), str) else None
    if not tube_size:
        tsize = (data.get('tube') or {}).get('size', '')
        m = re.search(r'(1\.5|1\.6|1\.8|2\.0|2\.1|2\.2)', tsize)
        tube_size = m.group(1) if m else '1.8'
    if tube_size not in TUBES:
        raise SystemExit('管长只认 ' + ' '.join(TUBES))
    root = TUBES[tube_size]
    meter = opt.get('meter') if isinstance(opt.get('meter'), str) else (data.get('meter') or '')
    bpm = opt.get('bpm') if isinstance(opt.get('bpm'), str) else data.get('bpm')
    bpm = float(bpm) if bpm else None
    per_bar = int(opt['per-bar']) if isinstance(opt.get('per-bar'), str) else 4
    rows_spec = [int(x) for x in opt['rows'].split(',')] if isinstance(opt.get('rows'), str) else None
    pickup = bool(opt.get('pickup'))
    kn_fix = float(opt['kn']) if isinstance(opt.get('kn'), str) else None
    out_html = opt.get('out') if isinstance(opt.get('out'), str) else None
    json_out = opt.get('json-out') if isinstance(opt.get('json-out'), str) else None
    no_html = bool(opt.get('no-html'))

    # ---- 逐音按权威规则重算 ----
    mids = [int(n['midi']) for n in notes_in]
    base_midi = compute_base(mids, key_pc)
    notes = []
    t = 0.0
    for i, n in enumerate(notes_in):
        midi = int(n['midi'])
        dur = float(n.get('dur', 0.25))
        k = kana_of(midi, root)
        num, octv = deg_of(midi, key_pc, base_midi)
        notes.append(dict(i=i + 1, name=midi_to_name(midi), midi=midi, deg=num, oct=octv,
                          kana=k, dur=dur, start=round(t, 3),
                          cents=n.get('cents'), conf=n.get('conf')))
        t += dur
    total_dur = t

    # ---- 统计 ----
    lows = [n for n in notes if n['kana']['low']]
    undefs = [n for n in notes if n['kana']['undef']]
    highs = [n for n in notes if n['kana']['high']]
    halves = [n for n in notes if n['kana']['half']]
    reg = [n for n in halves if n['kana']['level'] == '常规']
    irr = [n for n in halves if n['kana']['level'] == '非常规']
    lo_midi, hi_midi = min(mids), max(mids)
    out_of_range = [n for n in notes if n['kana']['low'] or n['kana']['high'] or n['kana']['undef']]

    # ---- 六把管读法对比（第三步「移调/选筒音」的实测依据）----
    tube_table = []
    for ts, tr in sorted(TUBES.items(), key=lambda kv: -kv[1]):
        r = reading_of(tr % 12, key_pc)
        reg_c = irr_c = out_c = und_c = 0
        for m in mids:
            k = kana_of(m, tr)
            if k['low'] or k['high']:
                out_c += 1
            elif k['undef']:
                und_c += 1
            if k['half']:
                if k['level'] == '常规':
                    reg_c += 1
                else:
                    irr_c += 1
        tube_table.append(dict(tube=ts, root=midi_to_name(tr), reading=r,
                               regular=reg_c, irregular=irr_c, out=out_c, undef=und_c))
    feasible = [t_ for t_ in tube_table if t_['out'] == 0 and t_['undef'] == 0]
    best = min(feasible, key=lambda t_: (t_['irregular'], abs(TUBES[t_['tube']] - root))) if feasible else None

    # ---- 分小节 ----
    bar_notes = []
    if meter in METER_BEATS and bpm:
        beat = 60.0 / bpm
        bar_sec = METER_BEATS[meter] * beat
        cur = []
        for n in notes:
            idx = int(n['start'] / bar_sec)
            if pickup and idx > 0:
                idx -= 1
            if cur and int(cur[0]['start'] / bar_sec) != idx:
                bar_notes.append(cur)
                cur = []
            cur.append(n)
        if cur:
            bar_notes.append(cur)
        mode_txt = '按 %s ♩=%.0f 排小节（%d 小节）' % (meter, bpm, len(bar_notes))
        # 八分 / 长音标记
        for n in notes:
            b = n['dur'] / beat
            n['flag'] = 's' if b < 0.32 else ('e' if b < 0.78 else ('long' if b > 1.6 else ''))
    else:
        cur = []
        for n in notes:
            cur.append(n)
            if len(cur) >= per_bar:
                bar_notes.append(cur)
                cur = []
        if cur:
            bar_notes.append(cur)
        mode_txt = '无速度信息：每 %d 个音临时成一组（共 %d 组）——节奏需人工校对' % (per_bar, len(bar_notes))
        med = sorted(n['dur'] for n in notes)[len(notes) // 2]
        for n in notes:
            n['flag'] = 'long' if n['dur'] >= med * 1.9 else ''

    # ---- 摘要输出 ----
    L = []
    L.append('《%s》听音 → 假名谱数据桥' % title)
    L.append('来源：听音记谱器（%s）｜ 音符 %d 个 ｜ 总时长 %.1f 秒' % (data.get('generatedAt', '—'), len(notes), total_dur))
    L.append('调号 1=%s ｜ %s ｜ 筒音 %s ｜ 筒音作 %s（1=%s）'
             % (NOTE_DISP[key_pc], TUBE_LABEL[tube_size], midi_to_name(root),
                reading_of(root % 12, key_pc), NOTE_DISP[key_pc]))
    L.append('分小节：%s' % mode_txt)
    L.append('')
    L.append('音域：%s（%s）～ %s（%s）' % (midi_to_name(lo_midi), kana_text(kana_of(lo_midi, root)),
                                          midi_to_name(hi_midi), kana_text(kana_of(hi_midi, root))))
    L.append('出管/待定义音：%d 处（低于筒音 %d、超上限 %d、无既定写法 %d）'
             % (len(out_of_range), len(lows), len(highs), len(undefs)))
    if lows:
        L.append('  ↓ 低于筒音：%s' % ', '.join(sorted({n['name'] for n in lows})))
    if highs:
        L.append('  ↑ 超上限：%s' % ', '.join(sorted({n['name'] for n in highs})))
    if undefs:
        L.append('  ? 无既定写法（先问用户，禁止自行发明）：%s' % ', '.join(sorted({n['name'] for n in undefs})))
    L.append('半音位：常规 %d 处、非常规 %d 处（合计 %d）'
             % (len(reg), len(irr), len(halves)))
    if reg:
        L.append('  常规（不计入负担）：%s' % ' '.join(kana_text(n['kana']) for n in reg))
    if irr:
        L.append('  非常规（要尽量消除）：%s' % ' '.join(kana_text(n['kana']) for n in irr))
    L.append('')
    L.append('六把管读法对比（同一旋律、同一调 1=%s）——非常规半音最少且不出管者最优：' % NOTE_DISP[key_pc])
    L.append('  管长     筒音   读法   出管  待定义  常规半音  非常规半音')
    for t_ in tube_table:
        mark = ''
        if t_['tube'] == tube_size:
            mark += ' ◀ 当前'
        if best and t_['tube'] == best['tube']:
            mark += ' ★ 推荐'
        L.append('  %-6s  %4s   作 %s   %3d    %3d      %3d       %3d%s'
                 % (t_['tube'], t_['root'], t_['reading'], t_['out'], t_['undef'], t_['regular'], t_['irregular'], mark))
    if best and best['tube'] != tube_size:
        L.append('')
        L.append('★ 建议改用 %s（%s，筒音作 %s）：非常规半音 %d 处、出管 0 处；当前 %s 为 %d 处。'
                 % (TUBE_LABEL[best['tube']], best['tube'], best['reading'], best['irregular'],
                    tube_size, [t_ for t_ in tube_table if t_['tube'] == tube_size][0]['irregular']))
    L.append('')
    L.append('音名序列：' + ' '.join(n['name'] for n in notes))
    L.append('简谱序列：' + ' '.join(jp_text(n['deg'], n['oct']) for n in notes))
    L.append('假名序列：' + ' '.join(kana_text(n['kana']) for n in notes))
    summary = '\n'.join(L)
    print(summary)

    # ---- 规范化 JSON ----
    norm = dict(tool='listen_to_score', v=1, generatedAt=datetime.datetime.now().isoformat(timespec='seconds'),
                source='listening', title=title,
                key=dict(label='1 = ' + NOTE_DISP[key_pc], pc=key_pc),
                tube=dict(size=tube_size, label=TUBE_LABEL[tube_size], rootName=midi_to_name(root), rootMidi=root),
                reading=reading_of(root % 12, key_pc), meter=meter, bpm=bpm,
                noteCount=len(notes), totalDur=round(total_dur, 2),
                barMode=mode_txt, barCount=len(bar_notes),
                range=dict(low=dict(name=midi_to_name(lo_midi), kana=kana_text(kana_of(lo_midi, root))),
                           high=dict(name=midi_to_name(hi_midi), kana=kana_text(kana_of(hi_midi, root)))),
                halfStats=dict(regular=len(reg), irregular=len(irr),
                               low=len(lows), high=len(highs), undef=len(undefs)),
                tubeTable=tube_table,
                recommendation=best,
                notes=[dict(i=n['i'], name=n['name'], midi=n['midi'], deg=n['deg'], oct=n['oct'],
                            kana=kana_text(n['kana']), base=n['kana']['base'], sup=n['kana']['sup'],
                            half=n['kana']['half'], level=n['kana']['level'],
                            low=n['kana']['low'], undef=n['kana']['undef'], high=n['kana']['high'],
                            dur=round(n['dur'], 3), start=n['start'], flag=n.get('flag', ''),
                            cents=n.get('cents'), conf=n.get('conf')) for n in notes],
                bars=[[n['i'] for n in bar] for bar in bar_notes])
    if json_out:
        io.open(json_out, 'w', encoding='utf-8').write(json.dumps(norm, ensure_ascii=False, indent=1))
        print('\n规范化 JSON → %s' % json_out)

    if no_html:
        return

    # ---- A4 草案 ----
    html = build_html(norm, bar_notes, title, key_pc, tube_size, root, meter, bpm,
                      rows_spec, kn_fix, pickup)
    if not out_html:
        safe = re.sub(r'[\\/:*?"<>|]', '_', title) or '听音草案'
        out_html = '%s_听音草案_筒音作%s_A4.html' % (safe, reading_of(root % 12, key_pc))
    io.open(out_html, 'w', encoding='utf-8').write(html)
    print('A4 草案   → %s' % os.path.abspath(out_html))
    print('核版：node scripts/a4_shot.js "%s" shot.png   （读 FIT= 与逐行占用比）' % os.path.abspath(out_html))


# ============================================================================
# A4 草案（沿用技能标准版式：逐小节卡片 + 删除线半音位 + 打印按钮 + 字号实测）
# ============================================================================
CSS = '''<style>
  @page{size:A4 portrait;margin:0}
  :root{--kn:__KN__pt;--jp:__JP__pt;--sup:__SUP__pt}
  *{box-sizing:border-box}
  html,body{margin:0;padding:0}
  body{background:#e8e4da;font-family:"Yu Mincho","游明朝","Hiragino Mincho ProN","MS PMincho","Songti SC","STSong","SimSun",serif;color:#2b2825;-webkit-print-color-adjust:exact;print-color-adjust:exact}
  .page{position:relative;width:210mm;height:297mm;margin:0 auto;background:#fdfcf8;overflow:hidden;box-shadow:0 3px 18px rgba(60,50,30,.22)}
  .frame{position:absolute;inset:5.5mm;border:.45mm solid #b9a67e;z-index:3;pointer-events:none}
  .frame::after{content:"";position:absolute;inset:1.2mm;border:.18mm solid #d8cbaa}
  .inner{position:relative;z-index:4;padding:9.5mm 11mm 8mm;display:flex;flex-direction:column;height:100%}
  .hd{display:flex;align-items:flex-end;justify-content:space-between;gap:5mm;flex:0 0 auto;border-bottom:.35mm solid #b9a67e;padding-bottom:2mm;margin-bottom:2.6mm}
  h1{margin:0;font-size:18pt;font-weight:600;letter-spacing:.04em;line-height:1.12;white-space:nowrap}
  h1 small{font-size:8.6pt;font-weight:400;color:#7d6a4e;letter-spacing:.03em;margin-left:2mm}
  .meta{font-size:8pt;color:#5c5346;text-align:right;line-height:1.62;white-space:nowrap}
  .meta b{color:#a4553f;font-weight:600}
  .rule{font-size:8.8pt;color:#4a4234;border:.2mm solid #d8cbaa;border-radius:1.2mm;flex:0 0 auto;padding:1.8mm 3mm;margin-bottom:2.6mm;line-height:1.7;background:#faf7ee}
  .rule b{color:#a4553f}
  .band{display:flex;flex-direction:column;justify-content:center;flex:1 1 auto;min-height:0;padding:.7mm 0}
  .plabel{text-align:left;font-size:8.4pt;color:#a4553f;letter-spacing:.08em;margin-bottom:.8mm}
  .plabel em{font-style:normal;color:#a08e6b;font-size:7.2pt}
  .row{display:flex;gap:2.1mm;align-items:stretch}
  .bar{position:relative;border:.2mm solid #ddd0b2;border-radius:1.4mm;padding:.9mm 1.1mm 1.1mm;display:flex;flex-direction:column;background:#fff;flex:var(--f,1) 1 0;min-width:0}
  .mn{font-family:Georgia,"Times New Roman",serif;font-size:7.4pt;color:#a2946f;margin-bottom:.7mm;display:flex;align-items:center;gap:1.4mm}
  .mn::after{content:"";flex:1;height:.15mm;background:#e6dcc2}
  .notes{display:flex;justify-content:space-around;align-items:flex-end;flex:1;padding-top:.4mm}
  .n{position:relative;display:flex;flex-direction:column;align-items:center;min-width:0;flex:0 1 auto;padding:0 .55mm}
  .jp{position:relative;font-family:Georgia,"Times New Roman",serif;font-size:var(--jp);color:#96814f;line-height:1.15;white-space:nowrap}
  .jp .d{position:absolute;left:50%;bottom:-1.6mm;transform:translateX(-50%);width:1mm;height:1mm;border-radius:50%;background:#96814f}
  .jp .u{position:absolute;left:50%;top:-1.7mm;transform:translateX(-50%);width:1mm;height:1mm;border-radius:50%;background:#96814f}
  .jp .acc{font-style:normal;font-size:.72em;vertical-align:.1em;color:#a4553f}
  .kn{font-size:var(--kn);line-height:1.08;margin-top:1.3mm;white-space:nowrap}
  .kn .k{font-size:var(--sup);vertical-align:super}
  .kn .low{font-size:calc(var(--kn) * .8);color:#a4553f;font-style:normal}
  .kn.rest{font-size:calc(var(--kn) * .78);color:#8ea7bf}
  .h{text-decoration:line-through;text-decoration-color:#a4553f;text-decoration-thickness:.3mm;text-decoration-skip-ink:none}
  .n.e .kn::after{content:"";position:absolute;right:-1.3mm;top:50%;width:1.6mm;height:.34mm;background:#2b2825;border-radius:.2mm;transform:translateY(-50%)}
  .n.long .jp{letter-spacing:.06em}
  .info{margin-top:3mm;flex:0 0 auto}
  h2{font-size:9.2pt;margin:0 0 1.8mm;font-weight:600;letter-spacing:.08em;color:#3c3529}
  h2.mt{margin-top:3mm}
  h2::before{content:"";display:inline-block;width:1.3mm;height:3.2mm;background:#a4553f;margin-right:2mm;vertical-align:-.5mm}
  .chips{display:grid;gap:.9mm}
  .chip{border:.18mm solid #d5c8a8;background:#faf7ee;border-radius:1mm;padding:.9mm 0 .7mm;text-align:center}
  .chip b{display:block;font-family:Georgia,serif;font-size:calc(var(--jp) * 1.05);color:#a2946f;font-weight:400}
  .chip span{font-size:calc(var(--kn) * .92)}
  .chip .k{font-size:calc(var(--sup) * 1.1);vertical-align:super}
  ul.tips{margin:2.6mm 0 0;padding-left:4.4mm;font-size:8.4pt;line-height:1.62;color:#463f34;column-count:2;column-gap:8mm;column-rule:.15mm solid #e6dcc2}
  ul.tips li{margin-bottom:1.6mm;break-inside:avoid}
  ul.tips b{color:#a4553f}
  .foot{position:relative;z-index:4;font-size:6.8pt;color:#6f6553;flex:0 0 auto;align-self:flex-start;background:rgba(253,252,248,.86);border:.15mm solid #ddd0b2;border-radius:.8mm;padding:1mm 2.4mm}
  .seal{position:absolute;right:11mm;bottom:8mm;width:10mm;height:10mm;background:#b0503c;color:#fdf8ec;z-index:6;border-radius:1mm;display:flex;align-items:center;justify-content:center;writing-mode:vertical-rl;text-orientation:upright;font-size:4.4mm;line-height:1.02;letter-spacing:.06em;box-shadow:0 0 0 .3mm rgba(120,50,38,.32)}
  .screenhint{max-width:210mm;margin:0 auto 5mm;font-size:12.5px;color:#6b6252;background:#fff8e6;border:1px solid #e2d3ac;border-radius:6px;padding:9px 13px;line-height:1.6}
  .printbtn{display:inline-block;margin-left:12px;vertical-align:middle;padding:6px 16px;font-size:13px;font-family:inherit;color:#fff;background:#a4553f;border:none;border-radius:5px;cursor:pointer;box-shadow:0 1px 3px rgba(0,0,0,.18)}
  .printbtn:hover{background:#8c4129}
  @media print{.screenhint{display:none}body{background:#fff}.page{margin:0;box-shadow:none}}
</style>'''

FIT_JS = '''
<script>
(function(){
  var root = document.documentElement;
  var inner = document.querySelector('.page .inner');
  function stats(){
    var v = 1, h = 0;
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
      if (r > h) h = r;
    }
    return [v, h];
  }
  function set(s){
    root.style.setProperty('--kn', s + 'pt');
    root.style.setProperty('--jp', (s * 0.56).toFixed(2) + 'pt');
    root.style.setProperty('--sup', (s * 0.50).toFixed(2) + 'pt');
  }
  var best = 6;
  for (var s = 26; s >= 6; s -= 0.25){
    set(s);
    var st = stats();
    if (st[0] <= 1.001 && st[1] <= 1.0){ best = s; break; }
  }
  set(best);
  document.title = 'FIT=' + best;
})();
</script>
'''

PRINT_JS = '''
<script>
(function(){
  var b=document.getElementById('printBtn');
  if(b){ b.onclick=null; b.addEventListener('click',function(){ window.print(); }); }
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

<div class="screenhint">听音草案 · 打印提示：A4 纵向、缩放 <b>100%（实际大小）</b>，并勾选 <b>「背景图形 / Background graphics」</b>。<button id="printBtn" class="printbtn" onclick="window.print()">打印此页</button></div>

<div class="page">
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

    <div class="foot">@@FOOT@@</div>

  </div>
  <div class="seal">草案</div>
</div>
@@FITJS@@
@@PRINTJS@@
</body>
</html>
'''


def clean(s):
    s = re.sub(r'<i class="(?:d|u|acc|low)"></i>', '', s)
    s = re.sub(r'<sup>[^<]*</sup>', '', s)
    s = re.sub(r'<span class="k">[^<]*</span>', '', s)
    s = re.sub(r'<[^>]+>', '', s)
    return s


def text_em(s):
    import unicodedata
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


def cell_pt(jp, kn, jp_sz, kn_sz, sup_sz):
    w_jp = text_em(clean(jp)) * jp_sz + sup_count(jp) * 0.55 * sup_sz
    w_kn = text_em(clean(kn)) * kn_sz + sup_count(kn) * 0.60 * sup_sz
    return max(w_jp, w_kn) + 2 * (0.55 * 2.8346) + (1.4 * 2.8346 if kn else 0)


def build_html(norm, bar_notes, title, key_pc, tube_size, root, meter, bpm,
               rows_spec, kn_fix, pickup):
    reading = reading_of(root % 12, key_pc)
    notes_by_i = {n['i']: n for n in norm['notes']}

    # 逐音单元格
    def cell(n, prev):
        jp = jp_html(n['deg'], n['oct'])
        kn = kana_html(n['kana'])
        cls = ''
        if n.get('flag') == 'e':
            cls = ' e'
        elif n.get('flag') == 's':
            cls = ' e'
        if n.get('flag') == 'long':
            jp += ' —'
            kn += ' —'
        return (jp, kn, cls)

    # 小节 → 行
    rows_spec = rows_spec or []
    bars = []
    for bi, bar in enumerate(bar_notes):
        if pickup and bi == 0:
            mn = '弱起'
        else:
            mn = str(bi + 1 - (1 if pickup else 0))
        cells = []
        prev_end = None
        for n in bar:
            if prev_end is not None and n['start'] - prev_end >= 0.25:
                cells.append(('0', '<i class="low">〇</i>', 'rest'))
            cells.append(cell(n, prev_end))
            prev_end = n['start'] + n['dur']
        bars.append((mn, cells))

    nrows = []
    i = 0
    ri = 0
    while i < len(bars):
        k = rows_spec[ri] if ri < len(rows_spec) else 4
        chunk = bars[i:i + k]
        rng = chunk[0][0] if len(chunk) == 1 else '%s–%s' % (chunk[0][0], chunk[-1][0])
        nrows.append(('%s <em>（%s）</em>' % (title, rng), chunk))
        i += k
        ri += 1

    KN = kn_fix or 13.0
    JP, SUP = round(KN * 0.56, 2), round(KN * 0.50, 2)

    body = []
    for label, chunk in nrows:
        ws = []
        for mn, cells in chunk:
            ws.append(sum(cell_pt(jp, kn, JP, KN, SUP) for jp, kn, cls in cells) + 12.2)
        tot = sum(ws)
        body.append('<div class="band">')
        body.append('  <div class="plabel">%s</div>' % label)
        body.append('  <div class="row">')
        for (mn, cells), w in zip(chunk, ws):
            f = round(w / tot * len(chunk), 4)
            body.append('    <div class="bar" style="--f:%s"><span class="mn">%s</span>' % (f, mn))
            body.append('      <div class="notes">')
            for jp, kn, cls in cells:
                body.append('        <div class="n%s"><span class="jp">%s</span><span class="kn%s">%s</span></div>'
                            % (cls, jp, ' rest' if cls == 'rest' else '', kn))
            body.append('      </div>')
            body.append('    </div>')
        body.append('  </div>')
        body.append('</div>')
    body_html = '\n'.join(body)

    # 对照 rule 行：按出现的（度数, 八度）生成
    seen = {}
    for n in norm['notes']:
        seen.setdefault((n['deg'].lstrip('#'), n['oct']), (n['deg'], n['oct'], n))
    parts = []
    for (dnum, octv) in sorted(seen, key=lambda k: (int(k[0]) if k[0].isdigit() else 9, k[1])):
        n = seen[(dnum, octv)][2]
        parts.append('%s＝%s' % (jp_text(n['deg'], n['oct']),
                                 kana_html(kana_of(n['midi'], root))))
    rule = ('<b>筒音作 %s 对照：</b>%s。<b>假名带删除线者＝半音位</b>（俯吹半音）。'
            % (reading, ' ｜ '.join(parts)))

    # chips：本谱用到的音位
    chips_seen = []
    for n in norm['notes']:
        key = (n['deg'], n['oct'])
        if key not in [(c[0], c[1]) for c in chips_seen]:
            chips_seen.append((n['deg'], n['oct'], n))
    chips_html = ['      <div class="chips" style="grid-template-columns:repeat(%d,1fr)">' % min(len(chips_seen), 12)]
    for deg, octv, n in chips_seen[:12]:
        cls = ' lo' if n['oct'] < 0 else ''
        chips_html.append('        <div class="chip%s"><b>%s</b><span>%s</span></div>'
                          % (cls, jp_text(deg, octv), kana_html(kana_of(n['midi'], root))))
    chips_html.append('      </div>')
    chips_html = '\n'.join(chips_html)

    # 备忘
    hs = norm['halfStats']
    tips = ['<ul class="tips">',
            '  <li><b>草案声明：</b>本谱由《听音记谱器》听音数据直接排成，<b>音高可靠、节奏与小节划分是草案</b>（%s），对照原曲校对后再定稿。</li>' % norm['barMode'],
            '  <li><b>读法：</b>%s ｜ 筒音作 %s（1＝%s）。%s</li>'
            % (TUBE_LABEL[tube_size], reading, NOTE_DISP[key_pc],
               ('推荐改用 %s（非常规半音 %d 处、不出管）。' % (TUBE_LABEL[norm['recommendation']['tube']], norm['recommendation']['irregular']))
               if norm.get('recommendation') and norm['recommendation']['tube'] != tube_size else '当前管长已是不出管且非常规半音最少的读法。'),
            '  <li><b>音域：</b>%s（%s）～ %s（%s）。' % (norm['range']['low']['name'], norm['range']['low']['kana'],
                                                        norm['range']['high']['name'], norm['range']['high']['kana']),
            '半音位：常规 %d 处、<b>非常规 %d 处</b>（%s）。</li>'
            % (hs['regular'], hs['irregular'],
               ' '.join(sorted({kana_html(kana_of(n['midi'], root)) for n in norm['notes'] if n['level'] == '非常规'})) or '无'),
            ]
    if hs['undef']:
        tips.append('  <li><b>待定义音位：</b>%d 处无既定写法（%s）——<b>先问用户，禁止自行发明</b>。</li>'
                    % (hs['undef'], ', '.join(sorted({n['name'] for n in norm['notes'] if n['undef']}))))
    if hs['low'] or hs['high']:
        tips.append('  <li><b>出管音：</b>低于筒音 %d 处、超上限 %d 处——需八度折叠或换读法，出正式谱前先与用户确认。</li>'
                    % (hs['low'], hs['high']))
    tips.append('  <li><b>奏法：</b>句首アタリ点舌；长音加ゆり；句末〇处换气。听音谱无力度信息，按乐句起伏做息づかい。</li>')
    tips.append('</ul>')
    tips_html = '\n'.join(tips)

    hdr = '''    <div class="hd">
      <h1>《%s》<small>听音草案 · 尺八仮名譜</small></h1>
      <div class="meta">
        %s ｜ 筒音（全孔閉）＝ <b>%s</b> ｜ 筒音作 <b>%s</b>（1＝%s）<br>
        %s ｜ 音符 %d 個 · %.1f 秒 ｜ <b>聽音草案</b>（節奏待校對）<br>
        <b>假名带删除线＝半音位</b> ｜ 〇＝気口
      </div>
    </div>

    <div class="rule">%s</div>
''' % (title, TUBE_LABEL[tube_size], midi_to_name(root), reading, NOTE_DISP[key_pc],
       ('%s ♩=%.0f' % (meter, bpm)) if (meter and bpm) else '自由速度（節奏待校對）',
       norm['noteCount'], norm['totalDur'], rule)

    foot = '来源：《听音记谱器》听音数据 · %s ｜ 草案由数据桥自动排版，节奏与分小节需人工校对 ｜ 制谱：尺八假名谱技能' % (
        norm.get('generatedAt') or '—')

    css = (CSS.replace('__KN__', '%.2f' % KN).replace('__JP__', '%.2f' % JP).replace('__SUP__', '%.2f' % SUP))
    html = (TPL.replace('@@TITLE@@', '《%s》听音草案 · 筒音作%s · A4' % (title, reading))
               .replace('@@CSS@@', css)
               .replace('@@HDR@@', hdr)
               .replace('@@BODY@@', body_html)
               .replace('@@CHIPS@@', chips_html)
               .replace('@@TIPS@@', tips_html)
               .replace('@@FOOT@@', foot)
               .replace('@@FITJS@@', '' if kn_fix else FIT_JS)
               .replace('@@PRINTJS@@', PRINT_JS))
    return html


if __name__ == '__main__':
    main()
