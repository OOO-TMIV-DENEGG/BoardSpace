/* ============================================================
   LIBRARY_JS.JS
   Библиотека игр + модалка игры + модалка записи.
   Валидация берётся из register_js.js
   ============================================================ */


/* ============================================================
   1. ФИЛЬТРЫ БИБЛИОТЕКИ
   ============================================================ */

const filters_cards = document.querySelectorAll(".filters_button");
const games         = document.querySelectorAll(".game");

if (filters_cards.length > 0) {
    filters_cards[0].classList.add("active");
}

filters_cards.forEach(card => {
    card.addEventListener("click", () => {
        filters_cards.forEach(c => c.classList.remove("active"));
        card.classList.add("active");

        const filter = card.dataset.filter;

        games.forEach(game => {
            const categories = game.dataset.category.split(" ");
            if (filter === "all" || categories.includes(filter)) {
                game.classList.remove("hidden");
            } else {
                game.classList.add("hidden");
            }
        });
    });
});


/* ============================================================
   2. МОДАЛКА ИГРЫ
   ============================================================ */

const modal         = document.getElementById("modal");
const modalClose    = document.getElementById("modal-close");
const modalBg       = document.getElementById("modal-bg");
const modalImg      = document.getElementById("modal-img");
const buttons       = document.querySelectorAll(".button_more");

function getTagClass(tagText) {
    const map = {
        "Стратегия": "tag_strategy",
        "Семейная":  "tag_family",
        "Вечеринка": "tag_party",
        "Ролевая":   "tag_rpg",
        "Лёгкие":    "tag_easy",
        "Средние":   "tag_medium",
        "Сложные":   "tag_hard"
    };
    return map[tagText] || "tag_strategy";
}

buttons.forEach(btn => {
    btn.addEventListener("click", () => {
        const imgSrc = btn.dataset.img;
        modalImg.src = imgSrc;
        modalBg.style.backgroundImage = `url(${imgSrc})`;

        document.getElementById("modal-title").textContent = btn.dataset.title;

        const tag1 = document.getElementById("modal-tag1");
        tag1.textContent = btn.dataset.tag1;
        tag1.className = "modal-tag " + getTagClass(btn.dataset.tag1);

        const tag2 = document.getElementById("modal-tag2");
        tag2.textContent = btn.dataset.tag2;
        tag2.className = "modal-tag " + getTagClass(btn.dataset.tag2);

        document.getElementById("modal-text").textContent      = btn.dataset.text;
        document.getElementById("modal-feature1").textContent  = btn.dataset.feature1;
        document.getElementById("modal-feature2").textContent  = btn.dataset.feature2;
        document.getElementById("modal-feature3").textContent  = btn.dataset.feature3;
        document.getElementById("modal-feature4").textContent  = btn.dataset.feature4;
        document.getElementById("modal-players").textContent   = btn.dataset.players;
        document.getElementById("modal-time").textContent      = btn.dataset.time;
        document.getElementById("modal-age").textContent       = btn.dataset.age;
        document.getElementById("modal-difficulty").textContent = btn.dataset.difficulty;
        document.getElementById("modal-price").textContent      = btn.dataset.price;
        document.getElementById("modal-seats").textContent     = btn.dataset.seats;

        const modalBooking = modal.querySelector(".modal-btn");
        if (modalBooking) {
            if (btn.dataset.eventId) modalBooking.dataset.eventId = btn.dataset.eventId;
            else delete modalBooking.dataset.eventId;
        }

        modal.classList.add("active");
    });
});

if (modalClose) {
    modalClose.addEventListener("click", () => {
        modal.classList.remove("active");
    });
}

if (modal) {
    modal.addEventListener("click", (e) => {
        if (e.target === modal) modal.classList.remove("active");
    });
}

document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
        if (modal) modal.classList.remove("active");
    }
});


/* ============================================================
   3. МОДАЛКА ЗАПИСИ
   ============================================================ */

