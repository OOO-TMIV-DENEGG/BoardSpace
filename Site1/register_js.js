/* ============================================================
   REGISTER_JS.JS
   - Модалка регистрации
   - Валидация email (формат + MX)
   - Валидация телефона (Беларусь, +375)
   - Имитация OTP (код на телефон)
   - Отправка формы
   - Переключение регистрация ↔ вход
   ============================================================ */


/* ============================================================
   1. ЭЛЕМЕНТЫ
   ============================================================ */

// Модалки
const registerModal = document.getElementById("register-modal");
const loginModal = document.getElementById("login-modal");

// Регистрация
const registerForm   = document.getElementById("register-form");
const registerClose  = document.getElementById("register-modal-close");
const nameInput      = document.getElementById("register-name");
const emailInput     = document.getElementById("register-email");
const phoneInput     = document.getElementById("register-phone");
const passwordInput  = document.getElementById("register-password");
const password2Input = document.getElementById("register-password2");
const emailHint      = document.getElementById("email-hint");
const phoneHint      = document.getElementById("phone-hint");

// OTP
const sendCodeBtn = document.getElementById("send-code-btn");
const codeField   = document.getElementById("code-field");
const codeInput   = document.getElementById("register-code");
const codeHint    = document.getElementById("code-hint");

// Вход
const loginForm  = document.getElementById("login-form");
const loginClose = document.getElementById("login-modal-close");

// Ссылки переключения
const openLoginLink    = document.getElementById("open-login");
const openRegisterLink = document.getElementById("open-register");

// Профиль
const userProfile = document.querySelector(".user-profile");


/* ============================================================
   2. КОНСТАНТЫ ВАЛИДАЦИИ
   ============================================================ */

// Email: что-то @ домен . TLD (мин 2 буквы), без дефисов в начале/конце частей
const EMAIL_REGEX = /^[a-zA-Z0-9._%+-]+@([a-zA-Z0-9]([a-zA-Z0-9-]*[a-zA-Z0-9])?\.)+[a-zA-Z]{2,}$/;

// Телефон Беларуси: +375 (17|25|29|33|44) XXX-XX-XX
// Допускает +375, 80, скобки, пробелы, дефисы
const PHONE_REGEX = /^(\+375|80)\s?\(?(17|25|29|33|44)\)?\s?\d{3}[\s-]?\d{2}[\s-]?\d{2}$/;

// Время жизни OTP-кода
const CODE_TTL = 5 * 60 * 1000; // 5 минут

// Кэш проверенных доменов
const domainCache = new Map();


/* ============================================================
   3. ОТКРЫТИЕ / ЗАКРЫТИЕ МОДАЛОК
   ============================================================ */

// Открыть регистрацию по клику на профиль
if (userProfile) {
    userProfile.addEventListener("click", (e) => {
        e.preventDefault();
        registerModal.classList.add("active");
    });
}

// Закрыть регистрацию
if (registerClose) {
    registerClose.addEventListener("click", () => {
        registerModal.classList.remove("active");
    });
}

// Клик по оверлею — закрыть
if (registerModal) {
    registerModal.addEventListener("click", (e) => {
        if (e.target === registerModal) registerModal.classList.remove("active");
    });
}

if (loginModal) {
    loginModal.addEventListener("click", (e) => {
        if (e.target === loginModal) loginModal.classList.remove("active");
    });
}

// Escape — закрыть всё
document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
        if (registerModal) registerModal.classList.remove("active");
        if (loginModal)    loginModal.classList.remove("active");
    }
});


/* ============================================================
   4. ПЕРЕКЛЮЧЕНИЕ РЕГИСТРАЦИЯ ↔ ВХОД
   ============================================================ */

if (openLoginLink) {
    openLoginLink.addEventListener("click", (e) => {
        e.preventDefault();
        registerModal.classList.remove("active");
        loginModal.classList.add("active");
    });
}

if (openRegisterLink) {
    openRegisterLink.addEventListener("click", (e) => {
        e.preventDefault();
        loginModal.classList.remove("active");
        registerModal.classList.add("active");
    });
}

if (loginClose) {
    loginClose.addEventListener("click", () => {
        loginModal.classList.remove("active");
    });
}


/* ============================================================
   5. ВАЛИДАЦИЯ EMAIL
   ============================================================ */

// Проверка MX-записей домена через Cloudflare DNS-over-HTTPS
async function checkDomainMX(domain) {
    if (domainCache.has(domain)) return domainCache.get(domain);

    try {
        const res = await fetch(
            `https://cloudflare-dns.com/dns-query?name=${domain}&type=MX`,
            { headers: { "Accept": "application/dns-json" } }
        );
        const data = await res.json();
        const hasMX = Array.isArray(data.Answer) && data.Answer.length > 0;
        domainCache.set(domain, hasMX);
        return hasMX;
    } catch (err) {
        // Если DNS API недоступен — не блокируем пользователя
        console.warn("DNS check failed:", err);
        return true;
    }
}

