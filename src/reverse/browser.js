// /reverse for a YouTube link, when the video file can't be fetched. Runs in Claude's built-in browser.
// 1. Open https://www.youtube.com/watch?v=<id> (not /shorts/) and run this whole file. It returns at once.
// 2. Run `JSON.stringify(__pp.state())` every 20 s or so until it says done, then `JSON.stringify(__pp.facts)`.
//    Save that text as browser.json for `python pp.py reverse <url> --browser browser.json`.
// 3. Run `__pp.sheet(0)` and take one screenshot; then sheet(1), sheet(2)... while it returns true. Sheet 0 is the hook.
// It only seeks through the muted player and reads the transcript YouTube shows. It can't hear anything.
window.__pp = (() => {
  const nap = ms => new Promise(r => setTimeout(r, ms)), P = { note: 'starting', facts: null };
  const v = document.querySelector('video.html5-main-video') || document.querySelector('video');
  const seek = t => new Promise(r => { const end = () => { clearTimeout(k); r(); }, k = setTimeout(end, 3000); v.addEventListener('seeked', end, { once: true }); v.currentTime = t; });
  const adOn = () => !!document.querySelector('.ad-showing');
  P.state = () => ({ note: P.note, done: !!P.facts });
  P.run = async () => {
    for (let i = 0; i < 60 && (!(v.duration > 0) || adOn()); i++) { P.note = adOn() ? 'an ad is playing' : 'waiting for the video'; await nap(1000); }
    if (adOn() || !(v.duration > 0)) { P.note = 'the video did not start: look at the page'; return; }
    v.muted = true; v.pause();
    P.note = 'transcript'; document.querySelector('#expand')?.click(); await nap(800);
    [...document.querySelectorAll('button')].find(b => /show transcript/i.test(b.innerText || b.ariaLabel || ''))?.click(); await nap(3000);
    const said = [...document.querySelectorAll('ytd-transcript-segment-renderer, transcript-segment-view-model')].map(e => {
      const m = e.innerText.match(/(\d+):(\d\d)(?::(\d\d))?/); if (!m) return null;
      const at = m[3] ? +m[1] * 3600 + +m[2] * 60 + +m[3] : +m[1] * 60 + +m[2];
      return [at, e.innerText.replace(m[0], '').replace(/\s+/g, ' ').replace(/^ ?(\d+ (hours?|minutes?|seconds?),? ?)+/, '').trim()];
    }).filter(Boolean);
    const dur = v.duration, step = Math.max(.1, dur / 1200), w = v.videoHeight > v.videoWidth ? 36 : 64, h = 100 - w;
    const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d', { willReadFrequently: true });
    const d = [0], light = []; let old = null;
    for (let t = 0; t < dur - .05; t += step) {
      await seek(t); g.drawImage(v, 0, 0, w, h); const q = g.getImageData(0, 0, w, h).data; let s = 0, l = 0;
      for (let i = 0; i < q.length; i += 4) for (let k = 0; k < 3; k++) { l += q[i + k]; if (old) s += Math.abs(q[i + k] - old[i + k]); }
      if (old) d.push(s / (w * h * 3)); light.push(l / (w * h * 765)); old = q; P.note = `looking at ${t.toFixed(0)} of ${dur.toFixed(0)} s`;
    }
    const cuts = [0];
    for (let i = 1; i < d.length; i++) {
      const near = [...d.slice(Math.max(1, i - 4), i), ...d.slice(i + 1, i + 5)].sort((a, b) => a - b), mid = near[near.length >> 1] || 0;
      if (d[i] > 12 && d[i] > 2 * mid + 4 && d[i] >= Math.max(d[i - 1], d[i + 1] || 0)) cuts.push(i);
    }
    P.cuts = cuts.map(i => +(i * step).toFixed(2)); P.dur = dur;
    P.facts = { title: document.title.replace(/ - YouTube$/, ''), duration: +dur.toFixed(2), width: v.videoWidth, height: v.videoHeight, step: +step.toFixed(2), cuts: P.cuts, transcript: said };
    P.note = 'done';
  };
  P.sheet = async n => {
    document.querySelector('#pp-sheet')?.remove();
    const cell = [], per = 12;
    if (n === 0) for (let t = 0; t < 3; t += .25) cell.push([t, `${t.toFixed(2)}s`]);
    else for (let i = (n - 1) * per; i < Math.min(n * per, P.cuts.length); i++) {
      const a = P.cuts[i], b = P.cuts[i + 1] ?? P.dur; cell.push([a + Math.min(.15, (b - a) / 4), `#${i + 1} ${a.toFixed(1)}s`], [b - Math.min(.2, (b - a) / 4), `end ${b.toFixed(1)}s`]);
    }
    if (!cell.length) return false;
    const cols = n === 0 ? 6 : 8, rows = Math.ceil(cell.length / cols), W = innerWidth / cols, H = innerHeight / rows, k = Math.min(2, devicePixelRatio || 1);
    const c = document.createElement('canvas'); c.id = 'pp-sheet'; c.width = innerWidth * k; c.height = innerHeight * k; const g = c.getContext('2d'); g.scale(k, k); g.fillRect(0, 0, innerWidth, innerHeight);
    for (let i = 0; i < cell.length; i++) {
      await seek(cell[i][0]); const x = i % cols * W, y = Math.floor(i / cols) * H, s = Math.min(W / v.videoWidth, (H - 16) / v.videoHeight);
      g.drawImage(v, x + (W - v.videoWidth * s) / 2, y + 16, v.videoWidth * s, v.videoHeight * s); g.fillStyle = '#ff0'; g.font = 'bold 13px sans-serif'; g.fillText(cell[i][1], x + 4, y + 12);
    }
    c.style.cssText = 'position:fixed;inset:0;width:100vw;height:100vh;z-index:2147483647'; document.body.appendChild(c); return true;
  };
  P.run().catch(e => { P.note = 'failed: ' + e.message; });
  return P;
})(); 'started'
