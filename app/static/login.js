import {
  api, getToken, setToken,
  renderProfileFields, readProfileValues,
  validateForm, setFieldError, clearErrorOnInput,
  showAlert, hideAlert, showApiError, setBusy,
} from "./common.js";
import { createFridgeEditor } from "./fridge.js";

// Zalogowany użytkownik nie musi widzieć tego ekranu
if (getToken()) location.replace("/plan");

const card = document.getElementById("auth-card");
const tabs = {
  login: document.getElementById("tab-login"),
  register: document.getElementById("tab-register"),
};
const panels = {
  login: document.getElementById("panel-login"),
  register: document.getElementById("panel-register"),
};
const loginForm = document.getElementById("login-form");
const registerForm = document.getElementById("register-form");
const loginAlert = panels.login.querySelector("[data-alert]");
const registerAlert = panels.register.querySelector("[data-alert]");

// ---------- Zakładki ----------
function showTab(name, { focus = false } = {}) {
  for (const key of Object.keys(tabs)) {
    const active = key === name;
    tabs[key].setAttribute("aria-selected", String(active));
    tabs[key].tabIndex = active ? 0 : -1;
    panels[key].hidden = !active;
  }
  card.classList.toggle("wide", name === "register");
  history.replaceState(null, "", name === "register" ? "#rejestracja" : location.pathname + location.search);
  if (focus) tabs[name].focus();
}

tabs.login.addEventListener("click", () => showTab("login"));
tabs.register.addEventListener("click", () => showTab("register"));
for (const tab of Object.values(tabs)) {
  tab.addEventListener("keydown", (event) => {
    if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
      showTab(tab === tabs.login ? "register" : "login", { focus: true });
    }
  });
}
for (const button of document.querySelectorAll("[data-goto]")) {
  button.addEventListener("click", () => showTab(button.dataset.goto, { focus: true }));
}

if (location.hash === "#rejestracja") showTab("register");

const info = new URLSearchParams(location.search).get("info");
if (info === "wylogowano") showAlert(loginAlert, "success", "Wylogowano. Do zobaczenia!");
if (info === "sesja") showAlert(loginAlert, "info", "Sesja wygasła. Zaloguj się ponownie.");

// ---------- Logowanie ----------
async function logIn(username, password, next = "/plan") {
  const data = await api("/auth/login", { method: "POST", form: { username, password } });
  setToken(data.access_token);
  location.replace(next);
}

clearErrorOnInput(loginForm);
loginForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  hideAlert(loginAlert);
  if (!validateForm(loginForm)) {
    showAlert(loginAlert, "error", "Uzupełnij wszystkie obowiązkowe pola.");
    loginForm.querySelector("[aria-invalid]")?.focus();
    return;
  }

  const button = loginForm.querySelector("[type=submit]");
  setBusy(button, true, "Logowanie…");
  try {
    await logIn(loginForm.elements.username.value.trim(), loginForm.elements.password.value);
  } catch (err) {
    showApiError(loginForm, loginAlert, err);
    setBusy(button, false);
  }
});

// ---------- Rejestracja ----------
let formReady = false;
const fridge = createFridgeEditor(document.getElementById("register-fridge"));
api("/users/options")
  .then((options) => {
    renderProfileFields(document.getElementById("register-profile-fields"), options);
    formReady = true;
  })
  .catch((err) => showAlert(registerAlert, "error", `Nie udało się wczytać formularza. ${err.message}`));

clearErrorOnInput(registerForm);
registerForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  hideAlert(registerAlert);
  if (!formReady) return;

  const { username, email, password, password_confirm } = registerForm.elements;
  let valid = validateForm(registerForm);
  if (password_confirm.value && password.value !== password_confirm.value) {
    setFieldError(registerForm, "password_confirm", "Hasła nie są takie same.");
    valid = false;
  }
  if (!valid) {
    showAlert(registerAlert, "error", "Uzupełnij poprawnie wszystkie obowiązkowe pola (oznaczone *).");
    registerForm.querySelector("[aria-invalid]")?.focus();
    return;
  }

  const button = registerForm.querySelector("[type=submit]");
  setBusy(button, true, "Zapisywanie…");
  try {
    await api("/users/", {
      method: "POST",
      json: {
        username: username.value.trim(),
        email: email.value.trim(),
        password: password.value,
        ...readProfileValues(registerForm),
        fridge_contents: fridge.getValues(),
      },
    });
  } catch (err) {
    showApiError(registerForm, registerAlert, err);
    setBusy(button, false);
    return;
  }

  // Konto utworzone – logujemy i przechodzimy do kroku 2: profil (oceny dań i wolny czas)
  try {
    await logIn(username.value.trim(), password.value, "/profile?start=1");
  } catch {
    setBusy(button, false);
    showTab("login");
    loginForm.elements.username.value = username.value.trim();
    showAlert(loginAlert, "success", "Konto zostało utworzone. Zaloguj się.");
  }
});
