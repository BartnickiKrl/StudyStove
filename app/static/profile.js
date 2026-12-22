import {
  api, getToken, goToLogin, renderNav,
  renderProfileFields, readProfileValues, fillProfileValues,
  validateForm, clearErrors, clearErrorOnInput,
  showAlert, hideAlert, showApiError, setBusy,
} from "./common.js";
import { createMealCard, ratingText } from "./ratings.js";
import { DAYS, DAY_NAME, fmt, createFreeTimeEditor } from "./schedule.js";
import { createFridgeEditor } from "./fridge.js";

const form = document.getElementById("profile-form");
const alertEl = document.querySelector("#panel-dane [data-alert]");
const ratingsAlert = document.querySelector('[data-alert="ratings"]');
const loading = document.getElementById("loading");
let currentUser = null;

function showUser(user) {
  currentUser = user;
  document.getElementById("profile-username").textContent = user.username;
  document.getElementById("profile-email").textContent = user.email;
  document.getElementById("avatar").textContent = user.username.charAt(0).toUpperCase();
  fillProfileValues(form, user);
}

// ---------- Zakładki: Dane personalne / Oceny dań / Wolny czas ----------
const TAB_HASH = { dane: "", oceny: "#oceny", czas: "#wolny-czas", lodowka: "#lodowka" };
const tabs = {
  dane: document.getElementById("tab-dane"),
  oceny: document.getElementById("tab-oceny"),
  czas: document.getElementById("tab-czas"),
  lodowka: document.getElementById("tab-lodowka"),
};
const panels = {
  dane: document.getElementById("panel-dane"),
  oceny: document.getElementById("panel-oceny"),
  czas: document.getElementById("panel-czas"),
  lodowka: document.getElementById("panel-lodowka"),
};
const TAB_NAMES = Object.keys(tabs);

function showTab(name, { focus = false } = {}) {
  for (const key of TAB_NAMES) {
    const active = key === name;
    tabs[key].setAttribute("aria-selected", String(active));
    tabs[key].tabIndex = active ? 0 : -1;
    panels[key].hidden = !active;
  }
  const hash = TAB_HASH[name];
  if (!(hash && location.hash.startsWith(hash))) {
    history.replaceState(null, "", location.pathname + location.search + hash);
  }
  if (name === "czas") showEditor(); // siatkę budujemy dopiero, gdy jest widoczna (przewijanie)
  if (focus) tabs[name].focus();
}

for (const [name, tab] of Object.entries(tabs)) {
  tab.addEventListener("click", () => showTab(name));
  tab.addEventListener("keydown", (event) => {
    const step = { ArrowLeft: -1, ArrowRight: 1 }[event.key];
    if (!step) return;
    const next = TAB_NAMES[(TAB_NAMES.indexOf(name) + step + TAB_NAMES.length) % TAB_NAMES.length];
    showTab(next, { focus: true });
  });
}

// ---------- Wolny czas ----------
const freeAlert = document.querySelector('[data-alert="free"]');
const freeSaveBtn = document.getElementById("free-save-btn");
const summary = document.getElementById("summary");
let savedIntervals = [];
let editor = null;
let freeUnsaved = false; // zaznaczenie zmienione, ale niezapisane

function renderFreeBadge() {
  document.getElementById("free-badge").hidden = savedIntervals.length > 0;
  tabs.czas.title = savedIntervals.length ? "" : "Nie zaznaczono jeszcze wolnego czasu";
}

function renderSummary() {
  const intervals = editor.getIntervals();
  freeSaveBtn.disabled = !freeUnsaved || !intervals.length;
  if (!intervals.length) {
    summary.innerHTML = '<li class="muted">Nic jeszcze nie zaznaczono.</li>';
    return;
  }
  summary.replaceChildren(...DAYS.filter(([day]) => intervals.some((i) => i.day_of_week === day)).map(([day]) => {
    const li = document.createElement("li");
    const name = document.createElement("b");
    name.textContent = DAY_NAME[day];
    const ranges = intervals.filter((i) => i.day_of_week === day).map((i) => `${fmt(i.start_min)}–${fmt(i.end_min)}`);
    li.append(name, ranges.join(", "));
    return li;
  }));
}

function buildEditor() {
  editor = createFreeTimeEditor(document.getElementById("editor"), savedIntervals, {
    onChange: () => {
      freeUnsaved = true;
      hideAlert(freeAlert);
      renderSummary();
    },
  });
  freeUnsaved = false;
  renderSummary();
}

