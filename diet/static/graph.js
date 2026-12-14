// Координаты области приходят из той же модели, которую решает симплекс-метод.
export function drawGraph(canvas, diagram, names) {
  const {extent, region, best, point} = diagram;
  const width = canvas.clientWidth || 480, height = 290;
  const left = 48, right = width - 16, top = 32, bottom = height - 46;
  const scale = window.devicePixelRatio || 1;
  canvas.width = width * scale;
  canvas.height = height * scale;
  const ctx = canvas.getContext("2d");
  ctx.scale(scale, scale);
  if (diagram.interval) {
    const [low, high] = diagram.interval;
    const end = (high ?? Math.max(1, low * 2)) * 1.1 || 1;
    const px = v => left + (right-left) * (v/end);
    const mid = height / 2;
    ctx.font = "13px Arial, sans-serif";
    ctx.fillStyle = "#45453f";
    ctx.fillText(names[0], left, mid-40, right-left);
    ctx.fillStyle = "#deddd5";
    ctx.fillRect(left, mid, right-left, 1);
    ctx.fillStyle = "#698175";
    ctx.fillRect(px(low), mid-3, px(high ?? end)-px(low), 6);
    ctx.fillStyle = "#323e35";
    ctx.beginPath();
    ctx.arc(px(point[0]), mid, 5, 0, 2*Math.PI);
    ctx.fill();
    ctx.textAlign = "center";
    ctx.fillText(low.toLocaleString("ru-RU"), px(low), mid+24);
    if (high !== low) ctx.fillText(high === null ? "→ ∞" : high.toLocaleString("ru-RU"), px(high ?? end), mid+24);
    return;
  }
  const x = v => left + (right-left) * (v / extent[0]);
  const y = v => bottom - (bottom-top) * (v / extent[1]);
  function path(points, close = false) {
    ctx.beginPath();
    points.forEach(([a,b], i) => i ? ctx.lineTo(x(a), y(b)) : ctx.moveTo(x(a), y(b)));
    if (close) ctx.closePath();
  }
  ctx.font = "12px Arial, sans-serif";
  ctx.fillStyle = "#45453f";
  ctx.strokeStyle = "#deddd5";
  const tick = new Intl.NumberFormat("ru", {maximumSignificantDigits: 3});
  for (let i = 0; i <= 4; i++) {
    const a = extent[0]*i/4, b = extent[1]*i/4;
    path([[a,0], [a,extent[1]]]); ctx.stroke();
    path([[0,b], [extent[0],b]]); ctx.stroke();
    ctx.textAlign = "center";
    ctx.fillText(tick.format(a), x(a), bottom+17);
    ctx.textAlign = "right";
    ctx.fillText(tick.format(b), left-6, y(b)+4);
  }
  ctx.fillText(names[0], right, height-4, right-left);
  ctx.textAlign = "left";
  ctx.fillText(names[1], left, 17, right-left);
  path(region, true);
  ctx.fillStyle = "#81978c44";
  ctx.fill();
  ctx.strokeStyle = "#698175";
  ctx.stroke();
  path(best, best.length > 2);
  ctx.lineWidth = 4;
  ctx.strokeStyle = "#323e35";
  ctx.stroke();
  ctx.beginPath();
  ctx.arc(x(point[0]), y(point[1]), 5, 0, 2*Math.PI);
  ctx.fillStyle = "#323e35";
  ctx.fill();
}
