// Wspólny kod ekranów: token sesji, wywołania API, formularz profilu i obsługa błędów.

// ---------- Token sesji ----------
const TOKEN_KEY = "studystove_token";

export const getToken = () => localStorage.getItem(TOKEN_KEY);
export const setToken = (token) => localStorage.setItem(TOKEN_KEY, token);
export const clearToken = () => localStorage.removeItem(TOKEN_KEY);

// ---------- API ----------
export class ApiError extends Error {
  constructor(status, detail) {
    super(
      typeof detail === "string"
        ? detail
        : status === 422
          ? "Popraw zaznaczone pola."
          : `Coś poszło nie tak (błąd ${status}). Spróbuj ponownie.`
    );
    this.status = status;
    this.detail = detail;
  }
}

/** json – body jako JSON, form – body jako formularz (wymagane przez /auth/login). */
export async function api(path, { method = "GET", json, form } = {}) {
  const headers = {};
  let body;
  if (json !== undefined) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(json);
  } else if (form) {
    body = new URLSearchParams(form);
  }
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;

  let res;
  try {
    res = await fetch(path, { method, headers, body });
  } catch {
    throw new ApiError(0, "Brak połączenia z serwerem. Spróbuj ponownie.");
  }
  if (res.status === 204) return null;
  const data = await res.json().catch(() => null);
  if (!res.ok) throw new ApiError(res.status, data?.detail);
  return data;
}

// ---------- Nawigacja i wylogowanie ----------
const BRAND = `
  <a class="brand" href="/">
    <svg class="brand-mark" viewBox="0 0 32 32" aria-hidden="true">
      <rect width="32" height="32" rx="8" fill="#c2410c"/>
      <path d="M9 16h14v4.5a4 4 0 0 1-4 4h-6a4 4 0 0 1-4-4z" fill="#fff"/>
      <path d="M7 16h18" stroke="#fff" stroke-width="2" stroke-linecap="round"/>
      <path d="M13.5 8.5c-1 1.2 1 2.3 0 3.5M18.5 8.5c-1 1.2 1 2.3 0 3.5" stroke="#fff" stroke-width="1.6" stroke-linecap="round" fill="none"/>
    </svg>
    <span>Study<b>Stove</b></span>
  </a>`;

/** Wypełnia <header data-nav>; active: "plan" | "profile" podświetla bieżącą stronę. */
export function renderNav(active = "") {
  const header = document.querySelector("[data-nav]");
  const link = (href, label, key) =>
    `<a class="nav-link${active === key ? " active" : ""}" href="${href}"${active === key ? ' aria-current="page"' : ""}>${label}</a>`;
  const links = getToken()
    ? link("/plan", "Mój plan", "plan") +
      link("/profile", "Profil", "profile") +
      `<button class="btn btn-secondary btn-sm" type="button" data-logout>Wyloguj się</button>`
    : `<a class="nav-link" href="/login">Zaloguj się</a>` +
      `<a class="btn btn-primary btn-sm" href="/login#rejestracja">Zarejestruj się</a>`;
  header.innerHTML = `<nav class="topbar-inner" aria-label="Główna nawigacja">${BRAND}<div class="nav-links">${links}</div></nav>`;
  header.querySelector("[data-logout]")?.addEventListener("click", (event) => logout(event.currentTarget));
}

export async function logout(button) {
  if (button) setBusy(button, true, "Wylogowywanie…");
  try {
    await api("/auth/logout", { method: "POST" });
  } catch {
    // Nawet jeśli serwer nie odpowie, token usuwamy lokalnie
  }
  clearToken();
  location.replace("/login?info=wylogowano");
}

/** Dla stron tylko dla zalogowanych: brak/nieważny token -> ekran logowania. */
export function goToLogin(info) {
  clearToken();
  location.replace(info ? `/login?info=${info}` : "/login");
}

