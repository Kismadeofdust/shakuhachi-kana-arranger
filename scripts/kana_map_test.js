#!/usr/bin/env node
/**
 * 契约测试：验证「听音记谱器」的假名映射与本技能 references/notation-rules.md 的规则一致。
 *
 * 为什么需要它：流水线被拆成两半——记谱器负责「音高 → 假名」（代码），
 * 本技能负责「假名 → 谱面」（文档）。两半一旦漂移，K 拿到的假名草稿就是错的。
 * 这个脚本把 SKILL.md 第四步的对照表写成断言，直接跑记谱器的真代码。
 *
 * Usage:
 *   node kana_map_test.js [path/to/listen-recorder.html]
 *   Default: ../assets/listen-recorder.html relative to this script.
 *
 * Prerequisite: the recorder's inline script keeps DOM access inside functions
 * and ends with an init guard, so a null DOM stub safely skips initialization.
 */
const fs = require('fs'), path = require('path'), vm = require('vm');

const file = process.argv[2] ||
  path.join(__dirname, '..', 'assets', 'listen-recorder.html');
if (!fs.existsSync(file)) {
  console.error('找不到记谱器文件：' + file);
  process.exit(2);
}
const html = fs.readFileSync(file, 'utf8');
const i = html.lastIndexOf('<script');
const body = html.slice(html.indexOf('>', i) + 1, html.indexOf('</script>', i));

const ctx = { document: { getElementById: () => null }, window: {}, navigator: {}, console };
vm.createContext(ctx);
vm.runInContext(body, ctx, { filename: 'recorder.js' });

let pass = 0, fail = 0;
const eq = (a, e, label) => {
  if (JSON.stringify(a) === JSON.stringify(e)) pass++;
  else { fail++; console.log('  FAIL ' + label + '\n     got ' + JSON.stringify(a) + '\n     exp ' + JSON.stringify(e)); }
};

// ---- 1. 1.8 尺 D 管（标记为 [假名, 甲数, 是否半音位]）—— 逐音比对 SKILL.md 第四步对照表
const D = 62;
[
  [62, 'ロ', 0, false], [64, 'ツ', 0, true],  [65, 'ツ', 0, false], [66, 'レ', 0, true],
  [67, 'レ', 0, false], [68, 'チ', 0, true],  [69, 'チ', 0, false], [71, 'リ', 0, true],
  [72, 'リ', 0, false], [74, 'ロ', 1, false], [76, 'ツ', 1, true],  [77, 'ツ', 1, false],
  [79, 'レ', 1, false], [81, 'チ', 1, false], [83, 'ヒ', 0, true],  [84, 'ヒ', 0, false]
].forEach(([midi, k, sup, half]) => {
  const r = ctx.kanaFor(midi, D);
  eq([r.base, r.sup, r.half, r.high], [k, sup, half, false], '1.8尺 ' + ctx.midiToName(midi));
});

// 未被定义的三个音级：D♯4 / A♯4(B♭) / C♯5 —— 禁止自行发明写法
[63, 70, 73].forEach(m => eq(ctx.kanaFor(m, D).undef, true, ctx.midiToName(m) + ' 应判为无既定写法'));

// 越界：低于筒音 / 高于 ヒ（= 筒音 + 22）
eq(!!ctx.kanaFor(60, D).low, true, 'C4 低于筒音');
eq(!!ctx.kanaFor(84, D).high, false, 'C6 = ヒ 仍在音域内');
eq(!!ctx.kanaFor(86, D).high, true, 'D6 高于常用音域');

// ---- 2. 五支管：五声骨架（半音数 0/3/5/7/10）必须全落基础指法
const pent = ['ロ', 'ツ', 'レ', 'チ', 'リ'];
const five = { 65: [65, 68, 70, 72, 75], 64: [64, 67, 69, 71, 74],
               60: [60, 63, 65, 67, 70], 58: [58, 61, 63, 65, 68] };
Object.keys(five).forEach(root => five[root].forEach((midi, d) => {
  const r = ctx.kanaFor(midi, Number(root));
  eq([r.base, r.half, r.high], [pent[d], false, false],
     '筒音 ' + ctx.midiToName(Number(root)) + ' 五声第' + (d + 1) + '音');
}));

