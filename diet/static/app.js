import {drawGraph} from "./graph.js";

const $ = id => document.getElementById(id);
const form = $("form");
const status = $("status");
const format = value => value.toLocaleString("ru-RU", {maximumFractionDigits: 4});
const rangeText = ([low, high]) => high === null ? "от " + format(low) : format(low) + "–" + format(high);
let cases, last, plot, revision = 0;

function el(tag, text) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  return node;
}

function table(headings, rows) {
  const t = el("table");
  const head = t.createTHead().insertRow();
  for (const heading of headings) {
    const th = el("th", heading);
    th.scope = "col";
    head.append(th);
  }
  const body = t.createTBody();
  for (const values of rows) {
    const row = body.insertRow();
    for (const value of values) row.insertCell().append(value);
  }
  const container = el("div");
  container.className = "table-scroll";
  container.append(t);
  return container;
}

function field(value, label, {type = "number", optional = false, max} = {}) {
  const input = el("input");
  input.type = type;
  input.value = value ?? "";
  input.required = !optional;
  if (type === "number") {
    input.min = 0;
    input.step = "any";
    if (max !== undefined) input.max = max;
  }
  if (optional) input.placeholder = "∞";
  input.setAttribute("aria-label", label);
  return input;
}

function remove(label) {
  const button = el("button", "Удалить");
  button.type = "button";
  button.setAttribute("aria-label", label);
  return button;
}

function goalHeading() {
  return $("goal").value === "cost" ? "Цена, ₽" : "Сахар, г";
}

function render(model) {
  const names = Object.keys(model.limits);
  const goal = goalHeading();
  $("products").replaceChildren(table(["Продукт", goal, "Мин.", "Макс.", "Мин. доля, %", ...names, ""],
    model.products.map(p => [
      field(p.name, "Название продукта", {type: "text"}),
      field(p.cost, goal),
      field(p.minimum, "Минимум продукта"),
      field(p.maximum, "Максимум продукта", {optional: true}),
      field(p.min_share === null ? null : p.min_share * 100, "Минимальная доля, %", {max: 100}),
      ...names.map(name => field(p.nutrients[name], name)),
      remove("Удалить продукт")
    ])));
  $("limits").replaceChildren(table(["Вещество", "Минимум", "Максимум", ""],
    Object.entries(model.limits).map(([name, limit]) => [
      field(name, "Название вещества", {type: "text"}),
      field(limit.minimum, "Минимум вещества"),
      field(limit.maximum, "Максимум вещества", {optional: true}),
      remove("Удалить вещество")
    ])));
}

function read() {
    // Собираем условия задачи из полей формы
  const rows = id => Array.from($(id).querySelectorAll("tbody tr"), row =>
    Array.from(row.querySelectorAll("input"), input => input.type === "text"
      ? input.value.trim() : input.value === "" ? null : input.valueAsNumber));
  const limits = rows("limits");
  const names = limits.map(row => row[0]);
  if (new Set(names).size !== names.length) throw Error("Названия веществ должны различаться.");
  return {
    limits: Object.fromEntries(limits.map(([name, minimum, maximum]) => [name, {minimum, maximum}])),
    products: rows("products").map(([name, cost, minimum, maximum, percent, ...composition]) => ({
      name, cost, minimum, maximum, min_share: percent === null ? null : percent / 100,
      nutrients: Object.fromEntries(names.map((n, i) => [n, composition[i]]))
    }))
  };
}

function hideResult() {
  revision++;
  $("result").hidden = true;
  $("geometry").hidden = true;
}

function edited() {
  hideResult();
  status.textContent = "Нажмите «Рассчитать», чтобы обновить результат.";
}

function edit(change) {
  try {
    const model = read();
    change(model);
    render(model);
    edited();
  } catch (error) {
    status.textContent = error.message;
  }
}

