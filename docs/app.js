const $ = (s) => document.querySelector(s);
const toggle = $("#toggle");
toggle.onclick = () => toggle.setAttribute("aria-expanded", $("#menu").classList.toggle("open"));
$("#menu").onclick = () => {
  if ($("#menu").classList.contains("open")) toggle.click();
};
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && $("#menu").classList.contains("open")) {
    toggle.click();
    toggle.focus();
  }
});
for (const btn of document.querySelectorAll(".copy")) {
  const code = btn.closest("section").querySelector("code"),
    label = btn.querySelector("span");
  label.setAttribute("aria-live", "polite");
  btn.onclick = async () => {
    try {
      await navigator.clipboard.writeText(code.textContent);
      label.textContent = "Copied!";
    } catch {
      const range = document.createRange();
      range.selectNodeContents(code);
      getSelection().removeAllRanges();
      getSelection().addRange(range);
      label.textContent = "Selected";
    }
    setTimeout(() => (label.textContent = "Copy"), 1900);
  };
}
// Geometry in logical 560 x 490 units. Bake the static dot hand once per pose.
const canvas = $("#orbit"),
  c = canvas.getContext("2d");
canvas.height = 980;
c.scale(2, 2);
function layer() {
  const l = document.createElement("canvas");
  l.width = 1120;
  l.height = 980;
  const ctx = l.getContext("2d");
  ctx.scale(2, 2);
  return ctx;
}
const hand = layer(),
  sky = layer(),
  X = 287,
  Y = 217,
  R = 152,
  { cos, sin, PI, hypot } = Math;
const tau = 2 * PI,
  rad = PI / 180;
function haze(ctx, x, y, r, color) {
  const g = ctx.createRadialGradient(x, y, 0, x, y, r);
  g.addColorStop(0, color);
  g.addColorStop(1, "transparent");
  ctx.fillStyle = g;
  ctx.fillRect(x - r, y - r, r * 2, r * 2);
}
function dot(ctx, x, y, r, color) {
  ctx.fillStyle = color;
  ctx.beginPath();
  ctx.arc(x, y, r, 0, tau);
  ctx.fill();
}
function sparkle(ctx, x, y, r, col) {
  haze(ctx, x, y, r * 2.6, col + "5e");
  ctx.fillStyle = col;
  ctx.beginPath();
  ctx.moveTo(x - r, y);
  for (const [i, j] of [
    [0, 1],
    [1, 0],
    [0, -1],
    [-1, 0],
  ])
    ctx.quadraticCurveTo(x, y, x + r * i, y + r * 1.32 * j);
  ctx.fill();
}
let seed = 9854;
function rand() {
  return (seed = (seed * 16807) % 2147483647) / 2147483647;
}
haze(sky, X, Y, 246, "#1c95c172");
haze(sky, 190, 289, 174, "#7935e862");
for (let i = 0; i < 470; i++) {
  const x = rand() * 560,
    y = rand() * 478;
  sky.globalAlpha =
    Math.max(0, Math.min(1, x / 50, y / 50, (560 - x) / 50, (468 - y) / 60)) * rand() * 0.87;
  dot(sky, x, y, rand() ** 3 * 1.05 + 0.3, i % 3 ? "#bbabff" : "#8affff");
}
sky.globalAlpha = 1;
for (const [x, y, r] of [
  [61, 194, 5],
  [415, 37, 6],
  [487, 132, 4],
  [91, 82, 3],
  [461, 342, 6],
  [502, 299, 3],
  [202, 403, 4],
  [327, 420, 2],
])
  sparkle(sky, x, y, r, "#e3d8ff");