// ---------- Etykiety wartości z enumów backendu ----------
const VALUE_LABELS = {
  mezczyzna: "Mężczyzna",
  kobieta: "Kobieta",
  zwiekszenie_wagi: "Zwiększenie wagi",
  utrzymanie_wagi: "Utrzymanie wagi",
  zmniejszenie_wagi: "Zmniejszenie wagi",
  standardowa: "Standardowa",
  wegetarianska: "Wegetariańska",
  weganska: "Wegańska",
  ketogeniczna: "Ketogeniczna",
  piekarnik: "Piekarnik",
  airfryer: "Airfryer",
  blender: "Blender",
  kuchenka: "Kuchenka",
  mikrofalowka: "Mikrofalówka",
  gluten: "Gluten",
  skorupiaki: "Skorupiaki",
  jajka: "Jajka",
  ryby: "Ryby",
  orzeszki_ziemne: "Orzeszki ziemne",
  soja: "Soja",
  laktoza: "Laktoza",
  orzechy: "Orzechy",
  seler: "Seler",
  gorczyca: "Gorczyca",
  sezam: "Sezam",
  siarczyny: "Siarczyny",
  lupiny: "Łubin",
  "mięczaki": "Mięczaki",
};

// Nowa wartość dodana w backendzie bez etykiety i tak się wyświetli (np. "nowa_dieta" -> "Nowa dieta")
export const labelFor = (value) =>
  VALUE_LABELS[value] ?? (value.charAt(0).toUpperCase() + value.slice(1)).replaceAll("_", " ");

// ---------- Pola profilu (wspólne dla rejestracji i edycji) ----------
// Zakresy odpowiadają walidacji w app/schemas/user.py (UserCreate / UserUpdate).
export const PROFILE_SECTIONS = [
  {
    title: "O Tobie",
    fields: [
      { name: "weight", label: "Waga", kind: "number", suffix: "kg", unitText: "w kilogramach", min: 30.1, max: 299.9, step: 0.1, required: true },
      { name: "height", label: "Wzrost", kind: "number", suffix: "cm", unitText: "w centymetrach", min: 100.1, max: 249.9, step: 0.1, required: true },
      { name: "age", label: "Wiek", kind: "number", suffix: "lat", unitText: "w latach", min: 13, max: 119, step: 1, required: true },
      { name: "gender", label: "Płeć", kind: "select", required: true },
    ],
  },
  {
    title: "Cel i nawyki",
    fields: [
      { name: "training_goal", label: "Cel", kind: "select", required: true },
      { name: "diet_type", label: "Rodzaj diety", kind: "select", required: true },
      { name: "workouts_per_week", label: "Treningi w tygodniu", kind: "number", min: 0, max: 14, step: 1, required: true },
      { name: "workout_duration", label: "Czas treningu", kind: "number", suffix: "min", unitText: "w minutach", min: 15, max: 300, step: 5, required: true },
      { name: "workout_commute", label: "Dojazd na trening", hint: "w jedną stronę", kind: "number", suffix: "min", unitText: "w minutach, w jedną stronę", min: 0, max: 180, step: 5, required: true },
      { name: "budget", label: "Budżet tygodniowy", kind: "number", suffix: "zł", unitText: "w złotych", min: 0, step: 0.01, required: true },
    ],
  },
  {
    title: "Kuchnia i preferencje",
    fields: [
      { name: "allergies", label: "Alergie", kind: "multi" },
      { name: "kitchen_equipment", label: "Sprzęt kuchenny, który masz", kind: "multi" },
      { name: "preferences", label: "Preferencje", kind: "list", hint: "oddziel przecinkami", placeholder: "np. kurczak, makaron, ostre" },
    ],
  },
];

const PROFILE_FIELDS = PROFILE_SECTIONS.flatMap((section) => section.fields);

const FIELD_LABELS = {
  username: "Nazwa użytkownika",
  email: "E-mail",
  password: "Hasło",
  password_confirm: "Powtórz hasło",
  ...Object.fromEntries(PROFILE_FIELDS.map((f) => [f.name, f.label])),
};

function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (value === undefined || value === false) continue;
    node.setAttribute(key, value === true ? "" : value);
  }
  node.append(...children);
  return node;
}

/** Buduje sekcje pól profilu; options to odpowiedź z GET /users/options. */
export function renderProfileFields(container, options) {
  container.replaceChildren(
    ...PROFILE_SECTIONS.map((section) =>
      el("fieldset", { class: "section" },
        el("legend", { class: "section-title" }, section.title),
        el("div", { class: "grid" }, ...section.fields.map((field) => renderField(field, options)))
      )
    )
  );
}

