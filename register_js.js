/* ============================================================
   МОДАЛКА РЕГИСТРАЦИИ
   ============================================================ */

const registerModal = document.getElementById("register-modal");
const registerClose = document.getElementById("register-modal-close");
const registerForm = document.getElementById("register-form");

// Открытие по клику на профиль — предложение войти
const userProfile = document.querySelector(".user-profile");

if (userProfile) {
    userProfile.addEventListener("click", (e) => {
        e.preventDefault();
        registerModal.classList.remove("active");
        loginModal.classList.add("active");
    });
}

// Закрытие
registerClose.addEventListener("click", () => {
    registerModal.classList.remove("active");
});

registerModal.addEventListener("click", (e) => {
    if (e.target === registerModal) {
        registerModal.classList.remove("active");
    }
});

document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
        registerModal.classList.remove("active");
    }
});

// Отправка формы
registerForm.addEventListener("submit", (e) => {
    e.preventDefault();

    const name = document.getElementById("register-name").value;
    const email = document.getElementById("register-email").value;
    const phone = document.getElementById("register-phone").value;
    const password = document.getElementById("register-password").value;
    const password2 = document.getElementById("register-password2").value;

    // Проверка пароля
    if (password !== password2) {
        alert("Пароли не совпадают!");
        return;
    }

    if (password.length < 6) {
        alert("Пароль должен быть минимум 6 символов!");
        return;
    }

    console.log("Регистрация:", { name, email, phone });

    alert(`Спасибо, ${name}! Аккаунт создан.`);

    registerForm.reset();
    registerModal.classList.remove("active");
});


/* ============================================================
   ПЕРЕКЛЮЧЕНИЕ РЕГИСТРАЦИЯ ↔ ВХОД
   ============================================================ */

const loginModal = document.getElementById("login-modal");
const loginClose = document.getElementById("login-modal-close");
const loginForm = document.getElementById("login-form");

// Регистрация → Вход
const openLoginLink = document.getElementById("open-login");

if (openLoginLink) {
    openLoginLink.addEventListener("click", (e) => {
        e.preventDefault();
        registerModal.classList.remove("active");
        loginModal.classList.add("active");
    });
}

// Вход → Регистрация
const openRegisterLink = document.getElementById("open-register");

if (openRegisterLink) {
    openRegisterLink.addEventListener("click", (e) => {
        e.preventDefault();
        loginModal.classList.remove("active");
        registerModal.classList.add("active");
    });
}

// Закрытие модалки входа
if (loginClose) {
    loginClose.addEventListener("click", () => {
        loginModal.classList.remove("active");
    });
}

if (loginModal) {
    loginModal.addEventListener("click", (e) => {
        if (e.target === loginModal) {
            loginModal.classList.remove("active");
        }
    });
}

document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
        if (loginModal) loginModal.classList.remove("active");
        if (registerModal) registerModal.classList.remove("active");
    }
});

// Отправка формы входа
if (loginForm) {
    loginForm.addEventListener("submit", (e) => {
        e.preventDefault();

        const email = document.getElementById("login-email").value;
        const password = document.getElementById("login-password").value;

        console.log("Вход:", { email, password });

        alert(`Добро пожаловать!`);

        loginForm.reset();
        loginModal.classList.remove("active");
    });
}