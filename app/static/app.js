const EN_MONTHS = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
];

const form = document.getElementById("cert-form");
const monthSelect = document.getElementById("month");
const yearInput = document.getElementById("year");
const datePreview = document.getElementById("date-preview");
const outputFolderInput = document.getElementById("output_folder");
const browseBtn = document.getElementById("browse-btn");
const generateBtn = document.getElementById("generate-btn");
const resultPanel = document.getElementById("result-panel");
const recipientsList = document.getElementById("recipients-list");
const addRecipientBtn = document.getElementById("add-recipient-btn");

let recipientRowCounter = 0;

function addRecipientRow(nameUk = "", nameEn = "") {
    recipientRowCounter += 1;
    const rowId = `recipient-${recipientRowCounter}`;
    const row = document.createElement("div");
    row.className = "recipient-row";
    row.dataset.rowId = rowId;
    row.innerHTML = `
        <input type="text" class="recipient-name-uk" placeholder="Коваль Марія" value="${escapeHtmlAttr(nameUk)}" required>
        <input type="text" class="recipient-name-en" placeholder="Залиште порожнім для автотранслітерації" value="${escapeHtmlAttr(nameEn)}">
        <button type="button" class="btn-remove-recipient" title="Видалити отримувача">&times;</button>
    `;
    recipientsList.appendChild(row);
    row.querySelector(".btn-remove-recipient").addEventListener("click", () => {
        if (recipientsList.children.length > 1) {
            row.remove();
        } else {
            row.querySelector(".recipient-name-uk").value = "";
            row.querySelector(".recipient-name-en").value = "";
        }
    });
}

function escapeHtmlAttr(str) {
    const div = document.createElement("div");
    div.textContent = str;
    return div.innerHTML.replace(/"/g, "&quot;");
}

function collectRecipients() {
    return Array.from(recipientsList.querySelectorAll(".recipient-row")).map((row) => ({
        name_uk: row.querySelector(".recipient-name-uk").value.trim(),
        name_en: row.querySelector(".recipient-name-en").value.trim(),
    }));
}

addRecipientBtn.addEventListener("click", () => addRecipientRow());
addRecipientRow();


function updateDatePreview() {
    const monthIdx = parseInt(monthSelect.value, 10) - 1;
    const monthLabel = monthSelect.options[monthSelect.selectedIndex]?.text || "";
    const year = yearInput.value || "";
    const enMonth = EN_MONTHS[monthIdx] || "";
    datePreview.textContent = year
        ? `Буде показано: "${monthLabel}, ${year}" / "${enMonth}, ${year}"`
        : "";
}

monthSelect.addEventListener("change", updateDatePreview);
yearInput.addEventListener("input", updateDatePreview);
updateDatePreview();

browseBtn.addEventListener("click", async () => {
    browseBtn.disabled = true;
    browseBtn.textContent = "Відкриваю...";
    try {
        const resp = await fetch("/api/browse-folder", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ current_path: outputFolderInput.value }),
        });
        const data = await resp.json();
        if (data.error) {
            alert(data.error);
        } else if (data.path) {
            outputFolderInput.value = data.path;
        }
    } catch (err) {
        alert("Не вдалося відкрити діалог вибору папки: " + err);
    } finally {
        browseBtn.disabled = false;
        browseBtn.textContent = "Огляд...";
    }
});

function renderResult(data, isError) {
    resultPanel.classList.remove("hidden", "success", "error");
    resultPanel.classList.add(isError ? "error" : "success");

    if (isError) {
        resultPanel.innerHTML = `<h3>Помилка</h3><p>${escapeHtml(data.error || "Невідома помилка")}</p>`;
        return;
    }

    let html = `<h3>Готово! Згенеровано сертифікатів: ${data.files.length}</h3>`;
    html += `<p>Папка: <code>${escapeHtml(data.output_folder)}</code></p>`;
    if (data.files.length) {
        html += `<ul class="files-list">${data.files.map((f) => `<li>${escapeHtml(f)}</li>`).join("")}</ul>`;
    }
    if (data.warnings && data.warnings.length) {
        html += `<div class="warnings"><strong>Попередження:</strong><ul>${data.warnings
            .map((w) => `<li>${escapeHtml(w)}</li>`)
            .join("")}</ul></div>`;
    }
    html += `<div class="actions-row"><button type="button" class="btn-secondary" id="open-folder-btn">Відкрити папку</button></div>`;
    resultPanel.innerHTML = html;

    document.getElementById("open-folder-btn").addEventListener("click", async () => {
        try {
            const resp = await fetch("/api/open-folder", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ path: data.output_folder }),
            });
            const result = await resp.json();
            if (!result.success) {
                alert(result.error || "Не вдалося відкрити папку.");
            }
        } catch (err) {
            alert("Не вдалося відкрити папку: " + err);
        }
    });
}

function escapeHtml(str) {
    const div = document.createElement("div");
    div.textContent = str;
    return div.innerHTML;
}