function renderField(field, options) {
  const id = `f-${field.name}`;
  const errorId = `${id}-error`;
  const error = el("p", { class: "field-error", id: errorId });

  if (field.kind === "multi") {
    const chips = el("div", { class: "chips" },
      ...(options[field.name] ?? []).map((value) =>
        el("label", { class: "chip" },
          el("input", { type: "checkbox", name: field.name, value }),
          el("span", {}, labelFor(value))
        )
      )
    );
    return el("fieldset", { class: "field field-wide", "data-field": field.name, "aria-describedby": errorId },
      el("legend", {}, field.label), chips, error);
  }

  const label = el("label", { for: id }, field.label);
  if (field.unitText) label.append(el("span", { class: "sr-only" }, ` (${field.unitText})`));
  if (field.required) label.append(" ", el("span", { class: "req", "aria-hidden": "true" }, "*"));
  if (field.hint) label.append(" ", el("span", { class: "hint" }, `(${field.hint})`));

  let control;
  if (field.kind === "select") {
    control = el("select", { id, name: field.name, required: field.required },
      el("option", { value: "" }, "Wybierz…"),
      ...(options[field.name] ?? []).map((value) => el("option", { value }, labelFor(value)))
    );
  } else if (field.kind === "number") {
    control = el("input", {
      id, name: field.name, type: "number", required: field.required,
      min: field.min, max: field.max, step: field.step,
      inputmode: field.step === 1 ? "numeric" : "decimal",
    });
  } else {
    control = el("input", { id, name: field.name, type: "text", placeholder: field.placeholder, autocomplete: "off" });
  }
  control.setAttribute("aria-describedby", errorId);

  const input = field.suffix
    ? el("div", { class: "input-wrap" }, control, el("span", { class: "suffix", "aria-hidden": "true" }, field.suffix))
    : control;
  const wide = field.kind === "list" ? " field-wide" : "";
  return el("div", { class: `field${wide}`, "data-field": field.name }, label, input, error);
}

/** Wartości pól profilu w formacie, który przyjmują UserCreate i UserUpdate. */
export function readProfileValues(form) {
  const data = {};
  for (const field of PROFILE_FIELDS) {
    if (field.kind === "multi") {
      data[field.name] = [...form.querySelectorAll(`input[name="${field.name}"]:checked`)].map((box) => box.value);
    } else {
      const value = form.elements[field.name].value.trim();
      // "list" wysyłamy jako tekst po przecinku – backend sam dzieli go na listę
      data[field.name] = field.kind === "number" ? Number(value) : value;
    }
  }
  return data;
}

export function fillProfileValues(form, user) {
  for (const field of PROFILE_FIELDS) {
    const value = user[field.name];
    if (field.kind === "multi") {
      for (const box of form.querySelectorAll(`input[name="${field.name}"]`)) {
        box.checked = (value ?? []).includes(box.value);
      }
    } else if (field.kind === "list") {
      form.elements[field.name].value = (value ?? []).join(", ");
    } else {
      form.elements[field.name].value = value ?? "";
    }
  }
}

// ---------- Walidacja i błędy ----------
function validationMessage(control) {
  if (!control.willValidate) return "";
  const v = control.validity;
  if (v.valueMissing) return "To pole jest wymagane.";
  if (v.badInput) return "Podaj poprawną liczbę.";
  if (v.typeMismatch && control.type === "email") return "Podaj poprawny adres e-mail.";
  if (v.rangeUnderflow) return `Najmniejsza dopuszczalna wartość to ${control.min}.`;
  if (v.rangeOverflow) return `Największa dopuszczalna wartość to ${control.max}.`;
  if (v.stepMismatch) {
    if (control.step === "1") return "Podaj liczbę całkowitą.";
    // czas w planie liczymy w kratkach po 5 minut
    if (Number(control.step) >= 1) return `Podaj wielokrotność ${control.step} (np. ${control.min || 0}, ${Number(control.min || 0) + Number(control.step)}, ${Number(control.min || 0) + 2 * Number(control.step)}).`;
    return `Podaj wartość z dokładnością do ${control.step}.`;
  }
  // tooShort przeglądarka zgłasza tylko po edycji pola, więc sprawdzamy ręcznie
  if (control.minLength > 0 && control.value.length < control.minLength) {
    return `Wpisz co najmniej ${control.minLength} znaków.`;
  }
  return v.valid ? "" : control.validationMessage;
}

