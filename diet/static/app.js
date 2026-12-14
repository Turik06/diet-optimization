import {drawGraph} from "./graph.js";

const $ = id => document.getElementById(id);
const format = x => x.toLocaleString("ru-RU", {maximumFractionDigits: 4});
const rubles = value => value.toLocaleString("ru-RU", {style: "currency", currency: "RUB"});
const empty = () => ({products: [], limits: {}});
let cases, catalog, last, revision = 0;

function el(tag, text) {
  const node = document.createElement(tag);
  if (text != null) node.textContent = text;
  return node;
}

function table(parent, headings, rows) {
  const t = el("table");
  const head = t.createTHead().insertRow();
  headings.forEach(title => head.append(el("th", title)));
  const body = t.createTBody();
  for (const values of rows) {
    const row = body.insertRow();
    values.forEach(value => row.insertCell().append(value));
  }
  parent.replaceChildren(t);
}

function field(value, label, numeric = true, optional = false) {
  const input = el("input");
  input.type = numeric ? "number" : "text";
  input.value = value ?? "";
  input.required = !optional;
  if (numeric) { input.min = 0; input.step = "any"; }
  if (optional) input.placeholder = "∞";
  input.setAttribute("aria-label", label);
  return input;
}

function remove(label) {
  const b = el("button", "×");
  b.type = "button";
  b.setAttribute("aria-label", label);
  return b;
}

function dirty() {
  revision++;
  $("geometry").hidden = true;
  $("status").textContent = "Данные изменены. Нажмите «Рассчитать».";
}

function render(model) {
  const names = Object.keys(model.limits);
  const price = $("goal").value === "cost" ? "Цена, ₽" : "Сахар, г";
  const headers = ["Продукт", price, "Мин.", "Макс.", "Доля, %", ...names, ""];
  table($("products"), headers, model.products.map(p => [
    field(p.name, "Название продукта", false), field(p.cost, price),
    field(p.minimum, "Минимум продукта"), field(p.maximum, "Максимум продукта", true, true),
    field(p.min_share * 100, "Минимальная доля, %"),
    ...names.map(n => field(p.nutrients[n], n)), remove("Удалить продукт")
  ]));
  table($("limits"), ["Вещество", "Минимум", "Максимум", ""],
    names.map(n => [field(n, "Название вещества", false), field(model.limits[n].minimum, "Минимум вещества"),
      field(model.limits[n].maximum, "Максимум вещества", true, true), remove("Удалить вещество")]));
  $("basis").textContent = "Цена или сахар и состав указаны на единицу продукта. Пустой максимум — без ограничения.";
}

function read() {
  const values = id => [...$(id).querySelectorAll("tbody tr")].map(row =>
    [...row.querySelectorAll("input")].map(i => i.type === "text" ? i.value.trim() :
      i.value === "" ? null : i.valueAsNumber));
  const limits = values("limits");
  const names = limits.map(row => row[0]);
  if (new Set(names).size !== names.length) throw Error("Названия веществ должны различаться.");
  return {
    limits: Object.fromEntries(limits.map(([name, minimum, maximum]) => [name, {minimum, maximum}])),
    products: values("products").map(([name, cost, minimum, maximum, percent, ...composition]) => ({
      name, cost, minimum, maximum, min_share: percent / 100,
      nutrients: Object.fromEntries(names.map((n, i) => [n, composition[i]]))
    }))
  };
}

function edit(change) {
  try {
    const model = read();
    change(model);
    render(model);
    dirty();
  } catch (e) { $("status").textContent = e.message; }
}

function result(data, model, previous) {
  const box = $("result");
  box.replaceChildren();
  const sugar = $("goal").value === "sugar";
  const label = el("p", sugar ? "Минимум сахара" : "Минимальная стоимость");
  label.className = "summary";
  const objective = value => sugar ? format(value) + " г" : rubles(value);
  const metric = el("div", objective(data.objective));
  metric.className = "metric";
  box.append(label, metric);
  const section = (title, headings, rows) => {
    const container = el("div");
    container.className = "scroll";
    box.append(el("h3", title), container);
    table(container, headings, rows);
  };
  const rows = [];
  const prices = new Map(model.products.map(p => [p.name, p.cost]));
  const names = new Set([...prices.keys(), ...Object.keys(previous?.amounts ?? {})]);
  for (const name of names) {
    const grams = name.endsWith(", 100 г");
    const quantity = n => grams ? format(n * 100) + " г" : format(n);
    const amount = data.amounts[name] ?? 0;
    if (names.size > 15 && !amount && !previous?.amounts[name]) continue;
    const row = [grams ? name.slice(0, -7) : name];
    if (previous) row.push(quantity(previous.amounts[name] ?? 0));
    row.push(quantity(amount));
    if (!sugar) row.push(rubles(amount * (prices.get(name) ?? 0)));
    rows.push(row);
  }
  if (previous) box.append(el("small", "Предыдущий расчёт: " + objective(previous.objective)));
  const headers = previous ? ["Продукт", "Было", "Стало"] : ["Продукт", "Количество"];
  if (!sugar) headers.push("Стоимость");
  section("Состав рациона", headers, rows);
  section("Питательные вещества", ["Вещество", "Границы", "Итого"],
    Object.entries(data.totals).map(([name, total]) => {
      const l = model.limits[name];
      return [name, format(l.minimum) + " … " + (l.maximum === null ? "∞" : format(l.maximum)), format(total)];
    }));
}

