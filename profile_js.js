/* ============================================================
   ЛИЧНЫЙ КАБИНЕТ — ДАННЫЕ, ЗАПИСИ, СТАТИСТИКА
   ============================================================ */

const BS_BOOKINGS_KEY = "bs_bookings";

/* ---------- утилиты ---------- */

function esc(value) {
    return String(value == null ? "" : value).replace(/[&<>"']/g, ch => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    }[ch]));
}

function bsGetBookings() {
    try {
        const list = JSON.parse(localStorage.getItem(BS_BOOKINGS_KEY));
        return Array.isArray(list) ? list : [];
    } catch (e) {
        return [];
    }
}

function bsSaveBookings(list) {
    localStorage.setItem(BS_BOOKINGS_KEY, JSON.stringify(list));
}

function bsReadUser() {
    if (typeof bsGetUser === "function") return bsGetUser();
    try {
        return JSON.parse(localStorage.getItem("bs_user"));
    } catch (e) {
        return null;
    }
}

// Обложка игры по названию
const gameImages = {
    "D&D Проклятие Страда": "pr.jpg",
    "D&D: Проклятие Страда": "pr.jpg",
    "Мафия": "mf.jpg",
    "Покорение Марса": "mr.jpg",
    "Колонизаторы": "Kol.png",
    "Каркасон": "Kr.avif",
    "7 Wonders": "7.jpg",
    "Дикоросы": "d.webp",
    "Кодовые имена": "cod.jpg"
};

function gameImage(title) {
    return gameImages[title] || "icon2.png";
}

function todayStart() {
    const d = new Date();
    d.setHours(0, 0, 0, 0);
    return d;
}

function isPast(booking) {
    if (!booking.dateISO) return false;
    const date = new Date(booking.dateISO + "T00:00:00");
    if (isNaN(date)) return false;
    return date < todayStart();
}

function formatDateISO(iso) {
    const date = new Date(iso + "T00:00:00");
    if (isNaN(date)) return "";
    return date.toLocaleDateString("ru-RU", {
        day: "numeric",
        month: "long",
        year: "numeric"
    });
}

function formatSince(iso) {
    if (!iso) return "—";
    const date = new Date(iso);
    if (isNaN(date)) return "—";
    return date.toLocaleDateString("ru-RU", {
        day: "numeric",
        month: "long",
        year: "numeric"
    });
}


/* ---------- элементы ---------- */

const guestBlock = document.getElementById("profile-guest");
const appBlock = document.getElementById("profile-app");
const bookingsList = document.getElementById("bookings-list");
const bookingsEmpty = document.getElementById("bookings-empty");
const historyList = document.getElementById("history-list");
const historyEmpty = document.getElementById("history-empty");


/* ---------- карточка записи ---------- */

function bookingCard(booking, past) {
    const dateLine = booking.date
        ? esc(booking.date)
        : (booking.dateISO ? formatDateISO(booking.dateISO) : "Дата уточняется");

    const hostLine = booking.host
        ? `<p class="booking_meta"><i class="fa-solid fa-user"></i>${esc(booking.host)}</p>`
        : "";

    const seatsLine = booking.seats
        ? `<p class="booking_meta"><i class="fa-solid fa-users"></i>${esc(booking.seats)}</p>`
        : "";

    const commentLine = booking.comment
        ? `<p class="booking_comment">«${esc(booking.comment)}»</p>`
        : "";

    const actions = past
        ? ""
        : `<div class="booking_actions">
               <button type="button" class="booking_cancel" data-id="${esc(booking.id)}">Отменить запись</button>
           </div>`;

    const status = past
        ? `<span class="booking_status done">Завершена</span>`
        : `<span class="booking_status active">Активна</span>`;

    return `
        <div class="booking_card">
            <img class="booking_img" src="${esc(gameImage(booking.game))}" alt="${esc(booking.game)}">
            <div class="booking_info">
                <div class="booking_top">
                    <p class="booking_title">${esc(booking.game)}</p>
                    ${status}
                </div>
                <p class="booking_meta"><i class="fa-solid fa-calendar"></i>${dateLine}</p>
                ${hostLine}
                ${seatsLine}
                ${commentLine}
            </div>
            ${actions}
        </div>
    `;
}


/* ---------- отрисовка ---------- */

function render() {
    const user = bsReadUser();

    if (!user) {
        guestBlock.style.display = "flex";
        appBlock.style.display = "none";
        return;
    }

    guestBlock.style.display = "none";
    appBlock.style.display = "block";

    // Профиль
    document.getElementById("profile-avatar").textContent =
        String(user.name || "?").trim().charAt(0).toUpperCase();
    document.getElementById("profile-name").textContent = user.name || "Игрок";
    document.getElementById("profile-email").textContent = user.email || "—";
    document.getElementById("profile-phone").textContent = user.phone || "—";
    document.getElementById("profile-since").textContent = formatSince(user.createdAt);

    // Данные в форме
    document.getElementById("pf-name").value = user.name || "";
    document.getElementById("pf-email").value = user.email || "";
    document.getElementById("pf-phone").value = user.phone || "";

    // Записи
    const bookings = bsGetBookings();
    const upcoming = bookings.filter(b => !isPast(b));
    const past = bookings.filter(b => isPast(b));

    bookingsList.innerHTML = upcoming.map(b => bookingCard(b, false)).join("");
    historyList.innerHTML = past.map(b => bookingCard(b, true)).join("");

    bookingsEmpty.classList.toggle("visible", upcoming.length === 0);
    historyEmpty.classList.toggle("visible", past.length === 0);

    // Статистика
    document.getElementById("stat-active").textContent = upcoming.length;
    document.getElementById("stat-total").textContent = bookings.length;
    document.getElementById("stat-visited").textContent = past.length;

    let days = 1;
    if (user.createdAt) {
        const created = new Date(user.createdAt);
        if (!isNaN(created)) {
            days = Math.max(1, Math.floor((Date.now() - created.getTime()) / 86400000) + 1);
        }
    }
    document.getElementById("stat-days").textContent = days;
}


/* ---------- отмена записи ---------- */

document.addEventListener("click", (e) => {
    const btn = e.target.closest(".booking_cancel");
    if (!btn) return;

    const id = Number(btn.dataset.id);
    const bookings = bsGetBookings();
    const booking = bookings.find(b => Number(b.id) === id);
    if (!booking) return;

    if (!confirm(`Отменить запись на «${booking.game}»?`)) return;

    bsSaveBookings(bookings.filter(b => Number(b.id) !== id));
    render();
});


/* ---------- сохранение личных данных ---------- */

const profileForm = document.getElementById("profile-form");

if (profileForm) {
    profileForm.addEventListener("submit", (e) => {
        e.preventDefault();

        const user = bsReadUser();
        if (!user) return;

        const oldEmail = user.email;
        const updated = {
            ...user,
            name: document.getElementById("pf-name").value.trim(),
            email: document.getElementById("pf-email").value.trim(),
            phone: document.getElementById("pf-phone").value.trim()
        };

        if (typeof bsSetUser === "function") {
            bsSetUser(updated);
        } else {
            localStorage.setItem("bs_user", JSON.stringify(updated));
        }

        // Обновляем аккаунт и в списке зарегистрированных
        if (typeof bsGetUsers === "function" && typeof bsSaveUsers === "function") {
            const users = bsGetUsers();
            const index = users.findIndex(u => u.email === oldEmail || u.email === updated.email);
            if (index >= 0) users[index] = { ...users[index], ...updated };
            bsSaveUsers(users);
        }

        if (typeof bsUpdateHeader === "function") bsUpdateHeader();

        render();
        alert("Личные данные сохранены!");
    });
}


/* ---------- выход из аккаунта ---------- */

const logoutBtn = document.getElementById("profile-logout");

if (logoutBtn) {
    logoutBtn.addEventListener("click", () => {
        if (!confirm("Выйти из аккаунта?")) return;

        if (typeof bsClearUser === "function") {
            bsClearUser();
        } else {
            localStorage.removeItem("bs_user");
        }

        if (typeof bsUpdateHeader === "function") bsUpdateHeader();

        render();
        document.querySelector(".profile_container").scrollTop = 0;
    });
}


/* ---------- кнопки гостя ---------- */

const guestLogin = document.getElementById("guest-login");
const guestRegister = document.getElementById("guest-register");

if (guestLogin) {
    guestLogin.addEventListener("click", () => {
        document.getElementById("login-modal").classList.add("active");
    });
}

if (guestRegister) {
    guestRegister.addEventListener("click", () => {
        document.getElementById("register-modal").classList.add("active");
    });
}


/* ---------- старт ---------- */

render();
