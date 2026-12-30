/* 浏览器回归：多词书弹框 / 切换 / 记忆 / 例句 / 频次与提示 / 词义辨析补充 / 三态对照与三态互测 / 核心词笔记 / 组件一致性 / 移动端（六词书）。
   依赖：本机 Chrome；先 `npm run build`，再启动 `python -m http.server 8773 --directory out`。
   用法：node scripts/check_books_ui.mjs  —— 截图输出到 shots/book-picker/（已被 .gitignore 忽略） */
import { spawn, execSync } from "node:child_process";
import { writeFileSync, mkdirSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const CHROME = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";
/* 调试端口按时间戳动态分配：上一轮的 Chrome 子进程可能还在收尾、短暂占着端口，
   固定端口会撞车并连到旧实例（带着上一轮 localStorage），表现为大面积假失败。 */
const PORT = 9300 + (Date.now() % 600);
const BASE = "http://127.0.0.1:8773/";
const OUT = "shots/book-picker";
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

mkdirSync(OUT, { recursive: true });
const profile = join(tmpdir(), "book-picker-" + Date.now());
const chrome = spawn(CHROME, [
  "--headless=new", `--remote-debugging-port=${PORT}`, "--disable-gpu", "--hide-scrollbars",
  "--no-first-run", "--no-default-browser-check", `--user-data-dir=${profile}`, "about:blank",
], { stdio: "ignore" });

/* 退出前删掉自己的 profile 目录；profile 名字带 book-picker- 前缀，
   cleanupStale 只按这个前缀回收，不会碰用户自己的浏览器数据 */
function cleanupProfile() {
  try { rmSync(profile, { recursive: true, force: true }); } catch {}
}
process.on("exit", cleanupProfile);

async function target() {
  for (let i = 0; i < 90; i++) {
    try {
      const list = await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json();
      const p = list.find((t) => t.type === "page");
      if (p) return p;
    } catch {}
    await sleep(200);
  }
  throw new Error("no devtools");
}

function connect(url) {
  return new Promise((resolve, reject) => {
    const ws = new WebSocket(url);
    let id = 0;
    const pend = new Map();
    ws.addEventListener("message", (e) => {
      const m = JSON.parse(e.data);
      if (m.id && pend.has(m.id)) { pend.get(m.id)(m); pend.delete(m.id); }
    });
    ws.addEventListener("error", reject);
    ws.addEventListener("open", () => resolve((method, params = {}) => new Promise((res) => {
      const i = ++id; pend.set(i, res);
      ws.send(JSON.stringify({ id: i, method, params }));
    })));
  });
}

const send = await connect((await target()).webSocketDebuggerUrl);
await send("Page.enable");
await send("Runtime.enable");
await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 900, deviceScaleFactor: 1, mobile: false });
await send("Page.addScriptToEvaluateOnNewDocument", {
  source: `window.__errors=[];addEventListener('error',e=>window.__errors.push(String(e.message)));addEventListener('unhandledrejection',e=>window.__errors.push(String(e.reason)));`,
});

const ev = async (expression) => {
  const r = await send("Runtime.evaluate", { expression, returnByValue: true, awaitPromise: true });
  if (r.result?.exceptionDetails) return "ERR:" + JSON.stringify(r.result.exceptionDetails);
  return r.result?.result?.value;
};
const shot = async (name) => {
  const res = await send("Page.captureScreenshot", { format: "png" });
  writeFileSync(join(OUT, name), Buffer.from(res.result.data, "base64"));
};
const results = [];
const check = (label, ok, detail = "") => {
  results.push({ label, ok: !!ok, detail });
  console.log(`${ok ? "✓" : "✗"} ${label}${detail ? " — " + detail : ""}`);
};
const waitFor = async (expr, timeout = 8000) => {
  for (let i = 0; i < timeout / 200; i++) {
    if (await ev(expr)) return true;
    await sleep(200);
  }
  return false;
};
const go = async (page) => {
  await ev(`document.querySelector('[data-page="${page}"]').click()`);
  await sleep(500);
};
const stored = () => ev(`JSON.parse(localStorage.getItem("wordsInBloomData") || "{}")`);