let plot, preferredAxes, lastInput;
function showDiagram(data, model) {
  plot = data.diagram;
  $("geometry").hidden = false;
  const names = model.products.map(p => p.name);
  preferredAxes = plot.axes;
  plot.names = plot.axes;
  $("axes").hidden = names.length < 3;
  for (const [i, id] of ["axisX", "axisY"].entries()) {
    if (names.length < 3) break;
    $(id).replaceChildren(...names.map(name => new Option(name, name)));
    $(id).value = plot.axes[i];
    $(id).onchange = () => {
      const next = [...plot.axes];
      if ($(id).value === next[1-i]) next[1-i] = next[i];
      next[i] = $(id).value;
      preferredAxes = next;
      calculate(true);
    };
  }
  const single = names.length === 1;
  const index = names.indexOf(plot.axes.at(-1));
  const product = model.products[index];
  const sugar = $("goal").value === "sugar";
  const unit = sugar ? "г сахара" : "₽";
  const rangeText = ([low, high]) => high === null ? "от " + format(low) : format(low) + "–" + format(high);
  let caption;
  if (single) {
    caption = "Допустимое количество: " + rangeText(plot.interval) + ". Точка — выбранный рацион.";
    if (product.cost === 0) caption += " Весь допустимый интервал оптимален.";
  } else {
    caption = names.length > 2 ? "Показан срез: количества остальных продуктов зафиксированы в оптимальном рационе. " : "";
    caption += "Заливка — допустимые сочетания. Точка — решение симплекс-метода.";
    if (plot.axes.every(n => model.products[names.indexOf(n)].cost === 0))
      caption += " Все показанные сочетания оптимальны.";
    else if (plot.best.length > 1) caption += " Выделенный отрезок — равноценные решения.";
    const scope = names.length > 2 ? "в этом срезе" : "для всего рациона";
    caption += " Интервал оптимальности " + scope + " по " + (sugar ? "сахару" : "цене") +
      " второго продукта: " + rangeText(plot.second_cost_range) + " " + unit + " за единицу.";
  }
  $("legend").textContent = caption;
  $("graph").setAttribute("aria-label", plot.axes.map((n,i) => n + ": " + format(plot.point[i])).join(", ") + ". " + caption);
  drawGraph($("graph"), plot, plot.axes);
  const slider = $("price");
  $("priceControl").hidden = false;
  $("parameter").textContent = (sugar ? "Сахар" : "Цена") + " за единицу · " + product.name + " (" + unit + ")";
  if (slider.dataset.product !== product.name || Number(slider.max) < product.cost) {
    slider.max = Math.max(8, Math.ceil(product.cost * 2));
    slider.dataset.product = product.name;
  }
  slider.step = Number.isInteger(product.cost * 10) ? "0.1" : "any";
  slider.value = product.cost;
  $("priceValue").value = format(product.cost);
  slider.oninput = () => {
    $("priceValue").value = format(Number(slider.value));
    $("products").querySelectorAll("tbody tr")[index].querySelectorAll("input")[1].value = slider.value;
    calculate();
  };
}
new ResizeObserver(() => {
  if (plot && !$("geometry").hidden) drawGraph($("graph"), plot, plot.names);
}).observe($("graph"));

async function calculate(axesOnly = false) {
  if (!$("form").reportValidity()) return;
  const current = ++revision;
  try {
    const model = read();
    const input = JSON.stringify(model);
    const axes = preferredAxes?.length === 2 && preferredAxes.every(n => model.products.some(p => p.name === n))
      ? preferredAxes : undefined;
    $("status").textContent = "Расчёт…";
    const response = await fetch("/solve", {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({...model, axes})});
    const data = await response.json();
    if (current !== revision) return;
    if (!response.ok) throw Error(data.error);
    if (!axesOnly || input !== lastInput) result(data, model, last);
    lastInput = input;
    showDiagram(data, model);
    last = data;
    $("status").textContent = "";
  } catch (e) {
    if (current === revision) {
      $("status").textContent = e.message;
      $("geometry").hidden = true;
      $("result").textContent = "Расчёт не выполнен.";
    }
  }
}