function showResult(data, model) {
    // Показываем найденный рацион и сравниваем с прошлым расчётом
  const box = $("result");
  const sugar = $("goal").value === "sugar";
  const objective = value => sugar ? format(value) + " г" :
    value.toLocaleString("ru-RU", {style: "currency", currency: "RUB"});
  const title = sugar ? "Минимум сахара" : "Минимальная стоимость";
  box.replaceChildren(el("h2", "Результат"), el("p", title + " — " + objective(data.objective)));
  if (last) box.append(el("p", "Предыдущий расчёт — " + objective(last.objective)));

  const current = new Map(Object.entries(data.amounts));
  const previous = new Map(Object.entries(last?.amounts ?? {}));
  const names = new Set([...current.keys(), ...previous.keys()]);
  const rows = [];
  for (const name of names) {
    const amount = current.get(name) ?? 0;
    const before = previous.get(name) ?? 0;
    rows.push(last ? [name, format(before), format(amount)] : [name, format(amount)]);
  }
  box.append(table(last ? ["Продукт", "Было", "Стало"] : ["Продукт", "Количество"], rows));

  if ($("example").value === "cereals" && [...current.keys()].every(name => name.endsWith(", унц."))) {
    const ounces = [...current.values()].reduce((sum, amount) => sum + amount, 0);
    box.append(el("p", "Хлопья — " + format(ounces) + " унц. Молоко — " + format(ounces / 2) + " ст."));
  }

  const totals = Object.entries(data.totals);
  if (totals.length) {
    const rows = totals.map(([name, total]) => {
      const {minimum, maximum} = model.limits[name];
      return [name, format(minimum), maximum === null ? "∞" : format(maximum), format(total)];
    });
    box.append(el("h3", "Питательные вещества"), table(["Вещество", "Минимум", "Максимум", "Итого"], rows));
  }
  box.hidden = false;
}

function showDiagram(diagram, model) {
  plot = diagram;
  $("geometry").hidden = false;
  const slice = model.products.length > 2;
  $("axes").hidden = !slice;
  if (slice) {
    for (const [i, select] of [$("axisX"), $("axisY")].entries()) {
      select.replaceChildren(...model.products.map(p => new Option(p.name, p.name)));
      select.value = diagram.axes[i];
      select.onchange = () => {
        const axes = [...plot.axes];
        if (axes[1 - i] === select.value) axes[1 - i] = axes[i];
        axes[i] = select.value;
        calculate({axes});
      };
    }
  }

  let caption;
  if (diagram.interval) {
    caption = "Допустимое количество — " + rangeText(diagram.interval) + ".";
  } else {
    const shape = diagram.has_area ? "Заливка" : "Отрезок";
    caption = diagram.region.length > 1 ? shape + " — допустимые сочетания." : "Допустим только отмеченный рацион.";
    if (slice) caption += " Количества остальных продуктов зафиксированы.";
    if (diagram.has_area && diagram.best.length === diagram.region.length)
      caption += " Вся показанная область оптимальна.";
    else if (diagram.best.length > 1) caption += " Жирная линия — равноценные рационы.";
    const sugar = $("goal").value === "sugar";
    const parameter = sugar ? "Сахар, г" : "Цена, ₽";
    caption += " Диапазон оптимальности" + (slice ? " в этом срезе" : "") + " для «" +
      diagram.axes[1] + "» — " + rangeText(diagram.second_cost_range) + " (" + parameter + ").";
  }
  caption += " Точка — выбранный рацион.";
  $("legend").textContent = caption;
  $("graph").setAttribute("aria-label", diagram.axes.map((name, i) =>
    name + ": " + format(diagram.point[i])).join(", ") + ". " + caption);
  drawGraph($("graph"), diagram);
}

new ResizeObserver(() => {
  if (plot && !$("geometry").hidden) drawGraph($("graph"), plot);
}).observe($("graph"));

async function requestSolution(model) {
  const response = await fetch("/solve", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify(model)
  });
  const data = await response.json();
  if (!response.ok && response.status !== 422) throw Error(data.error);
  return data;
}