/* ---- 1. 首访：强制选书弹框（六本书，3500 已下架） ---- */
await send("Page.navigate", { url: BASE });
await waitFor(`!!document.querySelector(".book-picker-modal.show")`);
await sleep(400);
check("首访自动弹出选书弹框", await ev(`!!document.querySelector(".book-picker-modal.show")`));
check("弹框列出六本词书", (await ev(`document.querySelectorAll(".book-card").length`)) === 6);
check("弹框不再出现 3500 词书", await ev(`![...document.querySelectorAll(".book-card")].some(c => c.textContent.includes("3500"))`));
check("标题为「选择今天要读的词书」", (await ev(`document.getElementById("bookPickerTitle")?.textContent`)) === "选择今天要读的词书");
check("首访不可关闭（无返回按钮）", await ev(`!document.querySelector(".book-picker-foot")`));
check("弹框显示词数与进度条", await ev(`document.querySelectorAll(".book-card .path-bar").length === 6`));
check("书卡片沿用文本块玻璃样式", await ev(`document.querySelectorAll(".book-card.journal-card").length === 6`));
check("书卡片无突兀纯色左边框", await ev(`(() => { const s = getComputedStyle(document.querySelector(".book-card")); return s.borderLeftWidth === s.borderTopWidth && s.borderLeftColor === s.borderTopColor; })()`));
check("CTA 按钮为纯色（无渐变）", await ev(`!getComputedStyle(document.querySelector(".book-card-cta")).backgroundImage.includes("gradient")`));
check("顶栏导航标签保持单行", await ev(`[...document.querySelectorAll("#topNav em")].every(e => e.getClientRects().length === 1)`));
check("顶栏内容未横向溢出", await ev(`(() => { const t = document.querySelector(".topbar"); return t.scrollWidth <= t.clientWidth + 2; })()`));
check("选书弹框首屏无需滚动即可看完六本", await ev(`(() => { const d = document.querySelector(".book-picker"); const cards = [...document.querySelectorAll(".book-card")]; return d && cards.every(c => c.getBoundingClientRect().bottom <= d.getBoundingClientRect().bottom + 1); })()`));
await shot("01-first-visit.png");

/* Esc 不应关闭首访弹框 */
await send("Input.dispatchKeyEvent", { type: "keyDown", key: "Escape", code: "Escape", windowsVirtualKeyCode: 27 });
await send("Input.dispatchKeyEvent", { type: "keyUp", key: "Escape", code: "Escape", windowsVirtualKeyCode: 27 });
await sleep(300);
check("Esc 无法关闭首访弹框", await ev(`!!document.querySelector(".book-picker-modal.show")`));

/* 首帧持久化不应写出错误形状 */
const s0 = await stored();
check("首访存储 activeBookId 为 null", s0?.activeBookId === null, JSON.stringify(s0?.activeBookId));

/* ---- 2. 选择词组书（第 1 本） ---- */
await ev(`document.querySelectorAll(".book-card")[0].click()`);
await waitFor(`document.querySelector(".sync-status")?.textContent.includes("真题词组")`, 12000);
await sleep(500);
check("选书后弹框关闭", await ev(`!document.querySelector(".book-picker-modal.show")`));
check("顶栏显示当前词书", (await ev(`document.querySelector(".book-switch-name")?.textContent`)) === "真题词组");
const s1 = await stored();
check("localStorage 记住所选词书", s1?.activeBookId === "phrases-764", String(s1?.activeBookId));
check("分桶存储形状正确", s1?.v === 3 && typeof s1?.books === "object" && !("words" in s1));
await shot("02-phrases-home.png");

/* ---- 3. 词组书内容适配 ---- */
await go("library");
const count = await ev(`document.querySelector(".count")?.textContent`);
check("词典库显示 39 页词集 / 764 条", count?.includes("39") && count?.includes("764"), count);
check("分类筛选改为「全部分类」", await ev(`document.querySelector('select[aria-label="按分类筛选"] option')?.textContent === "全部分类"`));
check("分类项含标签派生值", await ev(`[...document.querySelectorAll('select[aria-label="按分类筛选"] option')].some(o => o.textContent === "固定用法")`));
check("释义无残留 <br> 字面量", await ev(`![...document.querySelectorAll(".word-card .meaning, .study-meaning")].some(e => e.textContent.includes("<br>"))`));

await go("study");
const exampleEn = await ev(`document.querySelector(".study-card .example-en")?.textContent`);
const exampleZh = await ev(`document.querySelector(".study-card .example-zh")?.textContent`);
check("沉浸学习卡展示英文例句", !!exampleEn, exampleEn);
check("沉浸学习卡展示中文译文", !!exampleZh, exampleZh);
check("词组书无音标时不显示音标", await ev(`!document.querySelector(".study-card .phonetic")`));
await shot("03-phrases-study.png");
const s2 = await stored();
check("学习行为写入词组书桶", Object.keys(s2?.books?.["phrases-764"]?.words || {}).length > 0);