function reset(model, goal) {
  $("storeSource").hidden = true;
  revision++;
  $("geometry").hidden = true;
  last = null;
  preferredAxes = undefined;
  delete $("price").dataset.product;
  $("goal").value = goal;
  render(model);
  $("result").textContent = "Здесь появится рассчитанный рацион.";
  $("status").textContent = "";
}

function choose() {
  const key = $("example").value;
  reset(cases[key] ?? empty(), key === "cereals" ? "sugar" : "cost");
  $("storeSource").hidden = key !== "store";
  if (key !== "custom") calculate();
}

$("form").onsubmit = e => { e.preventDefault(); calculate(); };
$("form").oninput = e => { if (e.target.matches("input")) dirty(); };
$("example").onchange = choose;
$("goal").onchange = () => edit(model => {
  last = null;
  $("result").textContent = "Введите коэффициенты новой цели и повторите расчёт.";
  model.products.forEach(p => { p.cost = null; });
});
$("addProduct").onclick = () => edit(model => {
  const p = catalog.find(p => p.name === $("catalog").value);
  model.products.push({name:p?.name ?? "", cost:p && p.goal === $("goal").value ? p.cost : null,
    minimum:0, maximum:null, min_share:0,
    nutrients:Object.fromEntries(Object.keys(model.limits).map(n => [n, p?.nutrients[n] ?? null]))});
});
$("addLimit").onclick = () => edit(model => {
  const name = $("nutrient").value;
  if (Object.hasOwn(model.limits, name)) throw Error("Такое вещество уже добавлено.");
  model.limits[name] = {minimum:0, maximum:null};
  model.products.forEach(p => {
    p.nutrients[name] = catalog.find(c => c.name === p.name)?.nutrients[name] ?? null;
  });
});
for (const id of ["products", "limits"]) {
  $(id).onclick = e => {
    if (!e.target.matches("button")) return;
    const index = e.target.closest("tr").sectionRowIndex;
    edit(model => {
      if (id === "products") model.products.splice(index, 1);
      else delete model.limits[Object.keys(model.limits)[index]];
    });
  };
}

$("save").onclick = () => {
  if (!$("form").reportValidity()) return;
  try {
    const file = new Blob([JSON.stringify({goal:$("goal").value, ...read()}, null, 2)], {type:"application/json"});
    const a = el("a");
    a.href = URL.createObjectURL(file);
    a.download = "Рацион.json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  } catch (e) { $("status").textContent = e.message; }
};
$("open").onclick = () => $("file").click();
$("file").onchange = async e => {
  try {
    const file = e.target.files[0];
    if (!file) return;
    const model = JSON.parse(await file.text());
    if (!["cost","sugar"].includes(model.goal) || !Array.isArray(model.products) ||
        !model.limits || typeof model.limits !== "object" || Array.isArray(model.limits) ||
        Object.values(model.limits).some(l => !l || typeof l !== "object") ||
        model.products.some(p => !p || typeof p.name !== "string" || !p.nutrients))
      throw Error();
    reset(model, model.goal);
    $("example").value = "custom";
    calculate();
  } catch { $("status").textContent = "Не удалось прочитать задачу из JSON."; }
  e.target.value = "";
};

try {
  cases = await (await fetch("/examples")).json();
  for (const p of cases.feed.products) p.name += ", кг";
  for (const p of cases.cereals.products) p.name += ", унц.";
  const nutrients = ["Энергия, ккал", "Белок, г", "Жиры, г", "Углеводы, г", "Клетчатка, г"];
  const foods = (await (await fetch("/foods.json")).json()).map(([name, cost, ...values]) => ({
    name: name + ", 100 г", cost, goal: "cost", minimum: 0, maximum: null, min_share: 0,
    nutrients: Object.fromEntries(nutrients.map((n, i) => [n, values[i]]))
  }));
  cases.lunch = {
    products: foods.filter(p => /^(Куриная|Рис|Чечевица|Брокколи)/.test(p.name))
      .map(p => ({...p, maximum: 2})),
    limits: Object.fromEntries(nutrients.map((n, i) =>
      [n, {minimum: [450, 25, 0, 0, 8][i], maximum: i === 0 ? 650 : null}]))
  };
  catalog = Object.entries(cases).filter(([key]) => key !== "lunch").flatMap(([key, model]) =>
    model.products.map(p => ({...p, goal:key === "cereals" ? "sugar" : "cost"})));
  catalog.push(...foods);
  $("catalog").add(new Option("Свой продукт", ""));
  catalog.forEach(p => $("catalog").add(new Option(p.name, p.name)));
  $("nutrient").add(new Option("Своё вещество", ""));
  new Set(catalog.flatMap(p => Object.keys(p.nutrients))).forEach(n => $("nutrient").add(new Option(n, n)));
  choose();
} catch { $("status").textContent = "Не удалось загрузить примеры."; }
