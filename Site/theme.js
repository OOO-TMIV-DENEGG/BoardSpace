/* ============================================================
   ПЕРЕКЛЮЧАТЕЛЬ ТЕМЫ (для всех страниц)
   ============================================================ */

const themeToggle = document.getElementById("theme-toggle");

// Загружаем сохранённую тему
const savedTheme = localStorage.getItem("theme");

if (savedTheme === "light") {
    document.body.classList.add("light-theme");
    if (themeToggle) themeToggle.checked = true;
}

// Переключение
if (themeToggle) {
    themeToggle.addEventListener("change", () => {
        if (themeToggle.checked) {
            document.body.classList.add("light-theme");
            localStorage.setItem("theme", "light");
        } else {
            document.body.classList.remove("light-theme");
            localStorage.setItem("theme", "dark");
        }
    });
}