await go("flash");
await ev(`document.querySelector(".flip-card")?.click()`);
await sleep(400);
check("记忆卡片背面展示例句", await ev(`!!document.querySelector(".face.back .example-block.compact")`));
await shot("04-phrases-flash.png");

await go("quiz");
const hint = await ev(`document.querySelector(".quiz-setup .hint")?.textContent`);
check("词组书测验不出拼写题", hint?.includes("不出拼写题"), hint?.slice(0, 60));
await ev(`document.querySelector(".quiz-setup .pill.primary")?.click()`);
await sleep(500);
check("题目确实没有拼写填空", await ev(`!document.body.textContent.includes("拼写填空")`));

await go("home");
check("首页隐藏「长期学习路径」模块", await ev(`![...document.querySelectorAll(".journal-card h3")].some(h => h.textContent.includes("长期学习路径"))`));

/* ---- 4. 刷新后记住词书 ---- */
await send("Page.reload", { ignoreCache: true });
await waitFor(`document.querySelector(".sync-status")?.textContent.includes("真题词组")`, 12000);
await sleep(400);
check("刷新后不再弹选书框", await ev(`!document.querySelector(".book-picker-modal")`));
check("刷新后仍在同一本词书", (await ev(`document.querySelector(".book-switch-name")?.textContent`)) === "真题词组");

/* ---- 5. 顶栏切换 + 进度隔离：切到 4449 词书 ---- */
await ev(`document.querySelector(".book-switch-btn").click()`);
await sleep(400);
check("顶栏可重开切换弹框", await ev(`!!document.querySelector(".book-picker-modal.show")`));
check("切换弹框有返回按钮", await ev(`!!document.querySelector(".book-picker-foot")`));
check("当前词书标「正在使用」", await ev(`document.querySelectorAll(".book-card")[0]?.classList.contains("active") && !!document.querySelectorAll(".book-card")[0].querySelector(".book-current")`));
check("进度条显示已学数量", await ev(`/已学 [1-9]/.test(document.querySelectorAll(".book-card")[0]?.textContent || "")`));
await shot("05-switch-dialog.png");

await ev(`document.querySelectorAll(".book-card")[1].click()`);
await waitFor(`document.querySelector(".sync-status")?.textContent.includes("4449 词")`, 12000);
await sleep(500);
check("切换到 4449 词书", (await ev(`document.querySelector(".book-switch-name")?.textContent`)) === "4449 词");
const s3 = await stored();
check("localStorage 记住 4449 词书", s3?.activeBookId === "words-4449", String(s3?.activeBookId));
check("切书软重启回首页", await ev(`document.body.dataset.page === "home"`));
check("词组书进度仍独立保留", Object.keys(s3?.books?.["phrases-764"]?.words || {}).length > 0);
check("4449 词书隐藏「长期学习路径」模块", await ev(`![...document.querySelectorAll(".journal-card h3")].some(h => h.textContent.includes("长期学习路径"))`));

await go("library");
const count4449 = await ev(`document.querySelector(".count")?.textContent`);
check("词典库显示 23 组词集 / 4449 条", count4449?.includes("23 组") && count4449?.includes("4449"), count4449?.trim());
check("4449 词书分类标签为「全部词性」", await ev(`document.querySelector('select[aria-label="按分类筛选"] option')?.textContent === "全部词性"`));
check("分类项含词性派生值", await ev(`[...document.querySelectorAll('select[aria-label="按分类筛选"] option')].some(o => o.textContent === "名词")`));
check("释义无残留兼容字符", await ev(`![...document.querySelectorAll(".word-card .meaning")].some(e => /[\\u2E80-\\u2FFF]/.test(e.textContent))`));
check("释义无残留 <br> 字面量", await ev(`![...document.querySelectorAll(".word-card .meaning")].some(e => e.textContent.includes("<br>"))`));
check("4449 词书词卡不显示真题频次", await ev(`!document.querySelector(".word-card .badges")?.textContent.includes("真题")`));
await shot("05b-4449-library.png");

await go("study");
check("沉浸学习卡有多条释义（分号合并）", await ev(`!!document.querySelector(".study-card .study-meaning")?.textContent.includes("；")`));
check("4449 词书无音标时不显示音标", await ev(`!document.querySelector(".study-card .phonetic")`));
check("4449 词书无例句时不显示例句区", await ev(`!document.querySelector(".study-card .example-en")`));
await shot("05c-4449-study.png");
const s6 = await stored();
check("学习行为写入 4449 词书桶", Object.keys(s6?.books?.["words-4449"]?.words || {}).length > 0);

