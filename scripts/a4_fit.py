# -*- coding: utf-8 -*-
"""字号标定驱动：逐档生成 + 无头浏览器量测，打印每档的纵向/横向占用比。
   v = 内容高 / 可用高  （>1 纵向溢出）
   h = 音符自然宽 / 盒宽（>1 横向挤压）
   slack = 剩余纵向空间（mm，负数即溢出）
用法： python _fit.py [--p1=4,4,4,4] [--p2=4,4,4,4,1] 14 16 18
"""
import subprocess, re, os, sys, shutil


def _find_chrome():
    """跨平台定位 Chrome 可执行文件（Mac / Linux / Windows）。"""
    mac = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
    if os.path.exists(mac):
        return mac
    for c in ('google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser'):
        p = shutil.which(c)
        if p:
            return p
    for w in (r'C:\Program Files\Google\Chrome\Application\chrome.exe',
              r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe'):
        if os.path.exists(w):
            return w
    raise SystemExit('未找到 Chrome：请先安装 Chrome，或在脚本顶部手动设置 CHROME 变量。')


CHROME = _find_chrome()
D = os.getcwd()
PY = sys.executable
FILES = [('故乡', '故乡_尺八假名谱_筒音作2_A4.html'),
         ('太阳', '太阳照常升起_尺八假名谱_筒音作2_A4.html')]

passargs = [a for a in sys.argv[1:] if a.startswith('--p1=') or a.startswith('--p2=')]
sizes = [float(a) for a in sys.argv[1:] if not a.startswith('--')] or [12, 14, 16, 18]
tag = '  '.join(a.replace('--', '') for a in passargs)
print('### %s' % (tag if tag else '默认每行4小节'))

for size in sizes:
    cmd = [PY, os.path.join(D, '_gen_songs.py'), '--diag=%g' % size] + passargs
    r0 = subprocess.run(cmd, cwd=D, capture_output=True)
    for name, f in FILES:
        url = 'file://' + os.path.join(D, f).replace('\\', '/')
        r = subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--no-sandbox',
                            '--virtual-time-budget=6000', '--window-size=794,1123',
                            '--dump-dom', url], capture_output=True)
        t = r.stdout.decode('utf-8', 'replace')
        m = re.search(r'<title>(.*?)</title>', t, re.S)
        print('  %-5.2f  %-6s  %s' % (size, name, m.group(1).replace('DIAG ', '') if m else 'NO-TITLE'))
