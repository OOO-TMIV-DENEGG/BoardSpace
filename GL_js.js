/* ============================================================
   ФИЛЬТРЫ АФИШИ (по реальным датам)
   ============================================================ */

const posterFilters = document.querySelectorAll(".game_poster_filters");
const posterCards = document.querySelectorAll(".game_block_poster");

// Функция: определяет, в какую категорию попадает дата
function getDateCategory(dateString) {
    const today = new Date();
    today.setHours(0, 0, 0, 0);

    const cardDate = new Date(dateString);
    cardDate.setHours(0, 0, 0, 0);

    const diffDays = Math.round((cardDate - today) / (1000 * 60 * 60 * 24));

    if (diffDays < 0)  return "past";
    if (diffDays === 0) return "today";
    if (diffDays === 1) return "tomorrow";

    const dayOfWeek = cardDate.getDay();
    if (dayOfWeek === 0 || dayOfWeek === 6) return "weekend";

    return "future";
}

// Распределяем категории и скрываем прошедшие
posterCards.forEach(card => {
    const dateStr = card.dataset.date;
    if (dateStr) {
        card.dataset.day = getDateCategory(dateStr);
        if (card.dataset.day === "past") {
            card.style.display = "none";
        }
    }
});

// Активируем первый фильтр
if (posterFilters.length > 0) {
    posterFilters[0].classList.add("active");
}

// Клики по фильтрам
posterFilters.forEach(filter => {
    filter.addEventListener("click", () => {
        posterFilters.forEach(f => f.classList.remove("active"));
        filter.classList.add("active");

        const filterValue = filter.dataset.filter;

        posterCards.forEach(card => {
            const day = card.dataset.day || "";

            if (day === "past") {
                card.style.display = "none";
                return;
            }

            if (filterValue === "all" || day === filterValue) {
                card.style.display = "grid";
            } else {
                card.style.display = "none";
            }
        });
    });
});


/* ============================================================
   МОДАЛКА «ВСЕ АФИШИ»
   ============================================================ */

const posterModal = document.getElementById("poster-modal");
const posterClose = document.getElementById("poster-modal-close");
const posterList = document.getElementById("poster-modal-list");

// Открытие — по клику на кнопку с id open-poster или open-poster-2
document.addEventListener("click", (e) => {
    const btn = e.target.closest("#open-poster, #open-poster-2");
    if (!btn) return;

    posterList.innerHTML = "";

    posterCards.forEach(card => {
        if (card.dataset.day === "past") return;
        if (!card.dataset.date) return;

        const clone = card.cloneNode(true);
        clone.style.display = "grid";
        posterList.appendChild(clone);
    });

    posterModal.classList.add("active");
});

// Закрытие
posterClose.addEventListener("click", () => {
    posterModal.classList.remove("active");
});

posterModal.addEventListener("click", (e) => {
    if (e.target === posterModal) {
        posterModal.classList.remove("active");
    }
});

document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
        posterModal.classList.remove("active");
    }
});


/* ============================================================
   МОДАЛКА ЗАПИСИ (делегирование)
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

// Открытие — по клику на любую кнопку «Записаться»
document.addEventListener("click", (e) => {
    const btn = e.target.closest(".poster_butten, .modal-btn");
    if (!btn) return;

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