// Установить состояние подсказки + класса у поля
function setFieldState(input, hint, state, message) {
    if (hint) {
        hint.textContent = message || "";
        hint.className = hint.className.replace(/\s?(valid|invalid)/g, "");
        if (state) hint.classList.add(state);
    }
    if (input) {
        input.classList.remove("valid", "invalid");
        if (state) input.classList.add(state);
    }
}

// Полная проверка email (формат + домен)
async function validateEmailField() {
    const email = emailInput.value.trim();

    if (email === "") {
        setFieldState(emailInput, emailHint, null, "");
        return false;
    }

    if (!EMAIL_REGEX.test(email)) {
        setFieldState(emailInput, emailHint, "invalid",
            "Введите корректный email (пример: ivan@example.com)");
        return false;
    }

    const domain = email.split("@")[1];
    setFieldState(emailInput, emailHint, null, "Проверяем домен...");

    const ok = await checkDomainMX(domain);

    if (!ok) {
        setFieldState(emailInput, emailHint, "invalid",
            "Домен не существует или не принимает почту");
        return false;
    }

    setFieldState(emailInput, emailHint, "valid", "✓ Email выглядит корректно");
    return true;
}


/* ============================================================
   6. ВАЛИДАЦИЯ ТЕЛЕФОНА (Беларусь)
   ============================================================ */

function validatePhoneField() {
    const phone = phoneInput.value.trim();

    if (phone === "") {
        setFieldState(phoneInput, phoneHint, null, "");
        return false;
    }

    if (!PHONE_REGEX.test(phone)) {
        setFieldState(phoneInput, phoneHint, "invalid",
            "Формат: +375 (29) 123-45-67");
        return false;
    }

    setFieldState(phoneInput, phoneHint, "valid", "✓ Номер корректный");
    return true;
}
/* ============================================================
   11. ВАЛИДАЦИЯ EMAIL И ТЕЛЕФОНА ДЛЯ ВХОДА
   ============================================================ */

const loginEmailInput = document.getElementById("login-email");
const loginPhoneInput = document.getElementById("login-phone");
const loginEmailHint  = document.getElementById("login-email-hint");
const loginPhoneHint  = document.getElementById("login-phone-hint");

// Проверка email во входе: формат + MX-записи домена
async function validateLoginEmail() {
    const email = loginEmailInput.value.trim();

    if (email === "") {
        setFieldState(loginEmailInput, loginEmailHint, null, "");
        return false;
    }

    // 1. Формат
    if (!EMAIL_REGEX.test(email)) {
        setFieldState(loginEmailInput, loginEmailHint, "invalid",
            "Введите корректный email (пример: ivan@example.com)");
        return false;
    }

    // 2. Домен (MX)
    const domain = email.split("@")[1];
    setFieldState(loginEmailInput, loginEmailHint, null, "Проверяем домен...");

    const ok = await checkDomainMX(domain);

    if (!ok) {
        setFieldState(loginEmailInput, loginEmailHint, "invalid",
            "Домен не существует или не принимает почту");
        return false;
    }

    setFieldState(loginEmailInput, loginEmailHint, "valid", "✓ Email корректный");
    return true;
}

// Проверка телефона во входе — без изменений
function validateLoginPhone() {
    const phone = loginPhoneInput.value.trim();

    if (phone === "") {
        setFieldState(loginPhoneInput, loginPhoneHint, null, "");
        return false;
    }

    if (!PHONE_REGEX.test(phone)) {
        setFieldState(loginPhoneInput, loginPhoneHint, "invalid",
            "Формат: +375 (29) 123-45-67");
        return false;
    }

    setFieldState(loginPhoneInput, loginPhoneHint, "valid", "✓ Номер корректный");
    return true;
}

// Живая валидация email (с задержкой, чтобы не спамить DNS API)
let loginEmailTimer = null;
if (loginEmailInput) {
    loginEmailInput.addEventListener("input", () => {
        clearTimeout(loginEmailTimer);
        loginEmailTimer = setTimeout(validateLoginEmail, 600);
    });
    loginEmailInput.addEventListener("blur", validateLoginEmail);
}

// Телефон — без задержки
if (loginPhoneInput) {
    loginPhoneInput.addEventListener("input", validateLoginPhone);
    loginPhoneInput.addEventListener("blur", validateLoginPhone);
}

/* ============================================================
   7. ЖИВАЯ ВАЛИДАЦИЯ ПРИ ВВОДЕ
   ============================================================ */

let emailTimer = null;

if (emailInput) {
    emailInput.addEventListener("input", () => {
        clearTimeout(emailTimer);
        emailTimer = setTimeout(validateEmailField, 600);
    });
    emailInput.addEventListener("blur", validateEmailField);
}