function showEditor() {
  if (!editor) buildEditor();
}

freeSaveBtn.addEventListener("click", async () => {
  const intervals = editor.getIntervals();
  if (!intervals.length) {
    showAlert(freeAlert, "error", "Zaznacz przynajmniej jeden przedział wolnego czasu.");
    return;
  }
  setBusy(freeSaveBtn, true, "Zapisywanie…");
  try {
    const data = await api("/planit/free-time", { method: "PUT", json: { intervals } });
    savedIntervals = data.intervals;
    freeUnsaved = false;
    renderFreeBadge();
    showAlert(freeAlert, "success", "Zapisano wolny czas.");
  } catch (err) {
    if (err.status === 401) return goToLogin("sesja");
    showAlert(freeAlert, "error", `Nie udało się zapisać wolnego czasu. ${err.message}`);
  } finally {
    setBusy(freeSaveBtn, false);
    renderSummary();
    renderWelcome();
  }
});

document.getElementById("free-reset-btn").addEventListener("click", () => {
  hideAlert(freeAlert);
  buildEditor();
});
document.getElementById("clear-btn").addEventListener("click", () => editor?.clear());

// ---------- Lodówka ----------
const fridgeSaveBtn = document.getElementById("fridge-save-btn");
const fridgeAlert = document.querySelector('[data-alert="fridge"]');
let savedFridge = [];
const fridge = createFridgeEditor(document.getElementById("fridge-editor"), [], {
  onChange: () => {
    hideAlert(fridgeAlert);
    updateFridgeSave();
  },
});
const fridgeUnsaved = () => JSON.stringify(fridge.getValues()) !== JSON.stringify(savedFridge);

function updateFridgeSave() {
  fridgeSaveBtn.disabled = !fridgeUnsaved();
}

function renderFridge(items) {
  fridge.setValues(items);
  updateFridgeSave();
}

function renderFridgeCount() {
  const count = document.getElementById("fridge-count");
  count.hidden = !savedFridge.length;
  count.textContent = savedFridge.length;
  count.title = `Produkty w lodówce: ${savedFridge.length}`;
}

fridgeSaveBtn.addEventListener("click", async () => {
  setBusy(fridgeSaveBtn, true, "Zapisywanie…");
  try {
    const user = await api("/users/me", { method: "PATCH", json: { fridge_contents: fridge.getValues() } });
    savedFridge = user.fridge_contents;
    currentUser = user;
    renderFridge(savedFridge);
    renderFridgeCount();
    showAlert(fridgeAlert, "success", savedFridge.length ? "Zapisano zawartość lodówki." : "Lodówka jest pusta – zapisano.");
  } catch (err) {
    if (err.status === 401) return goToLogin("sesja");
    showAlert(fridgeAlert, "error", `Nie udało się zapisać lodówki. ${err.message}`);
  } finally {
    setBusy(fridgeSaveBtn, false);
    updateFridgeSave();
  }
});

document.getElementById("fridge-reset-btn").addEventListener("click", () => {
  hideAlert(fridgeAlert);
  renderFridge(savedFridge);
});

window.addEventListener("beforeunload", (event) => {
  if (freeUnsaved || fridgeUnsaved()) event.preventDefault();
});

// ---------- Powitanie po rejestracji: co jeszcze zostało do uzupełnienia ----------
const isStart = new URLSearchParams(location.search).has("start");

function renderWelcome() {
  if (!isStart) return;
  const welcome = document.querySelector('[data-alert="welcome"]');
  const unrated = meals.filter((m) => !m.ocena).length;
  const todo = [];
  if (unrated) todo.push(`Oceń dania w zakładce „Oceny dań” (zostało: ${unrated}).`);
  if (!savedIntervals.length) todo.push("Zaznacz swój wolny czas w zakładce „Wolny czas”.");
  if (todo.length) {
    showAlert(welcome, "info", "Konto gotowe! Zanim ułożymy Ci plan, uzupełnij jeszcze:", todo);
  } else {
    const box = document.createElement("span");
    const link = document.createElement("a");
    link.href = "/plan";
    link.className = "link-inline";
    link.textContent = "Przejdź do „Mój plan”";
    box.append("Wszystko gotowe! ", link, " i kliknij PlanIT.");
    showAlert(welcome, "success", box);
  }
}

// ---------- Oceny dań ----------
let meals = [];

