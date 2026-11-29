function text(id, value) {
  document.getElementById(id).textContent = value || "Not verified in the latest review.";
}

function sourceLinks(items, className = "") {
  const box = document.createElement("div");
  if (className) box.className = className;
  for (const source of (items || [])) {
    if (!source || typeof source.label !== "string" || typeof source.url !== "string" || !source.url.startsWith("https://")) continue;
    const link = document.createElement("a");
    link.href = source.url;
    link.textContent = source.label;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    box.append(link);
  }
  return box;
}

function renderCard(title, heading, detail, sources) {
  const card = document.createElement("article");
  const label = document.createElement("small");
  label.textContent = title;
  const h3 = document.createElement("h3");
  h3.textContent = heading || "Not verified";
  const p = document.createElement("p");
  p.textContent = detail || "No current public information could be verified.";
  card.append(label, h3, p, sourceLinks(sources));
  return card;
}

function renderPresident(president) {
  const card = renderCard("U.S. PRESIDENT", president.name, president.detail, president.sources);
  const commentary = document.createElement("div");
  commentary.className = "president-commentary";
  const label = document.createElement("span");
  label.className = "editorial-label";
  label.textContent = "Editorial commentary";
  const phrase = document.createElement("span");
  phrase.textContent = "The Person Directly Responsible:";
  commentary.append(label, phrase);
  card.insertBefore(commentary, card.querySelector("h3"));
  const note = document.createElement("div");
  note.className = "president-editorial-note";
  const noteLabel = document.createElement("span");
  noteLabel.className = "editorial-label";
  noteLabel.textContent = "Editorial commentary";
  const noteText = document.createElement("span");
  noteText.textContent = "owned and paid for by Israel, All Rights Reserved.";
  note.append(noteLabel, noteText);
  card.insertBefore(note, card.lastElementChild);
  return card;
}

function renderWarNews(news) {
  const verified = news && news.headline && news.detail && Array.isArray(news.sources) &&
    news.sources.some(source => typeof source.url === "string" && source.url.startsWith("https://"));
  const card = renderCard(
    verified && news.is_breaking ? "BREAKING NEWS" : "LATEST WAR NEWS",
    verified ? news.headline : "No verified new development",
    verified ? news.detail : "No new conflict-related report could be verified for this edition.",
    verified ? news.sources : []
  );
  card.classList.add("war-news");
  return card;
}

function render(data) {
  const date = document.getElementById("edition-date");
  date.dateTime = data.edition_date;
  date.textContent = new Date(`${data.edition_date}T12:00:00`).toLocaleDateString("en-US", {year:"numeric", month:"long", day:"numeric", timeZone:"America/Detroit"});
  const passageLines = (data.passage.headline || "Status unavailable").split(" ");
  const headline = document.getElementById("passage-headline");
  headline.replaceChildren(document.createTextNode(passageLines[0] || "Status"));
  if (passageLines.length > 1) {
    headline.append(document.createElement("br"));
    headline.append(document.createTextNode(passageLines.slice(1).join(" ")));
  }
  const period = document.createElement("span");
  period.textContent = ".";
  headline.append(period);
  text("passage-summary", data.passage.summary);
  document.getElementById("passage-sources").replaceWith(sourceLinks(data.passage.sources, "source-list"));

  const cards = document.getElementById("status-cards");
  cards.replaceChildren(
    /^(?:DEFCON\s*)?[1-5]$/i.test(String(data.defcon?.status || "").trim())
      ? renderCard("U.S. DEFCON", data.defcon.status, data.defcon.detail, data.defcon.sources)
      : renderWarNews(data.breaking_news),
    renderPresident(data.president),
    renderCard("MARITIME THREAT", data.threat.level, data.threat.detail, data.threat.sources)
  );
  text("diplomacy-intro", data.diplomacy.intro);
  const dl = document.getElementById("diplomacy-positions");
  dl.replaceChildren();
  for (const item of data.diplomacy.positions || []) {
    const dt = document.createElement("dt");
    dt.textContent = item.party;
    const dd = document.createElement("dd");
    dd.textContent = item.update;
    dl.append(dt, dd);
  }
  document.getElementById("diplomacy-sources").replaceWith(sourceLinks(data.diplomacy.sources, "source-list"));
  text("trade-intro", data.trade.intro);
  const measures = document.getElementById("trade-measures");
  measures.replaceChildren();
  for (const item of data.trade.measures || []) {
    const article = document.createElement("article");
    const label = document.createElement("small");
    label.textContent = item.label;
    const h3 = document.createElement("h3");
    h3.textContent = item.rate;
    const p = document.createElement("p");
    p.textContent = item.detail;
    article.append(label, h3, p, sourceLinks(item.sources));
    measures.append(article);
  }
}

fetch("site-data.json", {cache:"no-store"})
  .then(response => {
    if (!response.ok) throw new Error(`Brief data unavailable (${response.status})`);
    return response.json();
  })
  .then(render)
  .catch(error => {
    console.error(error);
    text("passage-summary", "The latest brief could not be loaded. Please try again later.");
  });
