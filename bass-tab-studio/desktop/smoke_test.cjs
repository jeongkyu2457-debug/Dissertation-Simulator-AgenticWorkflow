// Drives the installed Windows app in Edge: load audio, separate, transcribe, export.
const { chromium } = require(process.env.PW || "playwright");
const SR = 44100, SECONDS = 8;

function testWav() { // plucked bass line plus hi-hat noise
  const n = SR * SECONDS, b = Buffer.alloc(44 + n * 2);
  b.write("RIFF", 0); b.writeUInt32LE(36 + n * 2, 4); b.write("WAVEfmt ", 8); b.writeUInt32LE(16, 16);
  b.writeUInt16LE(1, 20); b.writeUInt16LE(1, 22); b.writeUInt32LE(SR, 24); b.writeUInt32LE(SR * 2, 28);
  b.writeUInt16LE(2, 32); b.writeUInt16LE(16, 34); b.write("data", 36); b.writeUInt32LE(n * 2, 40);
  const notes = [41, 36, 39, 34];
  for (let i = 0; i < n; i++) {
    const t = i / SR, k = Math.floor(t * 2), u = t - k / 2, f = 440 * 2 ** ((notes[k % 4] - 69) / 12);
    let v = 0;
    for (let h = 1; h < 6; h++) v += Math.sin(2 * Math.PI * f * h * u) / h * Math.exp(-u * h * 1.5);
    v = v * 0.25 * Math.min(1, u * 300) + (Math.random() - 0.5) * 0.15 * Math.exp(-((t * 4) % 1) * 12);
    b.writeInt16LE(Math.round(Math.max(-1, Math.min(1, v)) * 32767), 44 + i * 2);
  }
  return b;
}

(async () => {
  const browser = await chromium.launch({ channel: process.env.PW ? "msedge" : undefined, args: ["--autoplay-policy=no-user-gesture-required"] });
  const page = await (await browser.newContext({ acceptDownloads: true })).newPage();
  page.on("pageerror", (e) => { console.log("page error:", e.message); process.exitCode = 1; });
  const message = () => page.textContent("#msg");
  await page.goto("http://127.0.0.1:47821/");
  await page.waitForSelector("#deskrow:not([hidden])");
  await page.setInputFiles("#media", { name: "test.wav", mimeType: "audio/wav", buffer: testWav() });
  await page.waitForFunction(() => !document.getElementById("split").disabled);
  const t0 = Date.now();
  await page.click("#split");
  await page.waitForFunction(() => /초안을|못했|못하|없습|부족/.test(document.getElementById("msg").textContent), null, { timeout: 180000 });
  console.log(`${await message()} (${((Date.now() - t0) / 1000).toFixed(1)} s for ${SECONDS} s of audio)`);
  if (!/초안을/.test(await message())) throw new Error("separation failed");
  await page.selectOption("#track", "bass");
  await page.click("#exp");
  await page.waitForFunction(() => BTS.state().ready, null, { timeout: 60000 });
  const [download] = await Promise.all([page.waitForEvent("download"), page.click("#exp")]);
  const data = require("fs").readFileSync(await download.path());
  console.log("export:", download.suggestedFilename(), data.length, "bytes, H.264:", data.includes("avc1"));
  if (data.length < 50000) throw new Error("export is too small");
  await browser.close();
})().catch((e) => { console.log("FAILED:", e.message); process.exit(1); });
