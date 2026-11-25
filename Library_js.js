/* ============================================================
   ФИЛЬТРЫ
   ============================================================ */

const filters_cards = document.querySelectorAll(".filters_button");
const games = document.querySelectorAll(".game");

if (filters_cards.length > 0) {
    filters_cards[0].classList.add("active");
}

filters_cards.forEach(card => {
    card.addEventListener("click", () => {
        // Подсветка
        filters_cards.forEach(c => c.classList.remove("active"));
        card.classList.add("active");

        // Фильтрация
        const filter = card.dataset.filter;

                games.forEach(game => {
            const categories = game.dataset.category.split(" ");
            if (filter === "all" || categories.includes(filter)) {
                game.classList.remove("hidden");   // показать
            } else {
                game.classList.add("hidden");      // скрыть
            }
        });
    });
});


/* ============================================================
   ОПРЕДЕЛЕНИЕ КЛАССА ТЕГА ПО ТЕКСТУ
   ============================================================ */

function getTagClass(tagText) {
    const map = {
        // Жанры
        "Стратегия":  "tag_strategy",
        "Семейная":   "tag_family",
        "Вечеринка":  "tag_party",
        "Ролевая":    "tag_rpg",
        // Сложность
        "Лёгкие":     "tag_easy",
        "Средние":    "tag_medium",
        "Сложные":    "tag_hard"
    };
    return map[tagText] || "tag_strategy";
}


/* ============================================================
   МОДАЛЬНОЕ ОКНО
   ============================================================ */

const modal = document.getElementById("modal");
const closeBtn = document.getElementById("modal-close");
const modalBg = document.getElementById("modal-bg");
const modalImg = document.getElementById("modal-img");

const buttons = document.querySelectorAll(".button_more");

buttons.forEach(btn => {
    btn.addEventListener("click", () => {
        const imgSrc = btn.dataset.img;
        modalImg.src = imgSrc;
        modalBg.style.backgroundImage = `url(${imgSrc})`;

        document.getElementById("modal-title").textContent = btn.dataset.title;

        // Теги с цветами
        const tag1 = document.getElementById("modal-tag1");
        tag1.textContent = btn.dataset.tag1;
        tag1.className = "modal-tag " + getTagClass(btn.dataset.tag1);

        const tag2 = document.getElementById("modal-tag2");
        tag2.textContent = btn.dataset.tag2;
        tag2.className = "modal-tag " + getTagClass(btn.dataset.tag2);

        document.getElementById("modal-text").textContent = btn.dataset.text;
        document.getElementById("modal-feature1").textContent = btn.dataset.feature1;
        document.getElementById("modal-feature2").textContent = btn.dataset.feature2;
        document.getElementById("modal-feature3").textContent = btn.dataset.feature3;
        document.getElementById("modal-feature4").textContent = btn.dataset.feature4;
        document.getElementById("modal-players").textContent = btn.dataset.players;
        document.getElementById("modal-time").textContent = btn.dataset.time;
        document.getElementById("modal-age").textContent = btn.dataset.age;
        document.getElementById("modal-difficulty").textContent = btn.dataset.difficulty;
        document.getElementById("modal-seats").textContent = btn.dataset.seats;

        modal.classList.add("active");
    });
});

closeBtn.addEventListener("click", () => {
    modal.classList.remove("active");
});

modal.addEventListener("click", (e) => {
    if (e.target === modal) {
        modal.classList.remove("active");
    }
});

document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
        modal.classList.remove("active");
    }
});

/* ============================================================
   МОДАЛКА ЗАПИСИ
   ============================================================ */

const bookingModal = document.getElementById("booking-modal");
const bookingClose = document.getElementById("booking-modal-close");
const bookingForm = document.getElementById("booking-form");
const bookingGameTitle = document.getElementById("booking-game-title");

/* ---------- хранилище записей + данные текущего пользователя ---------- */