/** Sprawdza wszystkie pola naraz, oznacza błędne i ustawia fokus na pierwszym z nich. */
export function validateForm(form) {
  clearErrors(form);
  let firstInvalid = null;
  for (const control of form.elements) {
    const message = validationMessage(control);
    if (!message) continue;
    setFieldError(form, control.name, message);
    firstInvalid ??= control;
  }
  firstInvalid?.focus();
  return !firstInvalid;
}

export function setFieldError(form, name, message) {
  const field = form.querySelector(`[data-field="${name}"]`);
  if (!field) return false;
  if (field.classList.contains("has-error")) return true; // zostawiamy pierwszy komunikat
  field.classList.add("has-error");
  field.querySelector(".field-error").textContent = message;
  for (const control of field.querySelectorAll("input, select")) control.setAttribute("aria-invalid", "true");
  return true;
}

function clearFieldError(field) {
  field.classList.remove("has-error");
  field.querySelector(".field-error").textContent = "";
  for (const control of field.querySelectorAll("[aria-invalid]")) control.removeAttribute("aria-invalid");
}

export function clearErrors(form) {
  for (const field of form.querySelectorAll(".has-error")) clearFieldError(field);
}

/** Błąd pola znika, gdy użytkownik zaczyna je poprawiać. */
export function clearErrorOnInput(form) {
  const handler = (event) => {
    const field = event.target.closest("[data-field]");
    if (field?.classList.contains("has-error")) clearFieldError(field);
  };
  form.addEventListener("input", handler);
  form.addEventListener("change", handler);
}

// Tłumaczenie błędów walidacji Pydantica (odpowiedź 422) na polski
function translateError(item) {
  const ctx = item.ctx ?? {};
  if (item.loc?.[1] === "email" && item.type === "value_error") return "Podaj poprawny adres e-mail.";
  switch (item.type) {
    case "missing": return "To pole jest wymagane.";
    case "greater_than": return `Wartość musi być większa niż ${ctx.gt}.`;
    case "greater_than_equal": return `Wartość musi wynosić co najmniej ${ctx.ge}.`;
    case "less_than": return `Wartość musi być mniejsza niż ${ctx.lt}.`;
    case "less_than_equal": return `Wartość może wynosić najwyżej ${ctx.le}.`;
    case "string_too_short": return `Wpisz co najmniej ${ctx.min_length} znaków.`;
    case "string_too_long": return `Wpisz najwyżej ${ctx.max_length} znaków.`;
    case "int_parsing":
    case "int_from_float": return "Podaj liczbę całkowitą.";
    case "float_parsing": return "Podaj liczbę.";
    case "enum": return "Wybierz wartość z listy.";
    case "multiple_of": return `Wartość musi być wielokrotnością ${ctx.multiple_of}.`;
    case "value_error": return item.msg.replace(/^Value error, /, "");
    default: return item.msg;
  }
}

export function showAlert(alertEl, type, message, items = []) {
  alertEl.className = `alert alert-${type}`;
  alertEl.setAttribute("role", type === "error" ? "alert" : "status");
  alertEl.replaceChildren(message);
  if (items.length) alertEl.append(el("ul", {}, ...items.map((text) => el("li", {}, text))));
  alertEl.hidden = false;
  alertEl.scrollIntoView({ block: "nearest" });
}

export function hideAlert(alertEl) {
  alertEl.hidden = true;
  alertEl.replaceChildren();
}

/** Błędy z API: 422 trafiają pod konkretne pola, reszta do komunikatu nad formularzem. */
export function showApiError(form, alertEl, err) {
  clearErrors(form);
  const general = [];
  if (Array.isArray(err.detail)) {
    for (const item of err.detail) {
      const name = item.loc?.[1];
      const message = translateError(item);
      const placed = typeof name === "string" && setFieldError(form, name, message);
      if (!placed) general.push(typeof name === "string" ? `${FIELD_LABELS[name] ?? name}: ${message}` : message);
    }
  }
  showAlert(alertEl, "error", err.message, general);
  form.querySelector(".has-error input, .has-error select")?.focus();
}

export function setBusy(button, busy, busyText) {
  if (busy) {
    button.dataset.label = button.textContent;
    button.textContent = busyText;
    button.disabled = true;
  } else {
    button.textContent = button.dataset.label ?? button.textContent;
    button.disabled = false;
  }
}