await go("flash");
await ev(`document.querySelector(".flip-card")?.click()`);
await sleep(400);
check("记忆卡背面无例句区", await ev(`!document.querySelector(".face.back .example-block.compact")`));

await go("quiz");
const hint4449 = await ev(`document.querySelector(".quiz-setup .hint")?.textContent`);
check("4449 词书恢复拼写题", hint4449?.includes("拼写混合"), hint4449?.slice(0, 60));

/* ---- 5.6 第三本词书：真题单词频率统计（6649 词 / 4 档 57 组） ---- */
await ev(`document.querySelector(".book-switch-btn").click()`);
await sleep(400);
check("切换弹框列出第三本书", await ev(`document.querySelectorAll(".book-card")[2]?.textContent.includes("真题单词频率统计")`));
const card3Text = await ev(`document.querySelectorAll(".book-card")[2]?.textContent`);
check("第三本书卡显示 6665 条 / 58 个词集", card3Text?.includes("6665 条") && card3Text?.includes("58 个词集"), card3Text?.replace(/\s+/g, " ").slice(0, 120));
await ev(`document.querySelectorAll(".book-card")[2].click()`);
await waitFor(`document.querySelector(".sync-status")?.textContent.includes("真题词频")`, 12000);
await sleep(500);
check("切换到真题词频书", (await ev(`document.querySelector(".book-switch-name")?.textContent`)) === "真题词频");
const s7 = await stored();
check("localStorage 记住真题词频书", s7?.activeBookId === "words-freq", String(s7?.activeBookId));
check("切书软重启回首页（词频书）", await ev(`document.body.dataset.page === "home"`));
const pathSections = await ev(`JSON.stringify([...document.querySelectorAll(".path-item span")].map(e => e.textContent))`);
check("词频单词书显示五档学习路径（四档 + 词义辨析补充）", pathSections === JSON.stringify(["高频词", "中频词", "低频词", "超纲词", "词义辨析补充"]), pathSections);
check("首页主按钮从推荐词集开始", (await ev(`document.querySelector(".home-actions .pill.primary")?.textContent`)) === "从推荐词集开始");
check("首页推荐词集为高频第一组", (await ev(`document.querySelector(".latest-title")?.textContent`)) === "高频词 · 第 1–120 词");
await shot("05d-words-freq-home.png");

await go("library");
const countWF = await ev(`document.querySelector(".count")?.textContent`);
check("词典库显示 58 组词集 / 6665 条", countWF?.includes("58 组词集") && countWF?.includes("6665"), countWF?.trim());
check("词频单词书词集下拉含词义辨析补充组", await ev(`[...document.querySelectorAll('select[aria-label="按词集筛选"] option')].some(o => o.textContent.includes("词义辨析补充 · 第 6650–6665 词"))`));
check("词频单词书首词为 people", (await ev(`document.querySelector(".word-card h3")?.textContent`)) === "people");
const wfBadges = await ev(`document.querySelector(".word-card .badges")?.textContent`);
check("单词词频卡展示真题频次", wfBadges?.includes("真题 2851 次"), wfBadges?.replace(/\s+/g, " "));
check("单词词频卡展示高频词集徽章", wfBadges?.includes("高频词 · 第 1–120 词"), wfBadges?.replace(/\s+/g, " "));
check("词频单词书释义无换行残留", await ev(`![...document.querySelectorAll(".word-card .meaning")].some(e => e.textContent.includes("\\n"))`));
await shot("05e-words-freq-library.png");

await go("study");
check("沉浸学习从高频第一词开始", (await ev(`document.querySelector(".study-card .study-word")?.textContent`)) === "people");
const wfStudyBadges = await ev(`document.querySelector(".study-card .badges")?.textContent`);
check("沉浸学习卡展示真题频次", wfStudyBadges?.includes("真题 2851 次"), wfStudyBadges?.replace(/\s+/g, " "));
check("词频单词书无音标/例句/提示区", await ev(`!document.querySelector(".study-card .phonetic") && !document.querySelector(".study-card .example-block")`));
await shot("05f-words-freq-study.png");
const s7b = await stored();
check("学习行为写入真题词频书桶", Object.keys(s7b?.books?.["words-freq"]?.words || {}).length > 0);

await go("flash");
check("单词记忆卡正面展示真题频次", await ev(`document.querySelector(".flip-card .face.front .badges")?.textContent.includes("真题 2851 次")`));
await ev(`document.querySelector(".flip-card")?.click()`);
await sleep(400);
check("单词记忆卡背面无提示块", await ev(`!document.querySelector(".face.back .hint-block")`));

