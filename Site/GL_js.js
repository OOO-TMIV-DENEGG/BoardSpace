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
const posterOpen = document.getElementById("open-poster");
const posterClose = document.getElementById("poster-modal-close");
const posterList = document.getElementById("poster-modal-list");

posterOpen.addEventListener("click", () => {
    // Очищаем список
    posterList.innerHTML = "";

    // Копируем все активные афиши
    posterCards.forEach(card => {
        if (card.dataset.day === "past") return;   // прошедшие — пропускаем
        if (!card.dataset.date) return;            // пустые заглушки — пропускаем

        const clone = card.cloneNode(true);
        clone.style.display = "grid";
        posterList.appendChild(clone);
    });

    // Открываем
    posterModal.classList.add("active");
});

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

document.getElementById("open-poster").addEventListener("click", openPosterModal);
document.getElementById("open-poster-2").addEventListener("click", openPosterModal);

function openPosterModal() {
    posterList.innerHTML = "";
    posterCards.forEach(card => {
        if (card.dataset.day === "past") return;
        if (!card.dataset.date) return;
        const clone = card.cloneNode(true);
        clone.style.display = "grid";
        posterList.appendChild(clone);
    });
    posterModal.classList.add("active");
}