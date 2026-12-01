/* ============================================================
   СОЗДАНИЕ СВОЕЙ ИГРЫ: проверка свободных столиков и ведущих
   ============================================================ */

const gameSelect = document.getElementById("id_game");
const dateInput = document.getElementById("id_date");
const timeInput = document.getElementById("id_time");
const tableSelect = document.getElementById("id_table");
const hostSelect = document.getElementById("id_host");
const tableHint = document.getElementById("table-hint");
const hostHint = document.getElementById("host-hint");
const hostField = document.getElementById("host-field");
const hostModeInputs = document.querySelectorAll('input[name="host_mode"]');

const LEAD_DAYS = 3;

function pad(n) {
    return String(n).padStart(2, "0");
}

function formatDate(d) {
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}

function setupDateLimits() {
    if (!dateInput) return;
    const min = new Date();
    min.setDate(min.getDate() + LEAD_DAYS);
    dateInput.min = formatDate(min);
    if (!dateInput.value) dateInput.value = formatDate(min);
    if (timeInput && !timeInput.value) timeInput.value = "18:00";
}

function currentHostMode() {
    const checked = document.querySelector('input[name="host_mode"]:checked');
    return checked ? checked.value : "any";
}

function toggleHostField() {
    if (!hostField || !hostSelect) return;
    const specific = currentHostMode() === "specific";
    hostSelect.disabled = !specific;
    hostField.classList.toggle("player_game_host_disabled", !specific);
}

function setOptions(select, items, placeholder) {
    if (!select) return;
    const previous = select.value;
    select.innerHTML = "";
    if (!items.length) {
        const option = document.createElement("option");
        option.value = "";
        option.textContent = placeholder;
        select.appendChild(option);
        select.disabled = true;
        return;
    }
    select.disabled = false;
    items.forEach(item => {
        const option = document.createElement("option");
        option.value = item.id;
        option.textContent = item.name;
        select.appendChild(option);
    });
    if (items.some(item => String(item.id) === previous)) {
        select.value = previous;
    }
}

let requestId = 0;

async function refreshAvailability() {
    if (!gameSelect || !dateInput || !timeInput) return;
    if (!gameSelect.value || !dateInput.value || !timeInput.value) return;

    const id = ++requestId;
    const params = new URLSearchParams({
        game: gameSelect.value,
        date: dateInput.value,
        time: timeInput.value,
    });

    try {
        const res = await fetch(`/my-games/availability/?${params.toString()}`);
        const data = await res.json();
        if (id !== requestId) return;

        if (!data.ok) {
            tableHint.textContent = data.error || "Не удалось проверить занятость.";
            tableHint.classList.add("player_game_hint_error");
            return;
        }

        if (data.slot_error) {
            tableHint.textContent = data.slot_error;
            tableHint.classList.add("player_game_hint_error");
            setOptions(tableSelect, [], "Нет доступных столиков");
            setOptions(hostSelect, [], "Нет доступных ведущих");
            return;
        }

        tableHint.classList.remove("player_game_hint_error");
        tableHint.textContent = data.tables.length
            ? `Свободно столиков: ${data.tables.length}. Длительность игры — ${data.duration} мин.`
            : "На это время свободных столиков нет.";
        setOptions(tableSelect, data.tables, "Нет свободных столиков");

        if (hostSelect) {
            setOptions(hostSelect, data.hosts, "Нет свободных ведущих");
            if (currentHostMode() !== "specific") hostSelect.disabled = true;
        }
        if (hostHint) {
            hostHint.textContent = data.hosts.length
                ? `Свободных ведущих: ${data.hosts.length}.`
                : "Свободных ведущих на это время нет — можно выбрать «без ведущего» или «без разницы».";
        }
    } catch (err) {
        console.error(err);
        tableHint.textContent = "Ошибка проверки занятости. Попробуйте ещё раз.";
        tableHint.classList.add("player_game_hint_error");
    }
}

if (gameSelect && dateInput && timeInput) {
    setupDateLimits();
    toggleHostField();

    gameSelect.addEventListener("change", refreshAvailability);
    dateInput.addEventListener("change", refreshAvailability);
    timeInput.addEventListener("change", refreshAvailability);
    hostModeInputs.forEach(input => input.addEventListener("change", toggleHostField));

    refreshAvailability();
}
