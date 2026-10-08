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
                game.style.display = "grid";   // показать
            } else {
                game.style.display = "none";   // скрыть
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