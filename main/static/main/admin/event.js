
document.addEventListener("DOMContentLoaded", function () {
    const changelist = document.getElementById("changelist");
    const filter = document.getElementById("changelist-filter");

    if (!changelist || !filter) {
        return;
    }

    const title = filter.querySelector("h2");

    if (!title) {
        return;
    }

    // По умолчанию фильтры свёрнуты.
    filter.classList.remove("open");
    changelist.classList.add("filters-collapsed");
    changelist.classList.remove("filters-open");

    // Заголовок доступен и для мыши, и для клавиатуры.
    title.setAttribute("role", "button");
    title.setAttribute("tabindex", "0");
    title.setAttribute("aria-expanded", "false");

    function toggleFilters() {
        const isOpen = filter.classList.toggle("open");

        changelist.classList.toggle("filters-open", isOpen);
        changelist.classList.toggle("filters-collapsed", !isOpen);

        title.setAttribute("aria-expanded", String(isOpen));
    }

    title.addEventListener("click", toggleFilters);

    title.addEventListener("keydown", function (event) {
        if (event.key === "Enter" || event.key === " ") {
            event.preventDefault();
            toggleFilters();
        }
    });
});