if (phoneInput) {
    phoneInput.addEventListener("input", validatePhoneField);
    phoneInput.addEventListener("blur", validatePhoneField);
}


/* ============================================================
   8. ИМИТАЦИЯ OTP — ОТПРАВКА КОДА
   ============================================================ */

let generatedCode = null;
let codeSentAt    = null;

if (sendCodeBtn) {
    sendCodeBtn.addEventListener("click", () => {
        // 1. Проверяем телефон перед отправкой
        if (!validatePhoneField()) {
            alert("Введите корректный номер телефона");
            return;
        }

        const phone = phoneInput.value.trim();

        // 2. Генерируем код
        generatedCode = String(Math.floor(1000 + Math.random() * 9000));
        codeSentAt    = Date.now();

        // 3. Показываем поле для кода
        codeField.style.display = "block";
        codeHint.textContent = `Код отправлен на ${phone} (демо: ${generatedCode})`;
        console.log("SMS-код (демо):", generatedCode);

        // 4. Блокируем кнопку на 30 секунд
        sendCodeBtn.disabled = true;
        let secondsLeft = 30;
        sendCodeBtn.textContent = `Повтор через ${secondsLeft}с`;

        const timer = setInterval(() => {
            secondsLeft--;
            if (secondsLeft <= 0) {
                clearInterval(timer);
                sendCodeBtn.disabled = false;
                sendCodeBtn.textContent = "Получить код";
            } else {
                sendCodeBtn.textContent = `Повтор через ${secondsLeft}с`;
            }
        }, 1000);
    });
}


/* ============================================================
   9. ОТПРАВКА ФОРМЫ РЕГИСТРАЦИИ
   ============================================================ */

registerForm.addEventListener("submit", async (e) => {
    e.preventDefault();

    const name      = nameInput.value.trim();
    const email     = emailInput.value.trim();
    const phone     = phoneInput.value.trim();
    const password  = passwordInput.value;
    const password2 = password2Input.value;
    const code      = codeInput ? codeInput.value.trim() : "";

    // 1. Имя
    if (name.length < 2) {
        alert("Введите имя (минимум 2 символа)");
        return;
    }

    // 2. Email — формат + домен
    const emailOk = await validateEmailField();
    if (!emailOk) {
        alert("Проверьте email — он введён неверно.");
        return;
    }

    // 3. Телефон — формат Беларуси
    if (!validatePhoneField()) {
        alert("Проверьте номер телефона — формат +375 (XX) XXX-XX-XX");
        return;
    }

    // 4. Пароль
    if (password !== password2) {
        alert("Пароли не совпадают!");
        return;
    }
    if (password.length < 6) {
        alert("Пароль должен быть минимум 6 символов!");
        return;
    }

    // 5. OTP-код
    if (!generatedCode) {
        alert("Сначала получите код подтверждения");
        return;
    }
    if (Date.now() - codeSentAt > CODE_TTL) {
        alert("Код истёк. Запросите новый.");
        return;
    }
    if (code !== generatedCode) {
        alert("Неверный код. Попробуйте снова.");
        return;
    }

    // 6. Успех
    console.log("Регистрация:", { name, email, phone });
    alert(`Спасибо, ${name}! Аккаунт создан.`);

    // 7. Сброс
    registerForm.reset();
    generatedCode = null;
    codeSentAt    = null;
    codeField.style.display = "none";
    codeHint.textContent = "";
    setFieldState(emailInput, emailHint, null, "");
    setFieldState(phoneInput, phoneHint, null, "");
    registerModal.classList.remove("active");
});

/* ============================================================
   12. ОТПРАВКА ФОРМЫ ВХОДА
   ============================================================ */

if (loginForm) {
    loginForm.addEventListener("submit", async (e) => {
        e.preventDefault();

        const email    = loginEmailInput.value.trim();
        const phone    = loginPhoneInput.value.trim();
        const password = document.getElementById("login-password").value;

        // 1. Email — формат + домен (MX)
        const emailOk = await validateLoginEmail();
        if (!emailOk) {
            alert("Проверьте email — он введён неверно.");
            return;
        }

        // 2. Телефон — формат Беларуси
        if (!validateLoginPhone()) {
            alert("Проверьте номер телефона — формат +375 (XX) XXX-XX-XX");
            return;
        }

        // 3. Пароль
        if (password.length < 6) {
            alert("Пароль должен быть минимум 6 символов!");
            return;
        }

        // 4. Успех
        console.log("Вход:", { email, phone, password });
        alert("Добро пожаловать!");

        loginForm.reset();
        setFieldState(loginEmailInput, loginEmailHint, null, "");
        setFieldState(loginPhoneInput, loginPhoneHint, null, "");
        loginModal.classList.remove("active");
    });
}
