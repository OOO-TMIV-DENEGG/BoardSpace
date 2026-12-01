/* ============================================================
   GL_JS.JS
   Афиша + модалка игры + модалка записи.
   Валидация берётся из register_js.js
   ============================================================ */


/* ============================================================
   1. ФИЛЬТРЫ АФИШИ
   ============================================================ */

const filters_cards = document.querySelectorAll(".game_poster_filters");
const posters       = document.querySelectorAll(".game_block_poster");

if (filters_cards.length > 0) {
    filters_cards[0].classList.add("active");
}

filters_cards.forEach(card => {
    card.addEventListener("click", () => {
        filters_cards.forEach(c => c.classList.remove("active"));
        card.classList.add("active");

        const filter = card.dataset.filter;

        const today    = new Date();
        const tomorrow = new Date(today);
        tomorrow.setDate(today.getDate() + 1);

        const formatDate = (d) =>
            `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;

        posters.forEach(poster => {
            const date = poster.dataset.date;
            let show = false;

            if (filter === "all")          show = true;
            else if (filter === "today")   show = date === formatDate(today);
            else if (filter === "tomorrow") show = date === formatDate(tomorrow);
            else if (filter === "weekend") {
                const day = new Date(date).getDay();
                show = (day === 0 || day === 6);
            }

            poster.style.display = show ? "grid" : "none";
        });
    });
});


/* ============================================================
   2. МОДАЛКА «ВСЕ АФИШИ»
   ============================================================ */

const posterModal      = document.getElementById("poster-modal");
const posterModalClose = document.getElementById("poster-modal-close");
const posterModalList  = document.getElementById("poster-modal-list");
const openPosterBtn    = document.getElementById("open-poster");
const openPosterBtn2   = document.getElementById("open-poster-2");

if (posterModalList && posters.length > 0) {
    posters.forEach(p => posterModalList.appendChild(p.cloneNode(true)));
}

function openPosterModal() {
    if (posterModal) posterModal.classList.add("active");
}

if (openPosterBtn)  openPosterBtn.addEventListener("click", openPosterModal);
if (openPosterBtn2) openPosterBtn2.addEventListener("click", openPosterModal);

if (posterModalClose) {
    posterModalClose.addEventListener("click", () => {
        posterModal.classList.remove("active");
    });
}

if (posterModal) {
    posterModal.addEventListener("click", (e) => {
        if (e.target === posterModal) posterModal.classList.remove("active");
    });
}


/* ============================================================
   3. МОДАЛКА ИГРЫ
   ============================================================ */

const gameModal     = document.getElementById("modal");
const gameModalClose = document.getElementById("modal-close");
const gameModalBg   = document.getElementById("modal-bg");
const gameModalImg  = document.getElementById("modal-img");
const gameModalBtns = document.querySelectorAll(".button_more");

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

gameModalBtns.forEach(btn => {
    btn.addEventListener("click", () => {
        const imgSrc = btn.dataset.img;
        gameModalImg.src = imgSrc;
        gameModalBg.style.backgroundImage = `url(${imgSrc})`;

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
        document.getElementById("modal-seats").textContent     = btn.dataset.seats;

        gameModal.classList.add("active");
    });
});

if (gameModalClose) {
    gameModalClose.addEventListener("click", () => {
        gameModal.classList.remove("active");
    });
}

if (gameModal) {
    gameModal.addEventListener("click", (e) => {
        if (e.target === gameModal) gameModal.classList.remove("active");
    });
}


/* ============================================================
   4. МОДАЛКА ЗАПИСИ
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
    btn.addEventListener("click", async () => {
        // Кнопка записи из модалки игры (страница «Игры») — там нет мероприятий
        if (!btn.dataset.eventId) {
            window.location.href = "/";
            return;
        }

        let gameTitle = "Игротека";

        const posterCard = btn.closest(".game_block_poster");
        if (posterCard) {
            const titleEl = posterCard.querySelector(".poster_text");
            if (titleEl) gameTitle = titleEl.textContent;
        }

        // Запись в 1 клик для авторизованных пользователей
        if (document.body.dataset.user === "1") {
            try {
                const fd = new FormData();
                fd.set("event_id", btn.dataset.eventId);
                const csrf = document.querySelector("[name=csrfmiddlewaretoken]");
                if (csrf) fd.set("csrfmiddlewaretoken", csrf.value);

                const res = await fetch("/booking/", {
                    method: "POST",
                    headers: { "X-Requested-With": "XMLHttpRequest" },
                    body: fd,
                });
                const data = await res.json();

                if (!data.ok) {
                    alert(data.error || "Не удалось выполнить запись");
                    return;
                }
                alert(data.message || "Вы записаны!");
                window.location.reload();
            } catch (err) {
                console.error(err);
                alert("Ошибка сети. Попробуйте ещё раз.");
            }
            return;
        }

        const eventIdInput = document.getElementById("booking-event-id");
        if (eventIdInput) eventIdInput.value = btn.dataset.eventId;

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
   5. ESCAPE — ЗАКРЫТЬ ВСЁ
   ============================================================ */

document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
        if (posterModal)  posterModal.classList.remove("active");
        if (gameModal)    gameModal.classList.remove("active");
        if (bookingModal) bookingModal.classList.remove("active");
    }
});


/* ============================================================
   6. ВАЛИДАЦИЯ ФОРМЫ ЗАПИСИ (использует общие функции)
   ============================================================ */

bindLiveValidation(bookingEmailInput, bookingEmailHint, validateEmail, 600);
bindLiveValidation(bookingPhoneInput, bookingPhoneHint, validatePhone);


/* ============================================================
   7. ОТПРАВКА ФОРМЫ ЗАПИСИ
   ============================================================ */

if (bookingForm) {
    bookingForm.addEventListener("submit", async (e) => {
        e.preventDefault();

        const name    = document.getElementById("booking-name").value.trim();
        const phone   = bookingPhoneInput.value.trim();
        const email   = bookingEmailInput.value.trim();
        const comment = document.getElementById("booking-comment").value;
        const eventId = document.getElementById("booking-event-id").value;

        if (name.length < 2) {
            alert("Введите имя (минимум 2 символа)");
            return;
        }

        if (email && !await validateEmail(bookingEmailInput, bookingEmailHint)) {
            alert("Проверьте email — он введён неверно.");
            return;
        }

        if (!validatePhone(bookingPhoneInput, bookingPhoneHint)) {
            alert("Проверьте номер телефона — формат +375 (XX) XXX-XX-XX");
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
                alert(data.error || "Не удалось выполнить запись");
                return;
            }

            alert(data.message || "Вы записаны!");
            bookingForm.reset();
            setFieldState(bookingEmailInput, bookingEmailHint, null, "");
            setFieldState(bookingPhoneInput, bookingPhoneHint, null, "");
            bookingModal.classList.remove("active");
            window.location.reload();
        } catch (err) {
            console.error(err);
            alert("Ошибка сети. Попробуйте ещё раз.");
        }
    });
}