const BS_BOOKINGS_KEY = "bs_bookings";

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

function bsCurrentUser() {
    try {
        return JSON.parse(localStorage.getItem("bs_user"));
    } catch (e) {
        return null;
    }
}

// Подставляем данные вошедшего пользователя в форму записи
function fillBookingForm() {
    const user = bsCurrentUser();
    if (!user) return;

    const nameInput = document.getElementById("booking-name");
    const phoneInput = document.getElementById("booking-phone");
    const emailInput = document.getElementById("booking-email");

    if (nameInput && !nameInput.value) nameInput.value = user.name || "";
    if (phoneInput && !phoneInput.value) phoneInput.value = user.phone || "";
    if (emailInput && !emailInput.value) emailInput.value = user.email || "";
}

// Данные текущей записи (заполняются при открытии модалки)
let currentBooking = null;

// Все кнопки "Записаться" на странице
const bookingButtons = document.querySelectorAll(".poster_butten, .modal-btn");

bookingButtons.forEach(btn => {
    btn.addEventListener("click", () => {
        // Пытаемся узнать название игры
        let gameTitle = "Игротека";
        currentBooking = { game: gameTitle, date: "", dateISO: "", host: "", seats: "" };

        // Если кнопка в карточке афиши
        const posterCard = btn.closest(".game_block_poster");
        if (posterCard) {
            const titleEl = posterCard.querySelector(".poster_text");
            if (titleEl) gameTitle = titleEl.textContent;

            const dateEl = posterCard.querySelector(".poster_text2");
            if (dateEl) currentBooking.date = dateEl.textContent.trim();

            if (posterCard.dataset.date) currentBooking.dateISO = posterCard.dataset.date;

            const hostEl = posterCard.querySelector(".poster_text1");
            if (hostEl) currentBooking.host = hostEl.textContent.trim();

            const seatsEl = posterCard.querySelector(".poster_text3");
            if (seatsEl) currentBooking.seats = seatsEl.textContent.trim();
        }

        // Если кнопка в модалке игры
        const modalTitle = document.getElementById("modal-title");
        if (modalTitle && modalTitle.textContent) {
            gameTitle = modalTitle.textContent;

            const seatsEl = document.getElementById("modal-seats");
            if (seatsEl) currentBooking.seats = seatsEl.textContent.trim();
        }

        currentBooking.game = gameTitle;
        bookingGameTitle.textContent = gameTitle;

        fillBookingForm();

        bookingModal.classList.add("active");
    });
});

// Закрытие
bookingClose.addEventListener("click", () => {
    bookingModal.classList.remove("active");
});

bookingModal.addEventListener("click", (e) => {
    if (e.target === bookingModal) {
        bookingModal.classList.remove("active");
    }
});

document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
        bookingModal.classList.remove("active");
    }
});

// Отправка формы
bookingForm.addEventListener("submit", (e) => {
    e.preventDefault();

    const name = document.getElementById("booking-name").value;
    const phone = document.getElementById("booking-phone").value;
    const email = document.getElementById("booking-email").value;
    const comment = document.getElementById("booking-comment").value;

    // Сохраняем запись — она появится в личном кабинете
    const bookings = bsGetBookings();
    bookings.unshift({
        id: Date.now(),
        game: currentBooking ? currentBooking.game : "Игротека",
        date: currentBooking ? currentBooking.date : "",
        dateISO: currentBooking ? currentBooking.dateISO : "",
        host: currentBooking ? currentBooking.host : "",
        seats: currentBooking ? currentBooking.seats : "",
        name: name,
        phone: phone,
        email: email,
        comment: comment,
        status: "active",
        createdAt: new Date().toISOString()
    });
    bsSaveBookings(bookings);

    console.log("Заявка:", { name, phone, email, comment });

    alert(`Спасибо, ${name}! Запись сохранена — смотрите её в личном кабинете.`);

    bookingForm.reset();
    bookingModal.classList.remove("active");
});