await go("quiz");
const hintWF = await ev(`document.querySelector(".quiz-setup .hint")?.textContent`);
check("词频单词书支持拼写题", hintWF?.includes("拼写混合"), hintWF?.slice(0, 60));

/* ---- 5.7 第四本词书：真题短语频率统计（463 条 + 形近易混补充 26 条 = 489 条） ---- */
await ev(`document.querySelector(".book-switch-btn").click()`);
await sleep(400);
check("切换弹框列出第四本书", await ev(`document.querySelectorAll(".book-card")[3]?.textContent.includes("真题短语频率统计")`));
const card4Text = await ev(`document.querySelectorAll(".book-card")[3]?.textContent`);
check("第四本书卡显示 524 条 / 15 个词集", card4Text?.includes("524 条") && card4Text?.includes("15 个词集"), card4Text?.replace(/\s+/g, " ").slice(0, 130));
await ev(`document.querySelectorAll(".book-card")[3].click()`);
await waitFor(`document.querySelector(".sync-status")?.textContent.includes("短语词频")`, 12000);
await sleep(500);
check("切换到短语词频书", (await ev(`document.querySelector(".book-switch-name")?.textContent`)) === "短语词频");
const s8 = await stored();
check("localStorage 记住短语词频书", s8?.activeBookId === "phrases-freq", String(s8?.activeBookId));
check("切书后词频单词书进度仍独立保留", Object.keys(s8?.books?.["words-freq"]?.words || {}).length > 0);
check("短语词频首页推荐第一组", (await ev(`document.querySelector(".latest-title")?.textContent`)) === "动词短语 · 第 1–40 条");

await go("library");
const countPF = await ev(`document.querySelector(".count")?.textContent`);
check("词典库显示 15 组词集 / 524 条", countPF?.includes("15 组词集") && countPF?.includes("524"), countPF?.trim());
check("短语词频分类标签为「全部分类」", await ev(`document.querySelector('select[aria-label="按分类筛选"] option')?.textContent === "全部分类"`));
check("短语词频分类含动词短语与形近易混", await ev(`(() => { const opts = [...document.querySelectorAll('select[aria-label="按分类筛选"] option')].map(o => o.textContent); return opts.includes("动词短语") && opts.includes("形近易混短语"); })()`));
check("短语词频分类含词义辨析补充", await ev(`[...document.querySelectorAll('select[aria-label="按分类筛选"] option')].some(o => o.textContent === "词义辨析补充")`));
check("短语词频词集下拉含词义辨析补充组", await ev(`[...document.querySelectorAll('select[aria-label="按词集筛选"] option')].some(o => o.textContent.includes("词义辨析补充 · 第 490–524 条"))`));
check("短语词频首条为 come to", (await ev(`document.querySelector(".word-card h3")?.textContent`)) === "come to");
const pfBadges = await ev(`document.querySelector(".word-card .badges")?.textContent`);
check("短语词频卡展示真题频次", pfBadges?.includes("真题 203 次"), pfBadges?.replace(/\s+/g, " "));
await ev(`(() => { const s = document.querySelector('select[aria-label="按分类筛选"]'); const setter = Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, "value").set; setter.call(s, "形近易混短语"); s.dispatchEvent(new Event("change", { bubbles: true })); })()`);
await sleep(350);
const extraCount = await ev(`document.querySelector(".count")?.textContent`);
check("形近易混补充筛选到 26 条", extraCount?.includes("筛选到 26 个单词"), extraCount?.trim());
await ev(`document.querySelector(".filters .pill").click()`);
await sleep(350);
check("清除筛选后回到全部 524 条", (await ev(`document.querySelector(".count")?.textContent`))?.includes("筛选到 524 个单词"));
await shot("05g-phrases-freq-library.png");

await go("study");
check("沉浸学习从动词第一词开始", (await ev(`document.querySelector(".study-card .study-word")?.textContent`)) === "come to");
const pfStudyBadges = await ev(`document.querySelector(".study-card .badges")?.textContent`);
check("沉浸学习卡展示短语频次", pfStudyBadges?.includes("真题 203 次"), pfStudyBadges?.replace(/\s+/g, " "));
const pfHint = await ev(`document.querySelector(".study-card .hint-block")?.textContent`);
check("沉浸学习卡展示用法提示", pfHint?.includes("提示：come to oneself 苏醒"), pfHint);
check("短语词频卡无例句区（仅提示块）", await ev(`!document.querySelector(".study-card .example-en")`));
await shot("05h-phrases-freq-study.png");
const s8b = await stored();
check("学习行为写入短语词频书桶", Object.keys(s8b?.books?.["phrases-freq"]?.words || {}).length > 0);

