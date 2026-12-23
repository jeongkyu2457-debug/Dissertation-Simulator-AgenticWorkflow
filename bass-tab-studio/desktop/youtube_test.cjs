// Opens Google's own API demo video in the installed app. Reports only: YouTube may refuse data-centre machines.
const { chromium } = require(process.env.PW || "playwright");
(async () => {
  const browser = await chromium.launch({ channel: process.env.PW ? "msedge" : undefined, args: ["--autoplay-policy=no-user-gesture-required"] });
  const page = await browser.newPage({ viewport: { width: 1200, height: 1000 } });
  page.on("pageerror", (e) => console.log("page error:", e.message));
  await page.goto("http://127.0.0.1:47821/");
  await page.waitForSelector("#ytrow:not([hidden])");
  await page.fill("#yt", "https://www.youtube.com/watch?v=M7lc1UVf-VE");
  await page.click("#ytgo");
  await page.waitForFunction(() => !/여는 중/.test(document.getElementById("msg").textContent), null, { timeout: 40000 });
  console.log("youtube open:", await page.textContent("#msg"));
  const state = () => page.evaluate(() => { const m = BTS.media(); return { title: BTS.state().P.title, duration: m?.duration, playerState: m?.state, video: m?.currentTime, tab: BTS.state().pos }; });
  await page.click("#play");
  await page.waitForTimeout(8000);
  const a = await state();
  await page.waitForTimeout(3000);
  const b = await state();
  console.log("youtube playing:", JSON.stringify(a), JSON.stringify(b));
  await page.screenshot({ path: "youtube.png" });
  await browser.close();
  if (!(b.playerState === 1 && b.tab > a.tab + 2 && Math.abs(b.tab - b.video) < 0.15)) throw new Error("video did not play in sync");
  console.log("youtube in sync");
})().catch((e) => { console.log("youtube FAILED:", e.message); process.exit(1); });
