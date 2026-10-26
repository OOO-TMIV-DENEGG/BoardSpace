document.addEventListener("DOMContentLoaded", function () {
    const content = document.querySelector("#content");
    const main = document.querySelector("#content-main");
    const related = document.querySelector("#content-related");

    if (!content || !main || !related) {
        console.warn("Не найдены блоки главной страницы Django Admin.");
        return;
    }

    // Размещаем основной контент и последние действия в двух колонках.
    content.style.display = "grid";
    content.style.gridTemplateColumns = "minmax(0, 2fr) minmax(220px, 1fr)";
    content.style.alignItems = "start";
    content.style.columnGap = "20px";

    // Сбрасываем прежние настройки float и ширины.
    [main, related].forEach(function (element) {
        element.style.float = "none";
        element.style.width = "auto";
        element.style.minWidth = "0";
        element.style.margin = "0";
        element.style.boxSizing = "border-box";
    });
});
