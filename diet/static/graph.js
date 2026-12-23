export function drawGraph(canvas, diagram) {
  // Рисуем допустимую область и отмечаем найденный рацион
  const {axes, extent, region, best, point, has_area} = diagram;
  const width = canvas.clientWidth || 480, height = 290;
  const left = 48, right = width - 16, top = 32, bottom = height - 46;
  const scale = window.devicePixelRatio || 1;
  canvas.width = width * scale;
  canvas.height = height * scale;
  const ctx = canvas.getContext("2d");
  ctx.scale(scale, scale);
  ctx.font = "12px Arial, sans-serif";
  ctx.fillStyle = "#45453f";
  ctx.strokeStyle = "#deddd5";
  const tick = new Intl.NumberFormat("ru", {maximumSignificantDigits: 3});
  function mark(x, y) {
    ctx.beginPath();
    ctx.arc(x, y, 5, 0, 2 * Math.PI);
    ctx.fillStyle = "#323e35";
    ctx.fill();
  }

  if (diagram.interval) {
    const [low, high] = diagram.interval;
    const end = (high ?? Math.max(1, low * 2)) * 1.1 || 1;
    const position = value => left + (right - left) * value / end;
    const middle = height / 2;
    ctx.fillText(axes[0], left, middle - 28, right - left);
    ctx.fillStyle = "#deddd5";
    ctx.fillRect(left, middle, right - left, 1);
    ctx.fillStyle = "#698175";
    ctx.fillRect(position(low), middle - 3, position(high ?? end) - position(low), 6);
    mark(position(point[0]), middle);
    ctx.textAlign = "center";
    ctx.fillText(tick.format(low), position(low), middle + 24);
    if (high !== low) {
      ctx.fillText(high === null ? "→ ∞" : tick.format(high), position(high ?? end), middle + 24);
    }
    return;
  }
  const x = v => left + (right-left) * (v / extent[0]);
  const y = v => bottom - (bottom-top) * (v / extent[1]);
  function path(points, close = false) {
    ctx.beginPath();
    points.forEach(([a,b], i) => i ? ctx.lineTo(x(a), y(b)) : ctx.moveTo(x(a), y(b)));
    if (close) ctx.closePath();
  }
  for (let i = 0; i <= 4; i++) {
    const a = extent[0]*i/4, b = extent[1]*i/4;
    path([[a,0], [a,extent[1]]]); ctx.stroke();
    path([[0,b], [extent[0],b]]); ctx.stroke();
    ctx.textAlign = "center";
    ctx.fillText(tick.format(a), x(a), bottom+17);
    ctx.textAlign = "right";
    ctx.fillText(tick.format(b), left-6, y(b)+4);
  }
  ctx.fillText(axes[0], right, height-4, right-left);
  ctx.textAlign = "left";
  ctx.fillText(axes[1], left, 17, right-left);
  path(region, has_area);
  if (has_area) {
    ctx.fillStyle = "#81978c44";
    ctx.fill();
  }
  ctx.strokeStyle = "#698175";
  ctx.lineWidth = has_area ? 1 : 3;
  ctx.stroke();
  path(best, best.length > 2);
  ctx.lineWidth = 4;
  ctx.strokeStyle = "#323e35";
  ctx.stroke();
  mark(x(point[0]), y(point[1]));
}