await go("flash");
check("短语记忆卡正面展示真题频次", await ev(`document.querySelector(".flip-card .face.front .badges")?.textContent.includes("真题 203 次")`));
await ev(`document.querySelector(".flip-card")?.click()`);
await sleep(400);
const pfBackHint = await ev(`document.querySelector(".face.back .hint-block")?.textContent`);
check("记忆卡背面展示用法提示", pfBackHint?.includes("提示：come to oneself 苏醒"), pfBackHint);

await go("quiz");
const hintPF = await ev(`document.querySelector(".quiz-setup .hint")?.textContent`);
check("短语词频书不出拼写题", hintPF?.includes("不出拼写题"), hintPF?.slice(0, 60));

await go("home");
check("短语词频书隐藏「长期学习路径」模块", await ev(`![...document.querySelectorAll(".journal-card h3")].some(h => h.textContent.includes("长期学习路径"))`));

/* ---- 5.8 第五本词书：不规则动词表（72 词 / 4 种变化型 / 三态对照 + 三态互测） ---- */
await ev(`document.querySelector(".book-switch-btn").click()`);
await sleep(400);
check("切换弹框列出第五本书", await ev(`document.querySelectorAll(".book-card")[4]?.textContent.includes("不规则动词表")`));
const card5Text = await ev(`document.querySelectorAll(".book-card")[4]?.textContent`);
check("第五本书卡显示 72 条 / 4 个词集", card5Text?.includes("72 条") && card5Text?.includes("4 个词集"), card5Text?.replace(/\s+/g, " ").slice(0, 130));
await ev(`document.querySelectorAll(".book-card")[4].click()`);
await waitFor(`document.querySelector(".sync-status")?.textContent.includes("不规则动词")`, 12000);
await sleep(500);
check("切换到不规则动词书", (await ev(`document.querySelector(".book-switch-name")?.textContent`)) === "不规则动词");
const s9 = await stored();
check("localStorage 记住不规则动词书", s9?.activeBookId === "verbs-irregular", String(s9?.activeBookId));
check("切书后短语词频书进度仍独立保留", Object.keys(s9?.books?.["phrases-freq"]?.words || {}).length > 0);

await go("library");
const countVI = await ev(`document.querySelector(".count")?.textContent`);
check("词典库显示 4 组词集 / 72 条", countVI?.includes("4 组词集") && countVI?.includes("72"), countVI?.trim());
check("不规则动词书分类标签为「全部变化型」", await ev(`document.querySelector('select[aria-label="按分类筛选"] option')?.textContent === "全部变化型"`));
check("不规则动词分类含 AAA / ABB / ABC / ABA 四型", await ev(`(() => { const opts = [...document.querySelectorAll('select[aria-label="按分类筛选"] option')].map(o => o.textContent); return ["AAA","ABB","ABC","ABA"].every(t => opts.includes(t)); })()`));
check("不规则动词首条为 cut", (await ev(`document.querySelector(".word-card h3")?.textContent`)) === "cut");
check("词卡展示三态对照面板", await ev(`document.querySelectorAll(".word-card .verb-forms").length > 0`));
const vfValues = await ev(`JSON.stringify([...document.querySelectorAll(".word-card")[0].querySelectorAll(".verb-form-value")].map(e => e.textContent))`);
check("三态面板列出原形/过去式/过去分词", vfValues === JSON.stringify(["cut", "cut", "cut"]), vfValues);
const vfLabels = await ev(`JSON.stringify([...document.querySelectorAll(".word-card")[0].querySelectorAll(".verb-form-head .badge")].map(e => e.textContent))`);
check("三态面板标注形态名称", vfLabels.includes("原形") && vfLabels.includes("过去式") && vfLabels.includes("过去分词"), vfLabels);
const vfAll = await ev(`JSON.stringify([...document.querySelectorAll(".word-card")].every(c => c.querySelectorAll(".verb-form-value").length === 3))`);
check("每个词卡都有三格形态", vfAll === "true", vfAll);
await shot("05i-verbs-library.png");

await go("study");
check("沉浸学习卡展示三态对照面板", await ev(`!!document.querySelector(".study-card .verb-forms")`));
const svf = await ev(`JSON.stringify([...document.querySelectorAll(".study-card .verb-form-value")].map(e => e.textContent))`);
check("沉浸学习三态值为原形/过去式/过去分词", svf === JSON.stringify(["cut", "cut", "cut"]), svf);
await shot("05j-verbs-study.png");
const s9b = await stored();
check("学习行为写入不规则动词书桶", Object.keys(s9b?.books?.["verbs-irregular"]?.words || {}).length > 0);

