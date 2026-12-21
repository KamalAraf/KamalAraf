// Live profile card: every request counts one visit and renders the SVG with the latest stats.json.
const fs = require("fs");
const path = require("path");

const ROOT = path.join(__dirname, "..");
const FONTS = fs.readFileSync(path.join(ROOT, "assets", "fonts.css"), "utf8");
const BUNDLED_STATS = path.join(ROOT, "stats.json");
const STATS_URL = "https://raw.githubusercontent.com/KamalAraf/KamalAraf/main/stats.json";
const COUNTER_URL = "https://visitor-badge.laobi.icu/badge?page_id=KamalAraf.KamalAraf";

async function getText(url) {
  const res = await fetch(url, { headers: { "User-Agent": "profile-card" }, signal: AbortSignal.timeout(4000) });
  if (!res.ok) throw new Error(`${url}: ${res.status}`);
  return res.text();
}

async function stats() {
  // The repo copy is refreshed by the Action; the bundled copy covers the time the repo is private.
  try {
    return JSON.parse(await getText(STATS_URL));
  } catch {
    return JSON.parse(fs.readFileSync(BUNDLED_STATS, "utf8"));
  }
}

async function visits() {
  try {
    const m = (await getText(COUNTER_URL)).match(/>(\d+)<\/text>/g);
    return Number(m.at(-1).replace(/\D/g, ""));
  } catch {
    return null; // counter down: show a dash, keep the card up
  }
}

const n = (v) => (v == null ? "—" : v.toLocaleString("en-US"));

function render(s, v) {
  const cols = [["Contributions", n(s.total)], ["Commits", n(s.commits)], ["Visits", n(v)]];
  // 4-column grid between x=56 and x=804; the streak column sits in a light red tile.
  const row = cols
    .map(([label, value], i) =>
      `<text x="${56 + i * 187}" y="174" class="label">${label.toUpperCase()}</text>` +
      `<text x="${56 + i * 187}" y="222" class="num">${value}</text>`)
    .join("");
  const unit = s.current === 1 ? "DAY" : "DAYS";
  return `<svg xmlns="http://www.w3.org/2000/svg" width="860" height="272" viewBox="0 0 860 272">
<title>Kafff_ (Araf Kamal)</title>
<style>${FONTS}
.label{font:500 11px 'Sans',sans-serif;letter-spacing:1.8px;fill:#8A837A}
.num{font:420 40px 'SansNum',sans-serif;fill:#1C1A17;letter-spacing:-0.5px;font-variant-numeric:lining-nums tabular-nums}
.unit{font:500 13px 'Sans',sans-serif;letter-spacing:0.4px}
</style>
<rect x="0.5" y="0.5" width="859" height="271" rx="18" fill="#F7F3EC" stroke="#E6DED2"/>
<text x="56" y="94" style="font:60px 'Serif',serif;fill:#1C1A17">Kafff_<tspan dx="16" style="font-size:32px;fill:#8A837A">(Araf Kamal)</tspan></text>
<line x1="56" y1="128" x2="804" y2="128" stroke="#E6DED2"/>
${row}
<rect x="597" y="148" width="207" height="96" rx="14" fill="#F8E5E1"/>
<text x="617" y="174" class="label" style="fill:#B0574B">STREAK · BEST ${s.longest}</text>
<text x="617" y="222" class="num" style="fill:#7E2F25">${s.current}<tspan dx="8" class="unit" style="fill:#B0574B">${unit}</tspan></text>
</svg>
`;
}

module.exports = async (req, res) => {
  const [s, v] = await Promise.all([stats(), visits()]);
  res.setHeader("Content-Type", "image/svg+xml; charset=utf-8");
  // GitHub's image proxy must not cache, or the count would freeze.
  res.setHeader("Cache-Control", "no-cache, no-store, must-revalidate, max-age=0");
  res.setHeader("Pragma", "no-cache");
  res.setHeader("Expires", "0");
  res.end(render(s, v));
};

module.exports.render = render;
