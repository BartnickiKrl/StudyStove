import { api, getToken, goToLogin, renderNav, showAlert, hideAlert, setBusy } from "./common.js";
import { ACTIVITY_LABELS, DAY_NAME, createPlanView, kcal } from "./schedule.js";
import { createStars, ratingText } from "./ratings.js";

const dialog = document.getElementById("slot-dialog");

function el(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}

let slots = [];
let view = null;

const DAY_ORDER = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"];
const weekMinute = (slot, minute) => DAY_ORDER.indexOf(slot.day_of_week) * 1440 + minute;

// Ostatnie gotowanie tego dania, które kończy się przed danym posiłkiem
function cookingFor(meal) {
  return slots
    .filter((s) => s.activity_type === "gotowanie" && s.meal_nazwa === meal.meal_nazwa
      && weekMinute(s, s.end_min) <= weekMinute(meal, meal.start_min))
    .at(-1);
}

const money = (value) => `${Number(value).toFixed(2).replace(".", ",")} zł`;

function openSlot(slot) {
  const type = slot.activity_type;
  const label = ACTIVITY_LABELS[type] ?? type;
  const title = ["gotowanie", "jedzenie"].includes(type) && slot.meal_nazwa ? `${label}: ${slot.meal_nazwa}` : label;
  document.getElementById("slot-head").className = `slot-dialog-head type-${type}`;
  document.getElementById("slot-title").textContent = title;
  document.getElementById("slot-time").textContent = `${DAY_NAME[slot.day_of_week]}, ${slot.start}–${slot.end}`;

  const body = document.getElementById("slot-body");
  body.replaceChildren();
  if (type === "gotowanie") {
    if (slot.czas_przygotowania) body.append(el("p", `Czas przygotowania: ${slot.czas_przygotowania} min`, "note"));
    body.append(el("p", `Kalorie: ${slot.kalorie ? `${kcal(slot.kalorie)} / porcja` : "brak danych"}`, "note"));
    body.append(el("h3", "Przepis"), el("p", slot.recipe || "Brak przepisu.", "recipe"));
  } else if (type === "zakupy") {
    const items = slot.shopping_list ?? [];
    body.append(el("h3", "Lista zakupów"));
    if (!items.length) {
      body.append(el("p", "Lista zakupów jest pusta."));
    } else {
      const table = el("table", undefined, "shop-table");
      const head = table.createTHead().insertRow();
      for (const label of ["Produkt", "Ilość", "Cena"]) head.append(el("th", label));
      const tbody = table.createTBody();
      for (const item of items) {
        const row = tbody.insertRow();
        row.append(el("td", item.nazwa), el("td", item.ilosc), el("td", money(item.cena)));
      }
      const foot = table.createTFoot().insertRow();
      const label = el("td", "Razem");
      label.colSpan = 2;
      foot.append(label, el("td", money(items.reduce((sum, i) => sum + Number(i.cena || 0), 0))));
      body.append(table);
    }
  } else if (type === "jedzenie") {
    body.append(el("p", `Kalorie: ${slot.kalorie ? `${kcal(slot.kalorie)} (1 porcja)` : "brak danych"}`, "note"));
    const cooking = cookingFor(slot);
    const where = el("p");
    if (cooking) {
      const link = el("button", `${DAY_NAME[cooking.day_of_week]}, ${cooking.start}–${cooking.end}`, "link-btn");
      link.type = "button";
      link.addEventListener("click", () => {
        dialog.close();
        view.select(cooking);
      });
      where.append("Ugotowane wcześniej: ", link);
    } else {
      where.textContent = "Nie znaleziono wcześniejszego gotowania tego dania w planie.";
    }
    body.append(where);

    // Smakowało? – aktualna ocena dania (szare gwiazdki = nieocenione) i przejście do ocen w profilu
    const taste = el("div", undefined, "taste");
    const stars = createStars(slot.ocena, { label: "Ocena dania" });
    const rateLink = el("a", slot.ocena ? "Zmień ocenę" : "Oceń danie", "btn btn-secondary btn-sm");
    rateLink.href = slot.meal_id ? `/profile#oceny-${slot.meal_id}` : "/profile#oceny";
    taste.append(el("h3", "Smakowało?"), stars, el("p", ratingText(slot.ocena), "note"), rateLink);
    body.append(taste);
  } else if (type === "trening") {
    body.append(el("p", "Czas na trening."));
  } else {
    body.append(el("p", "Wolny czas – nic tu nie zaplanowano."));
  }
  dialog.showModal();
}

document.getElementById("slot-close").addEventListener("click", () => dialog.close());
dialog.addEventListener("click", (event) => {
  if (event.target === dialog) dialog.close(); // klik w tło
});

// ---------- Stan: czy można ułożyć plan (wszystkie oceny + wolny czas) ----------
const planAlert = document.querySelector('[data-alert="plan"]');
const sections = {
  setup: document.getElementById("setup"),
  start: document.getElementById("start"),
  plan: document.getElementById("plan-content"),
};
let unrated = [];
let hasFreeTime = false;
let generating = false;

