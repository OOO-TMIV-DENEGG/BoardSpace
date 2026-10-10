const burger = document.getElementById("burger");
const links = document.querySelector(".links");

if (burger && links) {
    burger.addEventListener("click", () => {
        links.classList.toggle("active");
    });
}