const bookingModal      = document.getElementById("booking-modal");
const bookingClose      = document.getElementById("booking-modal-close");
const bookingForm       = document.getElementById("booking-form");
const bookingGameTitle  = document.getElementById("booking-game-title");
const bookingEmailInput = document.getElementById("booking-email");
const bookingPhoneInput = document.getElementById("booking-phone");
const bookingEmailHint  = document.getElementById("booking-email-hint");
const bookingPhoneHint  = document.getElementById("booking-phone-hint");

const bookingButtons = document.querySelectorAll(".poster_butten, .modal-btn");

bookingButtons.forEach(btn => {
    btn.addEventListener("click", () => {
        if (btn.classList.contains("modal-btn") && !btn.dataset.eventId) {
            window.location.href = "/";
            return;
        }

        let gameTitle = "Игротека";

        const posterCard = btn.closest(".game_block_poster");
        if (posterCard) {
            const titleEl = posterCard.querySelector(".poster_text");
            if (titleEl) gameTitle = titleEl.textContent;
        }

        const modalTitle = document.getElementById("modal-title");
        if (modalTitle && modalTitle.textContent) {
            gameTitle = modalTitle.textContent;
        }

        const eventIdInput = document.getElementById("booking-event-id");
        if (eventIdInput && btn.dataset.eventId) eventIdInput.value = btn.dataset.eventId;

        bookingGameTitle.textContent = gameTitle;
        bookingModal.classList.add("active");
    });
});

if (bookingClose) {
    bookingClose.addEventListener("click", () => {
        bookingModal.classList.remove("active");
    });
}

if (bookingModal) {
    bookingModal.addEventListener("click", (e) => {
        if (e.target === bookingModal) bookingModal.classList.remove("active");
    });
}


/* ============================================================
   4. ВАЛИДАЦИЯ ФОРМЫ ЗАПИСИ (использует общие функции)
   ============================================================ */

bindLiveValidation(bookingEmailInput, bookingEmailHint, validateEmail, 600);
bindLiveValidation(bookingPhoneInput, bookingPhoneHint, validatePhone);


/* ============================================================
   5. ОТПРАВКА ФОРМЫ ЗАПИСИ
   ============================================================ */

if (bookingForm) {
    bookingForm.addEventListener("submit", async (e) => {
        e.preventDefault();

        const name    = document.getElementById("booking-name").value.trim();
        const phone   = bookingPhoneInput.value.trim();
        const email   = bookingEmailInput.value.trim();
        const comment = document.getElementById("booking-comment").value;

        if (name.length < 2) {
            showToast("Введите имя (минимум 2 символа)");
            return;
        }

        if (email && !await validateEmail(bookingEmailInput, bookingEmailHint)) {
            showToast("Проверьте email — он введён неверно.");
            return;
        }

        if (!validatePhone(bookingPhoneInput, bookingPhoneHint)) {
            showToast("Проверьте номер телефона — формат +375 (XX) XXX-XX-XX");
            return;
        }

        console.log("Заявка:", { name, phone, email, comment });

        const eventId = document.getElementById("booking-event-id").value;
        if (!eventId) {
            showToast("Выберите игротеку в афише — на эту игру пока нет запланированных сессий.");
            return;
        }

        try {
            const fd = new FormData(bookingForm);
            const res = await fetch("/booking/", {
                method: "POST",
                headers: { "X-Requested-With": "XMLHttpRequest" },
                body: fd,
            });
            const data = await res.json();

            if (!data.ok) {
                showToast(data.error || "Не удалось выполнить запись");
                return;
            }

            showToast(data.message || "Вы записаны!");
            bookingForm.reset();
            setFieldState(bookingEmailInput, bookingEmailHint, null, "");
            setFieldState(bookingPhoneInput, bookingPhoneHint, null, "");
            bookingModal.classList.remove("active");
            window.location.reload();
        } catch (err) {
            console.error(err);
            showToast("Ошибка сети. Попробуйте ещё раз.");
        }
    });
}