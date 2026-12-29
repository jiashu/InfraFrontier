"use strict";
const sections = JSON.parse(document.getElementById("catalog").textContent);
const field = document.getElementById("search");
const language = document.getElementById("filter");
const results = document.getElementById("matches");

function search() {
  const terms = field.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
  results.replaceChildren();
  const hits = terms.length ? sections.filter(([lang, url, title, body]) => {
    const text = (title + " " + body).toLowerCase();
    return (!language.value || language.value === lang) && terms.every(term => text.includes(term));
  }) : [];
  document.getElementById("count").textContent = terms.length ? "Matches / 匹配章节 " + hits.length : "";
  for (const [lang, url, title, body] of hits) {
    const item = document.createElement("li");
    const link = document.createElement("a");
    link.href = url;
    link.lang = lang;
    link.textContent = title;
    const start = Math.max(0, body.toLowerCase().indexOf(terms[0]) - 45);
    const preview = document.createElement("div");
    preview.lang = lang;
    preview.textContent = (start ? "…" : "") + body.slice(start, start + 155) + (body.length > start + 155 ? "…" : "");
    item.append(link, preview);
    results.append(item);
  }
}
field.addEventListener("input", search);
language.addEventListener("change", search);
search();