await go("flash");
check("记忆卡背面展示三态对照面板", await ev(`!!document.querySelector(".flip-card .face.back .verb-forms")`));

await go("quiz");
const hintVI = await ev(`document.querySelector(".quiz-setup .hint")?.textContent`);
check("不规则动词书测验说明提到三态互测", hintVI?.includes("三态互测"), hintVI?.slice(0, 80));
await ev(`document.querySelector(".quiz-setup .pill.primary")?.click()`);
await sleep(600);
/* 三态题按配额均衡分配，不保证落在第一题：逐题往后翻，直到找到三态题 */
let verbQ = null;
for (let i = 0; i < 10; i++) {
  const label = await ev(`document.querySelector(".quiz-meta")?.textContent || ""`);
  if (label.includes("看过去式选原形") || label.includes("看过去分词选过去式")) { verbQ = label; break; }
  /* 未答题时「下一题」是 disabled 的：先选一个选项，再翻页 */
  await ev(`document.querySelector(".quiz-card .option:not([disabled])")?.click()`);
  await sleep(250);
  await ev(`document.querySelector(".quiz-actions .pill.primary:not([disabled])")?.click()`);
  await sleep(350);
}
check("整组测验确实出现三态题型", !!verbQ, verbQ || "20 题内未找到三态题");
const vq = await ev(`document.querySelector(".quiz-card")?.textContent || ""`);
check("三态题带形态标签", vq.includes("过去式") || vq.includes("过去分词"), vq.replace(/\s+/g, " ").slice(0, 90));
check("三态题选项为原形单词", await ev(`[...document.querySelectorAll(".quiz-card .option")].every(o => /^[a-z]+$/.test(o.textContent.trim()))`));
await shot("05k-verbs-quiz.png");

await go("home");
check("不规则动词书隐藏「长期学习路径」模块", await ev(`![...document.querySelectorAll(".journal-card h3")].some(h => h.textContent.includes("长期学习路径"))`));

/* ---- 5.9 第六本词书：核心词（878 词 / 2 单元 / 笔记提示） ---- */
await ev(`document.querySelector(".book-switch-btn").click()`);
await sleep(400);
check("切换弹框列出第六本书", await ev(`document.querySelectorAll(".book-card")[5]?.textContent.includes("核心词")`));
const card6Text = await ev(`document.querySelectorAll(".book-card")[5]?.textContent`);
check("第六本书卡显示 878 条 / 2 个词集", card6Text?.includes("878 条") && card6Text?.includes("2 个词集"), card6Text?.replace(/\s+/g, " ").slice(0, 130));
await ev(`document.querySelectorAll(".book-card")[5].click()`);
await waitFor(`document.querySelector(".sync-status")?.textContent.includes("核心词")`, 12000);
await sleep(500);
check("切换到核心词书", (await ev(`document.querySelector(".book-switch-name")?.textContent`)) === "核心词");
const s10 = await stored();
check("localStorage 记住核心词书", s10?.activeBookId === "core-words", String(s10?.activeBookId));
check("切书后不规则动词书进度仍独立保留", Object.keys(s10?.books?.["verbs-irregular"]?.words || {}).length > 0);

await go("library");
const countCW = await ev(`document.querySelector(".count")?.textContent`);
check("词典库显示 2 组词集 / 878 条", countCW?.includes("2 组词集") && countCW?.includes("878"), countCW?.trim());
check("核心词书分类标签为「全部分类」", await ev(`document.querySelector('select[aria-label="按分类筛选"] option')?.textContent === "全部分类"`));
check("核心词书分类含词性派生值", await ev(`[...document.querySelectorAll('select[aria-label="按分类筛选"] option')].some(o => o.textContent === "名词")`));
check("核心词书首条为 people", (await ev(`document.querySelector(".word-card h3")?.textContent`)) === "people");
check("核心词书释义无空缺", await ev(`![...document.querySelectorAll(".word-card .meaning")].some(e => !e.textContent.trim())`));
check("核心词书释义无换行/兼容字符残留", await ev(`![...document.querySelectorAll(".word-card .meaning")].some(e => e.textContent.includes("\\n") || /[\\u2E80-\\u2FFF]/.test(e.textContent))`));
await shot("05l-core-words-library.png");