for (let i = 0; i < 144; i++) {
  const a = (i * tau) / 144;
  const length = i % 6 ? 2 : 6;
  sky.strokeStyle = i % 6 ? "#bcadff33" : "#cfbeff80";
  sky.beginPath();
  sky.moveTo(X + 209 * cos(a), Y + 209 * sin(a));
  sky.lineTo(X + (209 + length) * cos(a), Y + (209 + length) * sin(a));
  sky.stroke();
}
function renderHand(n) {
  hand.clearRect(0, 0, 560, 490);
  const point = ([x, y, r]) => [X + 6.1 * (x - 36), Y + 6.09 * (y - 30), r * 6.2];
  const bones = grips[n].map((digit) => digit.map(point));
  // Opaque joints, shaded struts and lavender stippled highlights.
  function strut(a, b, k) {
    const [x, y, r] = a,
      [u, v, s] = b,
      dx = u - x,
      dy = v - y,
      len = hypot(dx, dy),
      angle = Math.atan2(dy, dx);
    hand.save();
    hand.translate(x, y);
    hand.rotate(angle);
    hand.beginPath();
    hand.moveTo(0, -r);
    hand.lineTo(len, -s);
    hand.lineTo(len, s);
    hand.lineTo(0, r);
    hand.closePath();
    hand.fillStyle = "#100f29";
    hand.strokeStyle = "#22183b";
    hand.lineWidth = 4;
    hand.stroke();
    hand.fill();
    hand.strokeStyle = "#b786fe";
    hand.lineWidth = 0.7;
    hand.stroke();
    const count = Math.round(len / 3.7);
    for (let j = 0; j <= count; j++) {
      const t = j / count,
        w = r + (s - r) * t;
      for (let z = -k; z <= k; z++) {
        const h = z / k,
          lum = Math.abs(h);
        dot(
          hand,
          len * t,
          w * h,
          Math.min(1.62, 0.47 + (w / k) * 0.33) * (lum === 1 ? 1.05 : 0.93),
          lum === 1
            ? h < 0
              ? "#f3deff"
              : "#b281ff"
            : lum > 0.45
              ? "#a679ff"
              : lum === 0
                ? "#8550df"
                : "#51328d",
        );
      }
    }
    hand.restore();
  }
  for (const bone of bones) {
    for (let j = 1; j < bone.length; j++)
      strut(bone[j - 1], bone[j], Math.max(1, Math.round((bone[j - 1][2] + bone[j][2]) / 8)));
  }
  for (const bone of bones.slice(1))
    for (const [x, y, r] of bone.slice(1, -1)) {
      const size = Math.max(5, r * 1.11);
      dot(hand, x, y, size + 1.5, "#100e24");
      for (let j = 0; j < 16; j++)
        dot(hand, x + size * cos((tau * j) / 16), y + size * sin((tau * j) / 16), 1.23, "#e0ccff");
      dot(hand, x, y, size * 0.67, "#573ca0");
      dot(hand, x, y, size * 0.37, "#d9bdff");
      dot(hand, x, y, 1.6, "#fff");
    }
  // Fade the wrist into a particle tail.
  hand.globalCompositeOperation = "destination-in";
  const fade = hand.createLinearGradient(0, 396, 0, 461);
  fade.addColorStop(0, "white");
  fade.addColorStop(1, "transparent");
  hand.fillStyle = fade;
  hand.fillRect(0, 0, 560, 490);
  hand.globalCompositeOperation = "source-over";
}
const lights = [];
for (const [lat, ...longitudes] of land)
  for (const lon of longitudes)
    lights.push([cos(lat * rad) * sin(lon * rad), -sin(lat * rad), cos(lat * rad) * cos(lon * rad)]);
const ball = c.createRadialGradient(X + 27, Y - 35, 14, X, Y, R);
["#0d283c", "#0d2038", "#0b1631", "#18244c", "#267487"].forEach((col, i) =>
  ball.addColorStop([0, 0.5, 0.86, 0.96, 1][i], col),
);
function world(angle) {
  dot(c, X, Y, R, ball);
  c.save();
  c.translate(X, Y);
  c.rotate(-0.12);
  // Latitude and longitude grid
  for (let i = -5; i <= 5; i++) {
    const a = (i * PI) / 12;
    c.beginPath();
    c.strokeStyle = i ? "#58e1f556" : "#70ffff8a";
    c.lineWidth = 0.95;
    c.ellipse(0, -R * sin(a), R * cos(a), 0.1 * R * cos(a), 0, 0, PI);
    c.stroke();
  }
  for (let i = 0; i < 12; i++) {
    const a = (((i * PI) / 12 + angle) % PI) - PI / 2;
    c.beginPath();
    c.strokeStyle = "#67ebff69";
    c.lineWidth = 1;
    for (let j = 0; j <= 48; j++) {
      const b = (j * PI) / 48;
      c.lineTo(R * sin(a) * sin(b), R * (-cos(b) + 0.1 * cos(a) * sin(b)));
    }
    c.stroke();
  }
  const ca = cos(angle),
    sa = sin(angle);
  c.beginPath();
  c.arc(0, 0, R, 0, tau);
  c.clip();
  const colors = ["#369eba", "#3ec9dd", "#50dee4", "#69f5ec", "#a2fff4"];
  for (const [a, b, d] of lights) {
    const z = d * ca - a * sa;
    if (z < 0) continue;
    const x = R * (a * ca + d * sa),
      y = R * (b * 0.995 + z * 0.1);
    dot(c, x, y, 1.03 + 0.73 * z, colors[Math.max(0, Math.min(4, Math.floor(3.45 * z - b * 1.35)))]);
  }
  c.restore();
  c.beginPath();
  c.arc(X, Y, R, 0, tau);
  c.shadowColor = "#3bfffd";
  c.shadowBlur = 18;
  c.strokeStyle = "#97fffa";
  c.lineWidth = 1.7;
  c.stroke();
  c.shadowBlur = 0;
}
function frame(t) {
  c.clearRect(0, 0, 560, 490);
  c.drawImage(sky.canvas, 0, 0, 560, 490);
  const angle = -0.3 + t * 0.13,
    tilt = -0.33 + 0.1 * sin(0.65 * t),
    minor = 54 + 11 * sin(t * 0.48),
    a = t * 0.63 + 2.78;
  function ring(back) {
    c.save();
    c.translate(X, Y);
    c.rotate(tilt);
    for (const [w, color] of [
      [10, "#854cff30"],
      [4, "#aa64ff80"],
      [1.8, "#efcaff"],
    ]) {
      c.beginPath();
      c.ellipse(0, 0, 240, minor, 0, back ? PI : 0, back ? tau : PI);
      c.lineWidth = w;
      c.strokeStyle = color;
      c.stroke();
    }
    if (sin(a) < 0 === back) {
      const x = 240 * cos(a),
        y = minor * sin(a);
      haze(c, x, y, 22, "#ffbb38d9");
      dot(c, x, y, 5.1, "#ffcf67");
      sparkle(c, x, y, 8, "#fff9c7");
    }
    c.restore();
  }
  ring(true);
  world(angle);
  ring(false);
  c.drawImage(hand.canvas, 0, 0, 560, 490);
}
const labels = ["Beldam", "Crown", "Hook", "Spindle", "Widow"];
let n = 0,
  time = 0,
  last = 0,
  visible = false,
  raf;
