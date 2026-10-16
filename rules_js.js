/* ============================================================
   ФИЛЬТРЫ ПРАВИЛ
   ============================================================ */

const ruleFilters = document.querySelectorAll(".filters_button");
const ruleCards = document.querySelectorAll(".rule_card");

// Активируем первый фильтр
if (ruleFilters.length > 0) {
    ruleFilters[0].classList.add("active");
}

ruleFilters.forEach(filter => {
    filter.addEventListener("click", () => {
        // Подсветка
        ruleFilters.forEach(f => f.classList.remove("active"));
        filter.classList.add("active");

        // Фильтрация
        const filterValue = filter.dataset.filter;

        ruleCards.forEach(card => {
            const categories = (card.dataset.category || "").split(" ");

            if (filterValue === "all" || categories.includes(filterValue)) {
                card.style.display = "flex";
            } else {
                card.style.display = "none";
            }
        });
    });
});


/* ============================================================
   МОДАЛКА ПРАВИЛ
   ============================================================ */

const ruleModal = document.getElementById("rule-modal");
const ruleModalClose = document.getElementById("rule-modal-close");
const ruleModalBadge = document.getElementById("rule-modal-badge");
const ruleModalIcon = document.getElementById("rule-modal-icon");
const ruleModalTitle = document.getElementById("rule-modal-title");
const ruleModalPoints = document.getElementById("rule-modal-points");

const ruleButtons = document.querySelectorAll(".button_more");

ruleButtons.forEach(btn => {
    btn.addEventListener("click", () => {
        // Подставляем данные
        ruleModalBadge.textContent = btn.dataset.badge;
        ruleModalIcon.src = btn.dataset.icon;
        ruleModalTitle.textContent = btn.dataset.title;

        // Очищаем и добавляем пункт
        ruleModalPoints.innerHTML = "";
        const li = document.createElement("li");
        li.textContent = btn.dataset.text;
        ruleModalPoints.appendChild(li);

        // Открываем
        ruleModal.classList.add("active");
    });
});

ruleModalClose.addEventListener("click", () => {
    ruleModal.classList.remove("active");
});

ruleModal.addEventListener("click", (e) => {
    if (e.target === ruleModal) {
        ruleModal.classList.remove("active");
    }
});

document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
        ruleModal.classList.remove("active");
    }
});