await go("study");
check("沉浸学习从核心词第一词开始", (await ev(`document.querySelector(".study-card .study-word")?.textContent`)) === "people");
const cwMeaning = await ev(`document.querySelector(".study-card .study-meaning")?.textContent`);
check("沉浸学习卡展示中文释义", !!cwMeaning && cwMeaning.includes("民族"), cwMeaning?.slice(0, 40));
check("核心词书不显示真题频次", await ev(`!document.querySelector(".study-card .badges")?.textContent.includes("真题")`));
const s10b = await stored();
check("学习行为写入核心词书桶", Object.keys(s10b?.books?.["core-words"]?.words || {}).length > 0);

await go("flash");
/* 释义在记忆卡背面（正面只有单词与词性），翻面后断言 */
await ev(`document.querySelector(".flip-card")?.click()`);
await sleep(400);
const cwBackMeaning = await ev(`document.querySelector(".flip-card .face.back .flip-meaning")?.textContent`);
check("核心词记忆卡背面展示中文释义", !!cwBackMeaning && cwBackMeaning.includes("民族"), cwBackMeaning?.slice(0, 40));
/* 笔记提示只挂在带 hint 的词条上（41/878，第一张在 id 8）：逐张后翻直到找到第一张带提示的卡 */
let cwHintFound = false;
for (let i = 0; i < 12 && !cwHintFound; i++) {
  if (!(await ev(`!!document.querySelector(".face.back .hint-block")`))) {
    await ev(`document.querySelector(".flip-card")?.click()`);
    await sleep(250);
  }
  cwHintFound = !!(await ev(`!!document.querySelector(".face.back .hint-block")`));
  if (!cwHintFound) {
    await ev(`document.querySelector(".flash-nav .round-btn:last-child")?.click()`);
    await sleep(300);
  }
}
check("记忆卡背面展示笔记提示", cwHintFound);

await go("quiz");
const hintCW = await ev(`document.querySelector(".quiz-setup .hint")?.textContent`);
check("核心词书恢复拼写题", hintCW?.includes("拼写混合"), hintCW?.slice(0, 60));

await go("home");
check("核心词书隐藏「长期学习路径」模块", await ev(`![...document.querySelectorAll(".journal-card h3")].some(h => h.textContent.includes("长期学习路径"))`));

/* ---- 6. v2 旧进度迁移（3500 已下架，旧进度保留但需重选词书） ---- */
await ev(`localStorage.setItem("wordsInBloomData", ${JSON.stringify(JSON.stringify({
  v: 2,
  words: { 1: { status: "mastered", favorite: true, correctStreak: 2 }, 42: { status: "learning" } },
  dates: ["2026-11-05"],
  lastWordId: 42,
  studyCollectionId: "group-03",
  quizCursor: true,
  pomodoro: { duration: 25, remaining: 1500, running: false, mode: "focus", endsAt: null },
}))})`);
await send("Page.reload", { ignoreCache: true });
await waitFor(`!!document.querySelector(".book-picker-modal.show")`, 12000);
await sleep(400);
const s4 = await stored();
check("v2 旧进度自动迁移为 v3", s4?.v === 3);
check("迁移后旧学习状态未丢（保留在 3500 旧桶）", s4?.books?.["words-3500"]?.words?.["1"]?.status === "mastered" && s4?.books?.["words-3500"]?.words?.["42"]?.status === "learning");
check("迁移后连续天数保留", (s4?.dates || []).includes("2026-11-05"));
check("已下架的 3500 词书自动清空选择", s4?.activeBookId === null, JSON.stringify(s4?.activeBookId));
check("下架后迁移用户回到选书弹框", await ev(`!!document.querySelector(".book-picker-modal.show")`));

/* ---- 7. 暗色 + 移动端 ---- */
await ev(`document.documentElement.dataset.theme = "dark"`);
await sleep(300);
await shot("06-dark-dialog.png");
await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 2, mobile: true });
await sleep(500);
await shot("07-mobile-dialog.png");
check("移动端弹框可见且不溢出", await ev(`(() => { const d = document.querySelector(".book-picker"); if (!d) return false; const r = d.getBoundingClientRect(); return r.width <= innerWidth && r.height <= innerHeight * 0.9; })()`));

const errors = await ev(`JSON.stringify(window.__errors || [])`);
check("无运行时 JS 异常", errors === "[]", String(errors));

console.log(`\n结果：${results.filter((r) => r.ok).length}/${results.length} 通过`);
/* 杀整个进程树：kill() 只结束主进程，渲染器等子进程还会短暂占着调试端口 */
try {
  execSync(`taskkill /PID ${chrome.pid} /T /F`, { stdio: "ignore" });
} catch {
  chrome.kill();
}
await Promise.race([
  new Promise((r) => chrome.once("exit", r)),
  sleep(3000),
]);
await sleep(300);
process.exit(results.every((r) => r.ok) ? 0 : 1);