const reduce = matchMedia("(prefers-reduced-motion: reduce)");
let playing = !reduce.matches;
function change(step) {
  n = (n + step + 5) % 5;
  renderHand(n);
  frame(time);
  $("#pose").innerHTML = `<em>0${n + 1}</em> / 05 &nbsp; ${labels[n]}`;
}
$("#prev").onclick = () => change(-1);
$("#next").onclick = () => change(1);
function tick(now) {
  if (now - last > 40) {
    if (last) time += Math.min(now - last, 100) / 1000;
    last = now;
    frame(time);
  }
  raf = requestAnimationFrame(tick);
}
function sync() {
  cancelAnimationFrame(raf);
  last = 0;
  if (playing && visible && !document.hidden) raf = requestAnimationFrame(tick);
  $("#play").setAttribute("aria-label", playing ? "Pause animation" : "Play animation");
  $("#play path").setAttribute("d", playing ? "M8 5v14m8-14v14" : "M7 5v14l11-7Z");
}
$("#play").onclick = () => {
  playing = !playing;
  sync();
};
reduce.onchange = () => {
  playing = !reduce.matches;
  sync();
};
document.addEventListener("visibilitychange", sync);
change(0);
sync();
new IntersectionObserver(([entry]) => {
  visible = entry.isIntersecting;
  sync();
}).observe(canvas);

// Reprice measured counters. Each triple is [uncached input, cached input, output].
const pricing = document.querySelector('.pricing');
const rates = Array.from(pricing.querySelectorAll('input'));
function reprice() {
  const valid = rates.every(input => input.validity.valid);
  const price = counts => counts.reduce((sum, n, i) =>
    sum + Number(n) * rates[i].valueAsNumber, 0) / 1e6;
  const usd = n => !valid ? '—' : (n && n < 0.000001 ? '<$0.000001' : '$' + n.toFixed(6));
  // Table costs show all attempts, while the cards divide by verified successes.
  for (const row of document.querySelectorAll('.score tr[data-base]')) {
    for (const [index, key] of [[1, 'patch'], [2, 'base']]) {
      const [total, uncached, output] = row.dataset[key].split(',').map(Number);
      row.cells[index].querySelector('small').textContent =
        usd(price([uncached - output, total - uncached, output]));
    }
  }
  for (const card of document.querySelectorAll('.cost-grid article')) {
    const before = price(card.dataset.before.split(',')) / Number(card.dataset.beforePassed || card.dataset.passed);
    const after = price(card.dataset.after.split(',')) / Number(card.dataset.passed);
    const change = before ? (after / before - 1) * 100 : 0;
    card.querySelector('strong').textContent = !valid ? 'Check rates' : !before ? 'No baseline' :
      Math.abs(change) < 0.05 ? 'No change' : Math.abs(change).toFixed(1) + (change < 0 ? '% lower' : '% higher');
    card.querySelector('span').textContent = usd(before);
    card.querySelector('b').textContent = usd(after);
  }
}
pricing.addEventListener('input', reprice);
pricing.querySelector('button').addEventListener('click', () => {
  for (const input of rates) input.value = input.defaultValue;
  reprice();
});
pricing.hidden = false;
reprice();

