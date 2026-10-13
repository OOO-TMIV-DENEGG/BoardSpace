/* ============================================================
   REGISTER_JS.JS
   Общие функции валидации + регистрация + вход
   ============================================================ */


/* ============================================================
   1. ОБЩИЕ РЕГУЛЯРКИ И ФУНКЦИИ ВАЛИДАЦИИ
   (используются во всех формах: регистрация, вход, запись)
   ============================================================ */

// Email: что-то @ домен . TLD (мин 2 буквы), без дефисов в начале/конце частей
const EMAIL_REGEX = /^[a-zA-Z0-9._%+-]+@([a-zA-Z0-9]([a-zA-Z0-9-]*[a-zA-Z0-9])?\.)+[a-zA-Z]{2,}$/;

// Телефон Беларуси: +375 / 80, коды 17, 25, 29, 33, 44
const PHONE_REGEX = /^(\+375|80)\s?\(?(17|25|29|33|44)\)?\s?\d{3}[\s-]?\d{2}[\s-]?\d{2}$/;

// Кэш проверенных доменов
const domainCache = new Map();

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
        console.warn("DNS check failed:", err);
        return true; // не блокируем, если API недоступен
    }
}

// Универсальная подсветка поля + подсказка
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

// Проверка email: формат + MX
async function validateEmail(input, hint) {
    const email = input.value.trim();

    if (email === "") {
        setFieldState(input, hint, null, "");
        return false;
    }

    if (!EMAIL_REGEX.test(email)) {
        setFieldState(input, hint, "invalid",
            "Введите корректный email (пример: ivan@example.com)");
        return false;
    }

    const domain = email.split("@")[1];
    setFieldState(input, hint, null, "Проверяем домен...");

    const ok = await checkDomainMX(domain);

    if (!ok) {
        setFieldState(input, hint, "invalid",
            "Домен не существует или не принимает почту");
        return false;
    }

    setFieldState(input, hint, "valid", "✓ Email корректный");
    return true;
}

// Проверка телефона: формат Беларуси
function validatePhone(input, hint) {
    const phone = input.value.trim();

    if (phone === "") {
        setFieldState(input, hint, null, "");
        return false;
    }

    if (!PHONE_REGEX.test(phone)) {
        setFieldState(input, hint, "invalid",
            "Формат: +375 (29) 123-45-67");
        return false;
    }

    setFieldState(input, hint, "valid", "✓ Номер корректный");
    return true;
}

// Живая валидация: при вводе и blur
function bindLiveValidation(input, hint, validator, delay = 0) {
    if (!input) return;

    let timer = null;

    input.addEventListener("input", () => {
        if (delay > 0) {
            clearTimeout(timer);
            timer = setTimeout(() => validator(input, hint), delay);
        } else {
            validator(input, hint);
        }
    });

    input.addEventListener("blur", () => validator(input, hint));
}


/* ============================================================
   2. ЭЛЕМЕНТЫ
   ============================================================ */

const registerModal = document.getElementById("register-modal");
const loginModal    = document.getElementById("login-modal");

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
const loginForm       = document.getElementById("login-form");
const loginClose      = document.getElementById("login-modal-close");
const loginEmailInput = document.getElementById("login-email");
const loginPhoneInput = document.getElementById("login-phone");
const loginEmailHint  = document.getElementById("login-email-hint");
const loginPhoneHint  = document.getElementById("login-phone-hint");

// Ссылки переключения
const openLoginLink    = document.getElementById("open-login");
const openRegisterLink = document.getElementById("open-register");

// Профиль
const userProfile = document.querySelector(".user-profile");

// Время жизни OTP
const CODE_TTL = 5 * 60 * 1000;


/* ============================================================
   3. ОТКРЫТИЕ / ЗАКРЫТИЕ МОДАЛОК
   ============================================================ */

if (userProfile) {
    userProfile.addEventListener("click", (e) => {
        e.preventDefault();
        registerModal.classList.add("active");
    });
}

if (registerClose) {
    registerClose.addEventListener("click", () => {
        registerModal.classList.remove("active");
    });
}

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
   5. ЖИВАЯ ВАЛИДАЦИЯ
   ============================================================ */

bindLiveValidation(emailInput, emailHint, validateEmail, 600);
bindLiveValidation(phoneInput, phoneHint, validatePhone);

bindLiveValidation(loginEmailInput, loginEmailHint, validateEmail, 600);
bindLiveValidation(loginPhoneInput, loginPhoneHint, validatePhone);


/* ============================================================
   6. ИМИТАЦИЯ OTP — ОТПРАВКА КОДА
   ============================================================ */

let generatedCode = null;
let codeSentAt    = null;

if (sendCodeBtn) {
    sendCodeBtn.addEventListener("click", () => {
        if (!validatePhone(phoneInput, phoneHint)) {
            alert("Введите корректный номер телефона");
            return;
        }

        const phone = phoneInput.value.trim();

        generatedCode = String(Math.floor(1000 + Math.random() * 9000));
        codeSentAt    = Date.now();

        codeField.style.display = "block";
        codeHint.textContent = `Код отправлен на ${phone} (демо: ${generatedCode})`;
        console.log("SMS-код (демо):", generatedCode);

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
   7. ОТПРАВКА ФОРМЫ РЕГИСТРАЦИИ
   ============================================================ */

registerForm.addEventListener("submit", async (e) => {
    e.preventDefault();

    const name      = nameInput.value.trim();
    const email     = emailInput.value.trim();
    const phone     = phoneInput.value.trim();
    const password  = passwordInput.value;
    const password2 = password2Input.value;
    const code      = codeInput ? codeInput.value.trim() : "";

    if (name.length < 2) {
        alert("Введите имя (минимум 2 символа)");
        return;
    }

    if (!await validateEmail(emailInput, emailHint)) {
        alert("Проверьте email — он введён неверно.");
        return;
    }

    if (!validatePhone(phoneInput, phoneHint)) {
        alert("Проверьте номер телефона — формат +375 (XX) XXX-XX-XX");
        return;
    }

    if (password !== password2) {
        alert("Пароли не совпадают!");
        return;
    }
    if (password.length < 6) {
        alert("Пароль должен быть минимум 6 символов!");
        return;
    }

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

    console.log("Регистрация:", { name, email, phone });
    alert(`Спасибо, ${name}! Аккаунт создан.`);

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
   8. ОТПРАВКА ФОРМЫ ВХОДА
   ============================================================ */

if (loginForm) {
    loginForm.addEventListener("submit", async (e) => {
        e.preventDefault();

        const email    = loginEmailInput.value.trim();
        const phone    = loginPhoneInput.value.trim();
        const password = document.getElementById("login-password").value;

        if (!await validateEmail(loginEmailInput, loginEmailHint)) {
            alert("Проверьте email — он введён неверно.");
            return;
        }

        if (!validatePhone(loginPhoneInput, loginPhoneHint)) {
            alert("Проверьте номер телефона — формат +375 (XX) XXX-XX-XX");
            return;
        }

        if (password.length < 6) {
            alert("Пароль должен быть минимум 6 символов!");
            return;
        }

        console.log("Вход:", { email, phone, password });
        alert("Добро пожаловать!");

        loginForm.reset();
        setFieldState(loginEmailInput, loginEmailHint, null, "");
        setFieldState(loginPhoneInput, loginPhoneHint, null, "");
        loginModal.classList.remove("active");
    });
}