const isReady = () => !unrated.length && hasFreeTime;

function renderChecklists() {
  const items = [
    {
      done: !unrated.length,
      text: unrated.length ? `Oceń wszystkie dania (zostało: ${unrated.length})` : "Wszystkie dania są ocenione",
      href: "/profile#oceny",
      action: "Oceny dań",
    },
    {
      done: hasFreeTime,
      text: hasFreeTime ? "Wolny czas jest zaznaczony" : "Zaznacz swój wolny czas",
      href: "/profile#wolny-czas",
      action: "Wolny czas",
    },
    {
      // tylko przypomnienie – pusta lodówka niczego nie blokuje
      info: true,
      text: "Sprawdź lodówkę – jeżeli coś Ci zostało, uzupełnij to w profilu",
      href: "/profile#lodowka",
      action: "Lodówka",
    },
  ];
  for (const list of document.querySelectorAll("[data-checklist]")) {
    list.replaceChildren(...items.map((item) => {
      const li = el("li", undefined, item.info ? "info" : item.done ? "done" : "todo");
      li.append(el("span", item.info ? "i" : item.done ? "✓" : "!", "check-icon"), el("span", item.text));
      if (!item.done) {
        const link = el("a", item.action, "link-inline");
        link.href = item.href;
        li.append(link);
      }
      return li;
    }));
  }
  // przycisk w karcie „uzupełnij” prowadzi od razu do pierwszej brakującej zakładki
  const firstTodo = items.find((i) => !i.done && !i.info);
  document.getElementById("setup-link").href = firstTodo ? firstTodo.href : "/profile";
}

async function load() {
  const [plan, meals, free] = await Promise.all([api("/planit/plan"), api("/ratings"), api("/planit/free-time")]);
  slots = plan.slots;
  unrated = meals.filter((m) => !m.ocena).map((m) => m.nazwa);
  hasFreeTime = free.intervals.length > 0;

  renderChecklists();
  sections.plan.hidden = !plan.generated;
  sections.start.hidden = plan.generated || !isReady();
  sections.setup.hidden = plan.generated || isReady();
  document.getElementById("next-week-title").textContent = isReady()
    ? "Przed zaplanowaniem nowego tygodnia:"
    : "Zanim zaplanujesz nowy tydzień, uzupełnij dane w profilu:";
  for (const button of document.querySelectorAll("[data-generate]")) button.disabled = !isReady();
  // W zaplanowanym tygodniu pokazujemy tylko aktywności, bez pozostałego wolnego czasu
  const planned = slots.filter((s) => s.activity_type !== "wolny");
  if (plan.generated) view = createPlanView(document.getElementById("plan"), planned, { onSelect: openSlot });
}

// ---------- PlanIT / Zaplanuj nowy tydzień ----------
function newMealsMessage(text) {
  const box = el("span");
  box.append(text);
  if (unrated.length) {
    const link = el("a", `Oceń nowe dania (${unrated.length})`, "link-inline");
    link.href = "/profile#oceny";
    box.append(" W profilu czekają nowe dania do oceny. ", link);
  }
  return box;
}

async function generate(button) {
  if (generating || !isReady()) return;
  generating = true;
  hideAlert(planAlert);
  const buttons = [...document.querySelectorAll("[data-generate]")];
  const notes = document.querySelectorAll("[data-generate-note]");
  buttons.forEach((b) => { if (b !== button) b.disabled = true; });
  setBusy(button, true, "Układamy Twój plan…");
  notes.forEach((n) => { n.textContent = "To może potrwać do minuty."; });
  try {
    const data = await api("/planit/generate", { method: "POST" });
    await load();
    if (data.error) {
      showAlert(planAlert, "error", "Nie udało się ułożyć planu. Spróbuj jeszcze raz.");
    } else {
      showAlert(planAlert, "success", newMealsMessage("Plan na nowy tydzień jest gotowy!"));
      sections.plan.scrollIntoView({ block: "start" });
    }
  } catch (err) {
    if (err.status === 401) return goToLogin("sesja");
    // 409: nowe nieocenione dania, 400: brak wolnego czasu – odświeżamy listę braków
    await load().catch(() => {});
    showAlert(planAlert, "error", err.message);
  } finally {
    generating = false;
    setBusy(button, false);
    buttons.forEach((b) => { b.disabled = !isReady(); });
    notes.forEach((n) => { n.textContent = ""; });
  }
}

for (const button of document.querySelectorAll("[data-generate]")) {
  button.addEventListener("click", () => generate(button));
}

async function init() {
  if (!getToken()) return goToLogin();
  renderNav("plan");
  try {
    await load();
  } catch (err) {
    if (err.status === 401) return goToLogin("sesja");
    showAlert(planAlert, "error", `Nie udało się wczytać planu. ${err.message}`);
  } finally {
    document.getElementById("loading").hidden = true;
  }
}

init();
