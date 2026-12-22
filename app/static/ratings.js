// Fiszki dań z oceną 1–5 (gwiazdki). Używane w profilu (zakładka „Oceny dań”) i w „Mój plan”.

export const CATEGORY_LABELS = {
  makaron: "Makaron",
  ryz: "Ryż",
  kasze: "Kasze",
  zupa: "Zupa",
  salatka: "Sałatka",
  kanapka: "Kanapka",
  sniadanie: "Śniadanie",
  danie_miesne: "Danie mięsne",
  danie_rybne: "Danie rybne",
  danie_vegetarianska: "Danie wegetariańskie",
};
const COST_LABELS = { niski: "niski", sredni: "średni", wysoki: "wysoki" };
const TAGS = [["mieso", "mięso"], ["ryba", "ryba"], ["wege", "wege"], ["ostre", "ostre"]];

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

export const ratingText = (value) => (value ? `Twoja ocena: ${value}/5` : "Jeszcze nieocenione");

/**
 * Rząd 5 gwiazdek. Gwiazdka n od lewej = ocena n. Bez oceny wszystkie są szare.
 * Z onRate gwiazdki są przyciskami; bez – tylko pokazują ocenę.
 */
export function createStars(value, { onRate, label = "Ocena" } = {}) {
  const box = el("div", onRate ? "stars" : "stars stars-static");
  box.setAttribute("role", onRate ? "group" : "img");
  box.setAttribute("aria-label", onRate ? label : `${label}: ${value ? `${value} z 5` : "brak"}`);
  const stars = [];
  for (let n = 1; n <= 5; n++) {
    const star = el(onRate ? "button" : "span", "star", "★");
    if (onRate) {
      star.type = "button";
      star.setAttribute("aria-label", `${n} z 5`);
      star.addEventListener("click", () => onRate(n));
    } else {
      star.setAttribute("aria-hidden", "true");
    }
    stars.push(star);
    box.append(star);
  }
  box.setValue = (v) => {
    stars.forEach((star, i) => {
      star.classList.toggle("on", Boolean(v) && i < v);
      if (onRate) star.setAttribute("aria-pressed", String(v === i + 1));
    });
  };
  box.setValue(value);
  return box;
}

/** Fiszka dania w stylu kafelka „Jedzenie” z planu. */
export function createMealCard(meal, { onRate } = {}) {
  const card = el("article", "meal-card");
  card.id = `danie-${meal.id}`;
  card.dataset.mealId = meal.id;

  const head = el("div", "meal-card-head type-jedzenie");
  const title = el("h3", "", meal.nazwa);
  title.id = `danie-${meal.id}-nazwa`;
  card.setAttribute("aria-labelledby", title.id);
  head.append(title, el("p", "", CATEGORY_LABELS[meal.kategoria] ?? meal.kategoria));

  const body = el("div", "meal-card-body");
  const facts = el("dl", "meal-facts");
  for (const [term, value] of [
    ["Kalorie", meal.kalorie ? `${meal.kalorie} kcal / porcja` : "brak danych"],
    ["Przygotowanie", `${meal.czas_przygotowania} min`],
    ["Koszt", COST_LABELS[meal.koszt] ?? meal.koszt],
  ]) {
    const row = el("div");
    row.append(el("dt", "", term), el("dd", "", value));
    facts.append(row);
  }
  body.append(facts);
  const tags = TAGS.filter(([key]) => meal[key]).map(([, text]) => el("span", "meal-tag", text));
  if (tags.length) {
    const list = el("div", "meal-tags");
    list.append(...tags);
    body.append(list);
  }

  const foot = el("div", "meal-card-foot");
  const status = el("p", "meal-rating-text", ratingText(meal.ocena));
  status.setAttribute("aria-live", "polite");
  const stars = createStars(meal.ocena, { onRate, label: `Oceń: ${meal.nazwa}` });
  foot.append(stars, status);

  card.classList.toggle("unrated", !meal.ocena);
  card.append(head, body, foot);
  card.setRating = (value, text = ratingText(value)) => {
    stars.setValue(value);
    status.textContent = text;
    card.classList.toggle("unrated", !value);
  };
  return card;
}
