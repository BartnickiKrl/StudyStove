// Edytor lodówki: jedno pole = jeden produkt, „+” pod listą dodaje kolejne pole.
// „+” działa dopiero, gdy wszystkie pola są wypełnione, więc nie ma pustych pozycji.
// Używany w rejestracji i w profilu (zakładka „Lodówka”).

export function createFridgeEditor(root, items = [], { onChange } = {}) {
  root.classList.add("fridge");
  const list = document.createElement("ul");
  list.className = "fridge-list";
  list.setAttribute("aria-label", "Produkty w lodówce");
  const add = document.createElement("button");
  add.type = "button";
  add.className = "fridge-add";
  add.textContent = "+";
  add.title = "Dodaj kolejny produkt";
  add.setAttribute("aria-label", "Dodaj kolejny produkt");
  const hint = document.createElement("p");
  hint.className = "fridge-hint";
  hint.setAttribute("aria-live", "polite");
  root.replaceChildren(list, add, hint);

  const inputs = () => [...list.querySelectorAll("input")];
  const getValues = () => inputs().map((i) => i.value.trim()).filter(Boolean);

  function update() {
    const all = inputs();
    const hasEmpty = all.some((i) => !i.value.trim());
    add.disabled = hasEmpty;
    hint.textContent = hasEmpty && all.length ? "Wypełnij puste pole, żeby dodać kolejny produkt." : "";
    all.forEach((input, i) => {
      input.setAttribute("aria-label", `Produkt ${i + 1}`);
      input.closest("li").querySelector(".fridge-remove").setAttribute("aria-label", `Usuń produkt ${i + 1}`);
    });
  }

  function changed() {
    update();
    onChange?.();
  }

  function addRow(value = "", { focus = false } = {}) {
    const li = document.createElement("li");
    const input = document.createElement("input");
    input.type = "text";
    input.maxLength = 80;
    input.placeholder = "np. jajka 6 szt.";
    input.value = value;
    input.addEventListener("input", changed);
    input.addEventListener("keydown", (event) => {
      if (event.key !== "Enter") return;
      event.preventDefault(); // w formularzu rejestracji Enter nie wysyła formularza
      if (!add.disabled) add.click();
    });
    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "fridge-remove";
    remove.textContent = "×";
    remove.title = "Usuń produkt";
    remove.addEventListener("click", () => {
      const index = inputs().indexOf(input);
      li.remove();
      if (!inputs().length) addRow(); // zawsze co najmniej jedno pole do wpisania
      inputs()[Math.min(index, inputs().length - 1)]?.focus();
      changed();
    });
    li.append(input, remove);
    list.append(li);
    if (focus) input.focus();
    update();
  }

  function setValues(values) {
    list.replaceChildren();
    for (const value of values) addRow(value);
    if (!values.length) addRow();
    update();
  }

  add.addEventListener("click", () => {
    if (inputs().some((i) => !i.value.trim())) return;
    addRow("", { focus: true });
    changed();
  });

  setValues(items);
  return { getValues, setValues };
}