// ---- 3. 谱面写法
eq(ctx.kanaHTML(64, D).html, '<s>ツ</s>', 'ツ半 → 红色删除线');
eq(ctx.kanaHTML(74, D).html, 'ロ<sup>甲</sup>', 'ロ甲 → 小号甲上标');
eq(ctx.kanaHTML(76, D).html, '<s>ツ</s><sup>甲</sup>', 'ツ半甲（删除线贯穿，甲标保留）');
eq(ctx.kanaHTML(83, D).html, '<s>ヒ</s>', 'リ 甲音降半音 → ヒ半');
eq(ctx.kanaHTML(84, D).html, 'ヒ', 'リ 的甲音写作 ヒ（禁写「リ甲」）');
eq(ctx.kanaHTML(70, D).html, '<i>?</i>', '无既定写法 → ?');
eq(ctx.kanaHTML(60, D).html, '<i>↓</i>', '低于筒音 → ↓');

// ---- 4. 假名集合封闭：扫描一遍，只允许 ロ ツ レ チ リ ヒ
const allowed = new Set(['ロ', 'ツ', 'レ', 'チ', 'リ', 'ヒ']);
const bad = [];
for (let m = 45; m <= 100; m++) {
  const r = ctx.kanaFor(m, D);
  if (r.low || r.undef) continue;
  if (!allowed.has(r.base)) bad.push([m, r.base]);
  if (r.base === 'リ' && r.sup > 0) bad.push([m, 'リ甲 写法泄漏']);
}
eq(bad, [], '假名只含 ロツレチリヒ，且无「リ甲」泄漏（都山流 ハ 不得出现）');

// ---- 5. 导出数据的字段与计数
ctx.state.notes = [
  { midi: 62, dur: .5, cents: 2, conf: .9 }, { midi: 64, dur: .25, cents: -3, conf: .8 },
  { midi: 69, dur: .25, cents: 1, conf: .85 }, { midi: 72, dur: .5, cents: 0, conf: .95 },
  { midi: 84, dur: .5, cents: 4, conf: .9 }, { midi: 70, dur: .2, cents: -2, conf: .7 },
  { midi: 60, dur: .2, cents: -5, conf: .6 }, { midi: 86, dur: .2, cents: 3, conf: .8 }
];
ctx.state.rootPc = 0; ctx.state.base = 60; ctx.state.tubeIdx = 2; ctx.state.tubeRoot = 62;
const ex = ctx.exportData();
eq(ex.tool, '听音记谱器', '导出 tool 字段');
eq([ex.tube.rootName, ex.tube.reading], ['D4', '2'], '导出筒音与读法（1=C → 作 2）');
eq(ex.noteCount, 8, '导出音数');
eq(ex.flags, { halfCount: 1, undefCount: 1, belowCount: 1, aboveCount: 1 }, '导出计数');
eq(ex.notes.map(n => n.kana), ['ロ', 'ツ', 'チ', 'リ', 'ヒ', null, null, 'ロ甲甲'], '逐音假名');
eq([ex.notes[1].half, ex.notes[7].high], [true, true], '半音/越界标记随音携带');
eq(ex.notes[3].deg, '1', '简谱度数（1=C 下 D4 = 1）');

// ---- 6. 换管长：假名随管长变，简谱不变
eq([ctx.kanaText(65, 65), ctx.kanaText(72, 65)], ['ロ', 'チ'], '1.5尺 F4=ロ、C5=チ');
ctx.state.tubeIdx = 0; ctx.state.tubeRoot = 65;
eq(ctx.exportData().tube.size, '1.5 尺', '导出跟随所选管长');
ctx.state.tubeIdx = 2; ctx.state.tubeRoot = 62;

// ---- 7. 文本导出含假名序列
const txt = ctx.seqText();
eq(txt.includes('尺八假名序列'), true, '文本含假名序列段');
eq(txt.includes('ロ ツ(半) チ リ ヒ ? ↓ ロ甲甲(高)'), true, '文本假名序列内容正确');

console.log('\n通过 ' + pass + ' 项，失败 ' + fail + ' 项');
process.exit(fail ? 1 : 0);
