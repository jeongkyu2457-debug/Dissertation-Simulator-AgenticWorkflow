// Opens Google's own API demo video in the installed app. Reports only: YouTube may refuse data-centre machines.
const { chromium } = require(process.env.PW || "playwright");
(async () => {
  const browser = await chromium.launch({ channel: process.env.PW ? "msedge" : undefined, args: ["--autoplay-policy=no-user-gesture-required"] });
  const page = await browser.newPage({ viewport: { width: 1200, height: 1000 } });
  page.on("pageerror", (e) => console.log("page error:", e.message));
  await page.exposeFunction("report", (t) => console.log("youtube event:", t));
  await page.addInitScript(() => { if (top !== self) return; addEventListener("message", (e) => { if (/youtube/.test(e.origin) && /onError|onStateChange/.test(e.data)) report(String(e.data).slice(0, 200)); }); });
  page.on("request", (q) => { if (/youtube\.com\/embed/.test(q.url())) q.allHeaders().then((h) => console.log("youtube embed referer:", h.referer)); });
  const inside = async (when) => { for (const f of page.frames()) if (/youtube\.com\/embed/.test(f.url())) console.log(`youtube player text ${when}:`, (await f.evaluate(() => document.body.innerText).catch((e) => e.message)).replace(/\s+/g, " ").slice(0, 400)); };
  await page.goto("http://127.0.0.1:47821/");
  await page.waitForSelector("#ytrow:not([hidden])");
  await page.fill("#yt", "https://www.youtube.com/watch?v=M7lc1UVf-VE");
  await page.click("#ytgo");
  await page.waitForFunction(() => !/여는 중/.test(document.getElementById("msg").textContent), null, { timeout: 40000 });
  console.log("youtube open:", await page.textContent("#msg"));
  await inside("before play");
  const state = () => page.evaluate(() => { const m = BTS.media(); return { title: BTS.state().P.title, duration: m?.duration, playerState: m?.state, video: m?.currentTime, tab: BTS.state().pos }; });
  await page.click("#play");
  for (const ms of [500, 1000, 1500]) { await page.waitForTimeout(ms); await inside(`+${ms}`); }
  await page.waitForTimeout(5000);
  await inside("after wait");
  console.log("youtube message:", await page.textContent("#msg"));
  const a = await state();
  await page.waitForTimeout(3000);
  const b = await state();
  console.log("youtube playing:", JSON.stringify(a), JSON.stringify(b));
  await page.screenshot({ path: "youtube.png" });
  // Control: the same video on a bare page with no app code. If this is refused too, the machine is the cause.
  const control = await browser.newPage();
  await control.route("https://example.com/", (r) => r.fulfill({ contentType: "text/html", body: '<iframe width="640" height="360" allow="autoplay" src="https://www.youtube.com/embed/M7lc1UVf-VE?autoplay=1"></iframe>' }));
  await control.goto("https://example.com/");
  await control.waitForTimeout(8000);
  const frame = control.frames().find((f) => /youtube\.com\/embed/.test(f.url()));
  console.log("youtube control:", await frame.evaluate(() => { const v = document.querySelector("video"); return JSON.stringify({ time: v && v.currentTime, text: document.body.innerText.replace(/\s+/g, " ").slice(0, 300) }); }));
  await browser.close();
  if (!(b.playerState === 1 && b.tab > a.tab + 2 && Math.abs(b.tab - b.video) < 0.15)) throw new Error("video did not play in sync");
  console.log("youtube in sync");
})().catch((e) => { console.log("youtube FAILED:", e.message); process.exit(1); });