async function readFile(file) {
  const model = JSON.parse(await file.text());
  if (!["cost", "sugar"].includes(model?.goal) || !Array.isArray(model.products) ||
      !model.limits || typeof model.limits !== "object" || Array.isArray(model.limits) ||
      Object.values(model.limits).some(limit => !limit || typeof limit !== "object" || Array.isArray(limit))) {
    throw Error("Проверьте структуру файла.");
  }
  const products = model.products.map(p => ({minimum: 0, maximum: null, min_share: 0, ...p}));
  const limits = Object.fromEntries(Object.entries(model.limits).map(([name, limit]) =>
    [name, {minimum: 0, maximum: null, ...limit}]));
  return {products, limits, goal: model.goal};
}

async function calculate({axes, file} = {}) {
  if (!file && !form.reportValidity()) return;
  const current = ++revision;
  try {
    const model = file ? await readFile(file) : read();
    if (current !== revision) return;
    const selected = file ? null : axes ?? plot?.axes;
    if (selected?.length === 2 && selected.every(name => model.products.some(p => p.name === name))) {
      model.axes = selected;
    }
    status.textContent = "Идёт расчёт…";
    const data = await requestSolution(model);
    if (current !== revision) return;
    if (file) reset(model, "custom");
    if (data.error) {
      hideResult();
      status.textContent = data.error;
      return;
    }
    if (!axes) {
      showResult(data, model);
      last = data;
    }
    showDiagram(data.diagram, model);
    status.textContent = "";
  } catch (error) {
    if (current !== revision) return;
    if (!file) hideResult();
    status.textContent = file ? "Не удалось открыть задачу из JSON. " + error.message : error.message;
  }
}

function reset(model, key) {
  hideResult();
  last = null;
  plot = null;
  $("example").value = key;
  $("goal").value = model.goal ?? (key === "cereals" ? "sugar" : "cost");
  $("cerealsNote").hidden = key !== "cereals";
  render(model);
  status.textContent = "";
}

function choose() {
  const key = $("example").value;
  reset(cases[key] ?? {products: [], limits: {}}, key);
  if (key !== "custom") calculate();
}

form.onsubmit = event => {
  event.preventDefault();
  calculate();
};
form.oninput = edited;
$("example").onchange = choose;
$("goal").onchange = () => {
  last = null;
  $("products").querySelector("th:nth-child(2)").textContent = goalHeading();
  for (const input of $("products").querySelectorAll("td:nth-child(2) input")) {
    input.value = "";
    input.setAttribute("aria-label", goalHeading());
  }
  edited();
  status.textContent = "Заполните столбец «" + goalHeading() + "» и нажмите «Рассчитать».";
};
$("addProduct").onclick = () => edit(model => {
  model.products.push({
    name: "", cost: null, minimum: 0, maximum: null, min_share: 0,
    nutrients: Object.fromEntries(Object.keys(model.limits).map(name => [name, null]))
  });
});
$("addLimit").onclick = () => edit(model => {
  if (Object.hasOwn(model.limits, "")) throw Error("Укажите название добавленного вещества.");
  model.limits[""] = {minimum: 0, maximum: null};
  for (const p of model.products) p.nutrients[""] = null;
});
$("products").onclick = event => {
  if (!event.target.matches("button")) return;
  const index = event.target.closest("tr").sectionRowIndex;
  edit(model => model.products.splice(index, 1));
};
$("limits").onclick = event => {
  if (!event.target.matches("button")) return;
  const name = event.target.closest("tr").querySelector("input").value.trim();
  edit(model => delete model.limits[name]);
};

$("save").onclick = () => {
  if (!form.reportValidity()) return;
  try {
    const model = {goal: $("goal").value, ...read()};
    const file = new Blob([JSON.stringify(model, null, 2)], {type: "application/json"});
    const link = el("a");
    link.href = URL.createObjectURL(file);
    link.download = "Рацион.json";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  } catch (error) {
    status.textContent = error.message;
  }
};
$("open").onclick = () => $("file").click();
$("file").onchange = event => {
  const file = event.target.files[0];
  event.target.value = "";
  if (file) calculate({file});
};

try {
  const response = await fetch("/examples");
  if (!response.ok) throw Error();
  cases = await response.json();
  for (const p of cases.feed.products) p.name += ", кг";
  for (const p of cases.cereals.products) p.name += ", унц.";
  choose();
} catch {
  status.textContent = "Не удалось загрузить примеры.";
}