form.addEventListener("submit", async (event) => {
    event.preventDefault();
    generateBtn.disabled = true;
    generateBtn.textContent = "Генерую...";
    resultPanel.classList.add("hidden");

    const payload = {
        recipients: collectRecipients(),
        title_uk: document.getElementById("title_uk").value,
        title_en: document.getElementById("title_en").value,
        location_uk: document.getElementById("location_uk").value,
        location_en: document.getElementById("location_en").value,
        month: parseInt(monthSelect.value, 10),
        year: parseInt(yearInput.value, 10),
        output_folder: outputFolderInput.value,
    };

    try {
        const resp = await fetch("/api/generate", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload),
        });
        const data = await resp.json();
        renderResult(data, !resp.ok || !data.success);
    } catch (err) {
        renderResult({ error: String(err) }, true);
    } finally {
        generateBtn.disabled = false;
        generateBtn.textContent = "Згенерувати сертифікати";
    }
});


// ---------------------------------------------------------------------------
// City autocomplete for "Локація": pick a Ukrainian city from the official
// list (app/static/ua_cities.json) and both fields are filled, e.g.
// "м. Рівне, Україна" / "Rivne city, Ukraine". Anything not in the list is
// simply kept as typed (and auto-translated on the server, as before).
// ---------------------------------------------------------------------------
const locationUkInput = document.getElementById("location_uk");
const locationEnInput = document.getElementById("location_en");
const suggestionsList = document.getElementById("city-suggestions");
const MAX_SUGGESTIONS = 8;

let cities = [];
let currentMatches = [];
let activeIndex = -1;

fetch("/static/ua_cities.json")
    .then((resp) => resp.json())
    .then((data) => {
        cities = data.cities.map((c) => ({ ...c, key: normalizeCity(c.uk) }));
    })
    .catch(() => { /* no list: the field just works as plain text */ });

function normalizeCity(text) {
    return text
        .toLowerCase()
        .replace(/[’ʼ`]/g, "'")
        .replace(/^\s*(м\.|місто)\s*/, "")   // allow typing "м. Рівне"
        .replace(/,.*$/, "")                    // ignore ", Україна"
        .trim();
}

function findCities(query) {
    const q = normalizeCity(query);
    if (q.length < 2) return [];
    const starts = cities.filter((c) => c.key.startsWith(q));
    const contains = cities.filter((c) => !c.key.startsWith(q) && c.key.includes(q));
    return starts.concat(contains).slice(0, MAX_SUGGESTIONS);
}

function showSuggestions(matches) {
    currentMatches = matches;
    activeIndex = -1;
    suggestionsList.innerHTML = "";
    matches.forEach((city, i) => {
        const li = document.createElement("li");
        li.setAttribute("role", "option");
        const name = document.createElement("span");
        name.textContent = city.uk;
        const region = document.createElement("span");
        region.className = "region";
        region.textContent = city.region;
        li.append(name, region);
        // mousedown (not click) so it fires before the input loses focus
        li.addEventListener("mousedown", (event) => {
            event.preventDefault();
            pickCity(i);
        });
        suggestionsList.appendChild(li);
    });
    const open = matches.length > 0;
    suggestionsList.classList.toggle("hidden", !open);
    locationUkInput.setAttribute("aria-expanded", String(open));
}

function hideSuggestions() {
    showSuggestions([]);
}

function highlight(index) {
    const items = suggestionsList.querySelectorAll("li");
    items.forEach((li, i) => li.classList.toggle("active", i === index));
    if (items[index]) items[index].scrollIntoView({ block: "nearest" });
    activeIndex = index;
}

function pickCity(index) {
    const city = currentMatches[index];
    if (!city) return;
    locationUkInput.value = `м. ${city.uk}, Україна`;
    // Fill English unless the user typed their own English text.
    if (!locationEnInput.value.trim() || locationEnInput.dataset.autofilled === "1") {
        locationEnInput.value = `${city.en} city, Ukraine`;
        locationEnInput.dataset.autofilled = "1";
    }
    locationUkInput.dataset.autofilledFrom = locationUkInput.value;
    hideSuggestions();
}

locationUkInput.addEventListener("input", () => {
    // Ukrainian text edited after picking a city: drop the auto-filled
    // English so it doesn't describe a different place.
    if (locationEnInput.dataset.autofilled === "1" && locationUkInput.value !== locationUkInput.dataset.autofilledFrom) {
        locationEnInput.value = "";
        locationEnInput.dataset.autofilled = "";
    }
    showSuggestions(findCities(locationUkInput.value));
});

locationUkInput.addEventListener("keydown", (event) => {
    if (suggestionsList.classList.contains("hidden")) return;
    if (event.key === "ArrowDown") {
        event.preventDefault();
        highlight(Math.min(activeIndex + 1, currentMatches.length - 1));
    } else if (event.key === "ArrowUp") {
        event.preventDefault();
        highlight(Math.max(activeIndex - 1, 0));
    } else if (event.key === "Enter" && activeIndex >= 0) {
        event.preventDefault();  // pick the city instead of submitting the form
        pickCity(activeIndex);
    } else if (event.key === "Escape") {
        hideSuggestions();
    }
});

locationUkInput.addEventListener("blur", hideSuggestions);

locationEnInput.addEventListener("input", () => {
    locationEnInput.dataset.autofilled = "";  // user's own English text wins
});