// Pre-rendered totals stay readable without JS. Each row stores paired session
// counts: total tokens, non-cached total, output tokens, model calls, tool calls.
const metrics = [...document.querySelectorAll('.metric-switch button')];
const explanations = [
  $('#metric-note').textContent,
  'Uncached input plus output. This excludes cache hits entirely, not just their discount.',
  'All tokens generated by the model, across every turn.',
  'Requests to the model, including follow-up turns after a tool ran.',
  'Tool calls requested by the model. Independent Rust verification is outside both sessions.'
];
metrics.forEach((button, index) => {
  button.addEventListener('click', () => {
    metrics.forEach(b => b.setAttribute('aria-pressed', String(b === button)));
    for (const table of document.querySelectorAll('.score table')) {
      const model = table.closest('article').querySelector('h3').textContent;
      table.setAttribute('aria-label', `${model} · ${button.textContent}`);
      for (const row of table.querySelectorAll('tr[data-base]')) {
        const a = Number(row.dataset.base.split(',')[index]);
        const b = Number(row.dataset.patch.split(',')[index]);
        const savings = a ? (100 * (1 - b / a)).toFixed(1) + '%' : '—';
        row.cells[1].querySelector('span').textContent = b.toLocaleString('en-US');
        row.cells[2].querySelector('span').textContent = a.toLocaleString('en-US');
        row.cells[1].classList.toggle('winner', b < a);
        row.cells[2].classList.toggle('winner', a < b);
        row.cells[3].textContent = savings;
      }
    }
    $('#metric-note').textContent = explanations[index];
  });
});
$('.metric-switch').hidden = false;

// Every replay comes from the visible benchmark rows, never a provider request.
const picker = $('#run-picker');
const playback = [];
for (const card of document.querySelectorAll('.score')) {
  const model = card.querySelector('h3').textContent;
  for (const row of [card.querySelector('.sum'), ...card.querySelectorAll('tbody tr')]) {
    const task = row.dataset.task || row.cells[0].textContent;
    const label = task === 'Total' ? `All ${card.querySelectorAll('tbody tr').length} tasks` : task;
    const entry = {
      before: Number(row.dataset.base.split(',')[0]),
      after: Number(row.dataset.patch.split(',')[0]),
      headings: [2, 1].map(i => card.querySelector('thead tr').cells[i].textContent),
      label: `${model} · ${label}`,
      caveat: card.querySelector('p').firstChild.textContent.trim()
    };
    playback.push(entry);
  }
}
for (const entry of playback) picker.add(new Option(entry.label));
let replayFrame;
function replay(animate) {
  cancelAnimationFrame(replayFrame);
  const {before, after, label, caveat, headings} = playback[picker.selectedIndex];
  $('#before-label').textContent = headings[0];
  $('#after-label').textContent = headings[1];
  const difference = before - after;
  const format = n => n.toLocaleString('en-US');
  $('#run-before').textContent = format(before);
  $('#run-after').textContent = format(after);
  $('#run-note').textContent = `${label}. ${caveat} Includes cached input. Recorded counts, no API calls.`;
  const fill = $('.track.fast i');
  const counter = $('#saved');
  const start = performance.now();
  function draw(now) {
    const t = Math.min(1, Math.max(0, (now - start) / 950));
    const saved = Math.round(difference * (1 - (1 - t) ** 3));
    fill.style.transform = `scaleX(${1 - saved / before})`;
    counter.textContent = format(saved);
    if (t < 1) replayFrame = requestAnimationFrame(draw);
  }
  draw(start + (animate && !reduce.matches ? 0 : 1000));
}
picker.parentElement.hidden = false;
$('#replay-button').hidden = false;
picker.onchange = $('#replay-button').onclick = () => replay(true);
replay(false);

const demoActions = $('.demo-actions');
const demoPrompt = $('#choice').textContent;
const demoMessages = [
  'Demo: 254 → 255 approved. No second request. No files changed.',
  'Demo: cancelled. No second request. No files changed.',
  demoPrompt
];
demoActions.hidden = false;
[...demoActions.children].forEach((button, index) => {
  button.onclick = () => {
    $('#choice').textContent = demoMessages[index];
    const reset = index === 2;
    [...demoActions.children].forEach((b, i) => { b.hidden = i === 2 ? reset : !reset; });
    demoActions.querySelector('button:not([hidden])').focus();
  };
});
