/* ============================================================
   ХРАНИЛИЩЕ АККАУНТОВ (localStorage) — ДЕМО-ВЕРСИЯ
   ============================================================ */

const BS_USER_KEY = "bs_user";    // текущий вошедший пользователь
const BS_USERS_KEY = "bs_users";  // все зарегистрированные аккаунты

function bsGetUser() {
    try {
        return JSON.parse(localStorage.getItem(BS_USER_KEY));
    } catch (e) {
        return null;
    }
}

function bsSetUser(user) {
    localStorage.setItem(BS_USER_KEY, JSON.stringify(user));
}

function bsClearUser() {
    localStorage.removeItem(BS_USER_KEY);
}

function bsGetUsers() {
    try {
        const list = JSON.parse(localStorage.getItem(BS_USERS_KEY));
        return Array.isArray(list) ? list : [];
    } catch (e) {
        return [];
    }
}

function bsSaveUsers(list) {
    localStorage.setItem(BS_USERS_KEY, JSON.stringify(list));
}


/* ============================================================
   ШАПКА: имя пользователя + ссылки «Профиль» / «Кабинет»
   ============================================================ */

function bsUpdateHeader() {
    const user = bsGetUser();
    const profileLink = document.querySelector(".user-profile");
    const profileName = profileLink ? profileLink.querySelector("span") : null;
    const registerHint = document.querySelector(".register-hint");

    if (user) {
        if (profileName) profileName.textContent = String(user.name).split(" ")[0];
        if (profileLink) {
            profileLink.setAttribute("href", "profile.html");
            profileLink.setAttribute("title", "Личный кабинет");
        }
        if (registerHint) {
            registerHint.textContent = "Кабинет";
            registerHint.setAttribute("href", "profile.html");
        }
    } else {
        if (profileName) profileName.textContent = "User";
        if (profileLink) {
            profileLink.setAttribute("href", "#");
            profileLink.setAttribute("title", "Войти в аккаунт");
        }
        if (registerHint) {
            registerHint.textContent = "Регистрация";
            registerHint.setAttribute("href", "#");
        }
    }
}

bsUpdateHeader();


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
        // Уже вошли — просто идём в личный кабинет (href уже profile.html)
        if (bsGetUser()) return;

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

    // Сохраняем аккаунт и входим в него
    const users = bsGetUsers();
    const user = { name, email, phone, password, createdAt: new Date().toISOString() };
    const index = users.findIndex(u => u.email === email);

    if (index >= 0) {
        users[index] = { ...users[index], name, phone, password };
    } else {
        users.push(user);
    }

    bsSaveUsers(users);
    bsSetUser(index >= 0 ? users[index] : user);
    bsUpdateHeader();

    console.log("Регистрация:", { name, email, phone });

    registerForm.reset();
    registerModal.classList.remove("active");

    alert(`Спасибо, ${name}! Аккаунт создан. Открываем личный кабинет.`);
    window.location.href = "profile.html";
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

// Вход → Регистрация (или переход в кабинет, если уже вошли)
// id="open-register" встречается дважды: в шапке и в модалке входа,
// поэтому вешаем обработчик на ВСЕ элементы с этим id
const openRegisterLinks = document.querySelectorAll('[id="open-register"]');

openRegisterLinks.forEach(link => {
    link.addEventListener("click", (e) => {
        // Кнопка в шапке становится «Кабинет» — ведёт на profile.html
        if (bsGetUser()) return;

        e.preventDefault();
        if (loginModal) loginModal.classList.remove("active");
        registerModal.classList.add("active");
    });
});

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

        const users = bsGetUsers();
        const found = users.find(u => u.email === email);

        if (!found) {
            alert("Аккаунт не найден. Зарегистрируйтесь.");
            return;
        }

        if (found.password !== password) {
            alert("Неверный пароль!");
            return;
        }

        bsSetUser({
            name: found.name,
            email: found.email,
            phone: found.phone,
            createdAt: found.createdAt
        });
        bsUpdateHeader();

        console.log("Вход:", { email });

        loginForm.reset();
        loginModal.classList.remove("active");

        alert(`Добро пожаловать, ${found.name}!`);
        window.location.href = "profile.html";
    });
}
