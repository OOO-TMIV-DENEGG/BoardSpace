const filters_cards = document.querySelectorAll(".filters_button");

if (filters_cards.length > 0) {
    filters_cards[0].classList.add("active");
}

filters_cards.forEach(card => {
    card.addEventListener("click", () => {
        filters_cards.forEach(c => c.classList.remove("active"));
        card.classList.add("active");
    });
});