function renderRatingsSummary() {
  const unrated = meals.filter((m) => !m.ocena).length;
  const badge = document.getElementById("unrated-badge");
  badge.hidden = !unrated;
  badge.textContent = unrated;
  badge.title = `Nieocenione dania: ${unrated}`;
  document.getElementById("ratings-summary").textContent = !meals.length
    ? ""
    : unrated
      ? `Do oceny zostało: ${unrated} z ${meals.length}.`
      : `Wszystkie dania są ocenione (${meals.length}).`;
  renderWelcome();
}

async function rate(meal, card, value) {
  const previous = meal.ocena;
  meal.ocena = value; // od razu pokazujemy nową ocenę
  card.setRating(value, "Zapisywanie…");
  hideAlert(ratingsAlert);
  try {
    const saved = await api(`/ratings/${meal.id}`, { method: "PUT", json: { ocena: value } });
    meal.ocena = saved.ocena;
    card.setRating(saved.ocena, `${ratingText(saved.ocena)} · zapisano`);
  } catch (err) {
    if (err.status === 401) return goToLogin("sesja");
    meal.ocena = previous;
    card.setRating(previous);
    showAlert(ratingsAlert, "error", `Nie udało się zapisać oceny dania „${meal.nazwa}”. ${err.message}`);
  }
  renderRatingsSummary();
}

function renderMeals() {
  const grid = document.getElementById("meal-grid");
  if (!meals.length) {
    grid.innerHTML = '<p class="empty">Nie masz jeszcze żadnych dań.</p>';
    return;
  }
  grid.replaceChildren(...meals.map((meal) => {
    const card = createMealCard(meal, { onRate: (value) => rate(meal, card, value) });
    return card;
  }));
  renderRatingsSummary();
}

// #oceny-12 -> zakładka ocen i podświetlona fiszka dania 12 (link z „Mój plan”), #wolny-czas -> wolny czas
function openFromHash() {
  if (location.hash === "#wolny-czas") return showTab("czas");
  if (location.hash === "#lodowka") return showTab("lodowka");
  const match = location.hash.match(/^#oceny(?:-(\d+))?$/);
  if (!match) return;
  showTab("oceny");
  const card = match[1] && document.getElementById(`danie-${match[1]}`);
  if (card) {
    card.classList.add("highlight");
    card.scrollIntoView({ block: "center" });
    card.querySelector(".star")?.focus({ preventScroll: true });
  }
}

window.addEventListener("hashchange", openFromHash);

async function init() {
  if (!getToken()) return goToLogin();
  renderNav("profile");
  try {
    const [options, user, rated, free] = await Promise.all([
      api("/users/options"), api("/users/me"), api("/ratings"), api("/planit/free-time"),
    ]);
    renderProfileFields(document.getElementById("profile-fields"), options);
    showUser(user);
    meals = rated;
    savedIntervals = free.intervals;
    savedFridge = user.fridge_contents ?? [];
    renderFridge(savedFridge);
    renderFridgeCount();
    renderMeals();
    renderFreeBadge();
    loading.hidden = true;
    document.getElementById("profile").hidden = false;
    if (isStart) {
      document.getElementById("step").hidden = false;
      renderWelcome();
      if (!location.hash) showTab(meals.some((m) => !m.ocena) ? "oceny" : "czas");
    }
    openFromHash();
  } catch (err) {
    if (err.status === 401) return goToLogin("sesja");
    loading.textContent = `Nie udało się wczytać profilu. ${err.message}`;
  }
}

// ---------- Edycja profilu ----------
clearErrorOnInput(form);
form.addEventListener("submit", async (event) => {
  event.preventDefault();
  hideAlert(alertEl);
  if (!validateForm(form)) {
    showAlert(alertEl, "error", "Uzupełnij poprawnie wszystkie obowiązkowe pola (oznaczone *).");
    form.querySelector("[aria-invalid]")?.focus();
    return;
  }

  const button = form.querySelector("[type=submit]");
  setBusy(button, true, "Zapisywanie…");
  try {
    const user = await api("/users/me", { method: "PATCH", json: readProfileValues(form) });
    showUser(user);
    showAlert(alertEl, "success", "Zapisano zmiany w profilu.");
  } catch (err) {
    if (err.status === 401) return goToLogin("sesja");
    showApiError(form, alertEl, err);
  } finally {
    setBusy(button, false);
  }
});

document.getElementById("reset-btn").addEventListener("click", () => {
  clearErrors(form);
  hideAlert(alertEl);
  fillProfileValues(form, currentUser);
});

init();
