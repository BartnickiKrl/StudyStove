// Siatka tygodnia: edytor wolnego czasu (kafelki po 5 min) i podgląd planu (kolorowe bloki).

export const DAYS = [
  ["MON", "Pon", "Poniedziałek"], ["TUE", "Wt", "Wtorek"], ["WED", "Śr", "Środa"],
  ["THU", "Czw", "Czwartek"], ["FRI", "Pt", "Piątek"], ["SAT", "Sob", "Sobota"], ["SUN", "Nd", "Niedziela"],
];
export const DAY_NAME = Object.fromEntries(DAYS.map(([key, , name]) => [key, name]));

const STEP = 5;                 // minut na kafelek
const ROWS = 1440 / STEP;       // 288 kafelków na dobę
const ROW_H = 7;                // px na kafelek -> 84 px na godzinę

export const fmt = (m) => `${String(Math.floor(m / 60)).padStart(2, "0")}:${String(m % 60).padStart(2, "0")}`;

function div(className, text) {
  const node = document.createElement("div");
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

/** Wspólny szkielet: nagłówki dni, kolumna godzin i 7 kolumn dni. */
function buildScaffold(container) {
  container.replaceChildren();
  container.classList.add("week");
  const scroller = div("week-scroll");
  const grid = div("week-grid");
  grid.style.setProperty("--row-h", `${ROW_H}px`);
  grid.style.setProperty("--day-h", `${ROWS * ROW_H}px`);

  grid.append(div("week-head week-corner"));
  for (const [, short, name] of DAYS) {
    const head = div("week-head", short);
    head.title = name;
    grid.append(head);
  }

  const hours = div("week-hours");
  for (let h = 1; h < 24; h++) {
    const label = div("week-hour", `${String(h).padStart(2, "0")}:00`);
    label.style.top = `${h * 12 * ROW_H}px`;
    hours.append(label);
  }
  grid.append(hours);

  const cols = {};
  for (const [key, , name] of DAYS) {
    const col = div("week-col");
    col.dataset.day = key;
    col.setAttribute("aria-label", name);
    cols[key] = col;
    grid.append(col);
  }
  scroller.append(grid);
  container.append(scroller);

  return {
    cols,
    scroller,
    scrollToMinute(minute) {
      scroller.scrollTop = Math.max(0, (minute / STEP) * ROW_H - 12);
    },
  };
}

// ---------- Edytor wolnego czasu ----------
export function createFreeTimeEditor(container, intervals = [], { onChange } = {}) {
  const { cols, scroller, scrollToMinute } = buildScaffold(container);
  container.classList.add("week-editor");
  const selected = Object.fromEntries(DAYS.map(([key]) => [key, new Uint8Array(ROWS)]));
  const cells = {};
  let drag = null; // aktualne przeciąganie: { day, anchor, current, add, y }

  for (const { day_of_week: day, start_min: start, end_min: end } of intervals) {
    for (let i = Math.floor(start / STEP); i < Math.ceil(end / STEP); i++) selected[day][i] = 1;
  }

  for (const [key] of DAYS) {
    const col = cols[key];
    cells[key] = Array.from({ length: ROWS }, () => col.appendChild(div("week-cell")));
    col.append(div("week-labels"));
    paint(key);
    col.addEventListener("pointerdown", (event) => startDrag(event, key));
  }

  // --- przeciąganie ---
  function rowAt(day, clientY) {
    const rect = cols[day].getBoundingClientRect();
    return Math.min(ROWS - 1, Math.max(0, Math.floor((clientY - rect.top) / ROW_H)));
  }

  function startDrag(event, day) {
    if (event.button !== 0) return;
    event.preventDefault();
    const row = rowAt(day, event.clientY);
    // Start na zaznaczonym kafelku = usuwanie, na pustym = zaznaczanie
    drag = { day, anchor: row, current: row, add: !selected[day][row], y: event.clientY, pointerId: event.pointerId };
    cols[day].setPointerCapture(event.pointerId);
    cols[day].addEventListener("pointermove", moveDrag);
    cols[day].addEventListener("pointerup", endDrag);
    cols[day].addEventListener("pointercancel", endDrag);
    paint(day);
    requestAnimationFrame(autoScroll);
  }

  function moveDrag(event) {
    if (!drag) return;
    drag.y = event.clientY;
    const row = rowAt(drag.day, event.clientY);
    if (row !== drag.current) {
      drag.current = row;
      paint(drag.day);
    }
  }

  // Przewijanie, gdy kursor jest przy górnej lub dolnej krawędzi siatki
  function autoScroll() {
    if (!drag) return;
    const rect = scroller.getBoundingClientRect();
    const edge = 36;
    let delta = 0;
    if (drag.y < rect.top + edge + 32) delta = -10;
    else if (drag.y > rect.bottom - edge) delta = 10;
    if (delta) {
      scroller.scrollTop += delta;
      const row = rowAt(drag.day, drag.y);
      if (row !== drag.current) {
        drag.current = row;
        paint(drag.day);
      }
    }
    requestAnimationFrame(autoScroll);
  }

  function endDrag(event) {
    if (!drag) return;
    const { day, anchor, current, add } = drag;
    const col = cols[day];
    col.removeEventListener("pointermove", moveDrag);
    col.removeEventListener("pointerup", endDrag);
    col.removeEventListener("pointercancel", endDrag);
    if (col.hasPointerCapture(event.pointerId)) col.releasePointerCapture(event.pointerId);
    drag = null;
    if (event.type === "pointerup") {
      for (let i = Math.min(anchor, current); i <= Math.max(anchor, current); i++) selected[day][i] = add ? 1 : 0;
      onChange?.();
    }
    paint(day);
  }

  // --- rysowanie ---
  function paint(day) {
    const sel = selected[day];
    const inDrag = drag && drag.day === day;
    const lo = inDrag ? Math.min(drag.anchor, drag.current) : -1;
    const hi = inDrag ? Math.max(drag.anchor, drag.current) : -1;
    cells[day].forEach((cell, i) => {
      const preview = i >= lo && i <= hi;
      cell.classList.toggle("on", Boolean(sel[i]) && !(preview && !drag.add));
      cell.classList.toggle("preview-add", preview && drag.add);
      cell.classList.toggle("preview-remove", preview && !drag.add && Boolean(sel[i]));
    });
    // Etykiety z granicami przedziałów
    const labels = cols[day].querySelector(".week-labels");
    labels.replaceChildren(...rangesOf(day).filter(([s, e]) => e - s >= 30).map(([s, e]) => {
      const label = div("week-range-label", `${fmt(s)}–${fmt(e)}`);
      label.style.top = `${(s / STEP) * ROW_H}px`;
      label.style.height = `${((e - s) / STEP) * ROW_H}px`;
      return label;
    }));
  }

  function rangesOf(day) {
    const sel = selected[day];
    const ranges = [];
    for (let i = 0; i < ROWS; i++) {
      if (!sel[i]) continue;
      const start = i;
      while (i < ROWS && sel[i]) i++;
      ranges.push([start * STEP, i * STEP]);
    }
    return ranges;
  }

  scrollToMinute(intervals.length ? Math.min(...intervals.map((i) => i.start_min)) : 7 * 60);

  return {
    /** Graniczne godziny każdego zaznaczonego przedziału: [{day_of_week, start_min, end_min}] */
    getIntervals() {
      return DAYS.flatMap(([day]) =>
        rangesOf(day).map(([start, end]) => ({ day_of_week: day, start_min: start, end_min: end })));
    },
    clear() {
      for (const [day] of DAYS) {
        selected[day].fill(0);
        paint(day);
      }
      onChange?.();
    },
  };
}

// ---------- Podgląd planu ----------
export const ACTIVITY_LABELS = {
  gotowanie: "Gotowanie",
  zakupy: "Zakupy",
  trening: "Trening",
  jedzenie: "Jedzenie",
  wolny: "Wolny czas",
};

export const kcal = (value) => `${value} kcal`;

// Krótki opis na kafelku: nazwa dania (+ kalorie porcji) przy gotowaniu i jedzeniu
export function slotDetail(slot) {
  if (!["gotowanie", "jedzenie"].includes(slot.activity_type) || !slot.meal_nazwa) return "";
  return slot.kalorie ? `${slot.meal_nazwa} · ${kcal(slot.kalorie)}` : slot.meal_nazwa;
}

export function createPlanView(container, slots, { onSelect } = {}) {
  const { cols, scrollToMinute } = buildScaffold(container);
  container.classList.add("week-view");
  const blocks = new Map();

  for (const slot of slots) {
    const col = cols[slot.day_of_week];
    if (!col) continue;
    const block = document.createElement("button");
    block.type = "button";
    block.className = `week-block type-${slot.activity_type}`;
    block.style.top = `${(slot.start_min / STEP) * ROW_H}px`;
    block.style.height = `${Math.max(((slot.end_min - slot.start_min) / STEP) * ROW_H, ROW_H)}px`;
    const title = ACTIVITY_LABELS[slot.activity_type] ?? slot.activity_type;
    const detail = slotDetail(slot);
    // Jedzenie w wolnym czasie leży na prawej połowie, żeby nie zasłaniać wolnego slotu pod spodem
    if (slot.activity_type === "jedzenie" && slots.some((o) => o !== slot && o.day_of_week === slot.day_of_week
        && o.activity_type !== "jedzenie" && o.start_min < slot.end_min && slot.start_min < o.end_min)) {
      block.classList.add("week-block-side");
    }
    block.setAttribute(
      "aria-label",
      `${DAY_NAME[slot.day_of_week]} ${slot.start}–${slot.end}: ${title}${detail ? `, ${detail}` : ""}`
    );
    block.title = `${title} ${slot.start}–${slot.end}${detail ? `\n${detail}` : ""}`;
    block.append(div("week-block-title", title));
    // Kalorie zaraz pod tytułem, żeby było je widać nawet na krótkim kafelku jedzenia
    if (detail && slot.kalorie) block.append(div("week-block-kcal", kcal(slot.kalorie)));
    block.append(div("week-block-time", `${slot.start}–${slot.end}`));
    if (detail) block.append(div("week-block-detail", slot.meal_nazwa));
    block.addEventListener("click", () => {
      container.querySelector(".week-block.selected")?.classList.remove("selected");
      block.classList.add("selected");
      onSelect?.(slot);
    });
    col.append(block);
    blocks.set(slot, block);
  }

  // Przewiń do pierwszej zaplanowanej aktywności (a gdy ich brak – do pierwszego wolnego czasu)
  const planned = slots.filter((s) => s.activity_type !== "wolny");
  const focus = planned.length ? planned : slots;
  scrollToMinute(focus.length ? Math.min(...focus.map((s) => s.start_min)) : 7 * 60);

  return {
    // Zaznacza slot na siatce i otwiera jego szczegóły (np. przejście z jedzenia do gotowania)
    select(slot) {
      const block = blocks.get(slot);
      if (!block) return;
      block.scrollIntoView({ block: "nearest" });
      block.focus();
      block.click();
    },
  };
}
