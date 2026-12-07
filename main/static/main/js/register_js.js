/* ============================================================
   REGISTER_JS.JS
   Модалка регистрации + входа + валидация + OTP (сервер)
   ============================================================ */


/* ============================================================
   1. ОБЩИЕ ФУНКЦИИ ВАЛИДАЦИИ (используются и другими страницами)
   ============================================================ */

// Email: имя @ домен . TLD (TLD от 2 символов), плюс проверка домена через DNS
const EMAIL_REGEX = /^[a-zA-Z0-9._%+-]+@([a-zA-Z0-9]([a-zA-Z0-9-]*[a-zA-Z0-9])?\.)+[a-zA-Z]{2,}$/;

// Формат телефонов: +375 / 80, коды 17, 25, 29, 33, 44
const PHONE_REGEX = /^(\+375|80)\s?\(?(17|25|29|33|44)\)?\s?\d{3}[\s-]?\d{2}[\s-]?\d{2}$/;

// Кэш доменов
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

// Универсальная функция состояния поля + подсказки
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

// CSRF-токен из формы
function getCsrf(form) {
    const el = form.querySelector("[name=csrfmiddlewaretoken]");
    return el ? el.value : "";
}

// POST-запрос с формой
async function postForm(url, form, extra = {}) {
    const fd = new FormData(form);
    for (const [k, v] of Object.entries(extra)) fd.set(k, v);
    const res = await fetch(url, {
        method: "POST",
        headers: { "X-Requested-With": "XMLHttpRequest" },
        body: fd,
    });
    return res.json();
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
const loginTabs       = document.querySelectorAll(".login-tab");
const loginPhoneField = document.getElementById("login-phone-field");
const loginEmailField = document.getElementById("login-email-field");
let loginMode = "phone";

// Ссылки переключения
const openLoginLink    = document.getElementById("open-login");
const openRegisterLink = document.getElementById("open-register");

// Кнопка профиля (для гостей открывает вход)
const userOpenLogin = document.getElementById("user-open-login");

// Время жизни OTP на сервере — 10 минут
const CODE_TTL = 10 * 60 * 1000;


/* ============================================================
   3. ОТКРЫТИЕ / ЗАКРЫТИЕ МОДАЛОК
   ============================================================ */

if (userOpenLogin) {
    userOpenLogin.addEventListener("click", (e) => {
        e.preventDefault();
        loginModal.classList.add("active");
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
   4.1. ВХОД: ПЕРЕКЛЮЧЕНИЕ «ТЕЛЕФОН / EMAIL»
   ============================================================ */

loginTabs.forEach(tab => {
    tab.addEventListener("click", () => {
        loginMode = tab.dataset.loginMode;
        loginTabs.forEach(t => t.classList.toggle("active", t === tab));
        if (loginPhoneField) loginPhoneField.hidden = loginMode !== "phone";
        if (loginEmailField) loginEmailField.hidden = loginMode !== "email";
        if (loginMode === "phone" && loginEmailInput) loginEmailInput.value = "";
        if (loginMode === "email" && loginPhoneInput) loginPhoneInput.value = "";
    });
});


/* ============================================================
   5. ЖИВАЯ ВАЛИДАЦИЯ ПОЛЕЙ
   ============================================================ */

bindLiveValidation(emailInput, emailHint, validateEmail, 600);
bindLiveValidation(phoneInput, phoneHint, validatePhone);

bindLiveValidation(loginEmailInput, loginEmailHint, validateEmail, 600);
bindLiveValidation(loginPhoneInput, loginPhoneHint, validatePhone);


/* ============================================================
   6. OTP — ОТПРАВКА КОДА НА СЕРВЕР (SMS-заглушка)
   ============================================================ */

if (sendCodeBtn) {
    sendCodeBtn.addEventListener("click", async () => {
        if (!validatePhone(phoneInput, phoneHint)) {
            showToast("Проверьте номер телефона");
            return;
        }

        const phone = phoneInput.value.trim();

        sendCodeBtn.disabled = true;
        sendCodeBtn.textContent = "Отправляем...";

        try {
            const data = await postForm("/accounts/send-code/", registerForm, { phone });

            if (!data.ok) {
                showToast(data.error || "Не удалось отправить код");
                sendCodeBtn.disabled = false;
                sendCodeBtn.textContent = "Получить код";
                return;
            }

            codeField.style.display = "block";
            // Демо-режим: сервер не шлёт настоящую SMS и показывает код здесь
            codeHint.textContent = `Код отправлен на ${phone} (демо: ${data.demo_code})`;

            let secondsLeft = 30;
            sendCodeBtn.textContent = `Повторная отправка ${secondsLeft}с`;

            const timer = setInterval(() => {
                secondsLeft--;
                if (secondsLeft <= 0) {
                    clearInterval(timer);
                    sendCodeBtn.disabled = false;
                    sendCodeBtn.textContent = "Получить код";
                } else {
                    sendCodeBtn.textContent = `Повторная отправка ${secondsLeft}с`;
                }
            }, 1000);
        } catch (err) {
            console.error(err);
            showToast("Ошибка сети. Попробуйте ещё раз.");
            sendCodeBtn.disabled = false;
            sendCodeBtn.textContent = "Получить код";
        }
    });
}


/* ============================================================
   7. ОТПРАВКА РЕГИСТРАЦИИ НА СЕРВЕР
   ============================================================ */

registerForm.addEventListener("submit", async (e) => {
    e.preventDefault();

    const name      = nameInput.value.trim();
    const phone     = phoneInput.value.trim();
    const password  = passwordInput.value;
    const password2 = password2Input.value;
    const code      = codeInput ? codeInput.value.trim() : "";

    if (name.length < 2) {
        showToast("Введите имя (минимум 2 символа)");
        return;
    }

    if (!validatePhone(phoneInput, phoneHint)) {
        showToast("Проверьте номер телефона — формат +375 (XX) XXX-XX-XX");
        return;
    }

    if (password !== password2) {
        showToast("Пароли не совпадают!");
        return;
    }
    if (password.length < 6) {
        showToast("Пароль должен быть минимум 6 символов!");
        return;
    }

    if (!code) {
        showToast("Пожалуйста, получите код подтверждения.");
        return;
    }

    try {
        const data = await postForm("/accounts/register/", registerForm);

        if (!data.ok) {
            showToast(data.error || "Не удалось зарегистрироваться");
            return;
        }

        showToast(`Добро пожаловать, ${data.name}! Вы вошли в аккаунт.`);
        window.location.reload(); // перезагрузка: шапка покажет аккаунт
    } catch (err) {
        console.error(err);
        showToast("Ошибка сети. Попробуйте ещё раз.");
    }
});


/* ============================================================
   8. ОТПРАВКА ВХОДА НА СЕРВЕР
   ============================================================ */

if (loginForm) {
    loginForm.addEventListener("submit", async (e) => {
        e.preventDefault();

        if (loginMode === "phone") {
            if (!validatePhone(loginPhoneInput, loginPhoneHint)) {
                showToast("Проверьте номер телефона — формат +375 (XX) XXX-XX-XX");
                return;
            }
        } else if (!await validateEmail(loginEmailInput, loginEmailHint)) {
            showToast("Проверьте email — он введён неверно.");
            return;
        }

        const password = document.getElementById("login-password").value;
        if (password.length < 6) {
            showToast("Пароль должен быть минимум 6 символов!");
            return;
        }

        try {
            const data = await postForm("/accounts/login/", loginForm);

            if (!data.ok) {
                showToast(data.error || "Не удалось войти");
                return;
            }

            showToast(`С возвращением, ${data.name}!`);
            window.location.reload();
        } catch (err) {
            console.error(err);
            showToast("Ошибка сети. Попробуйте ещё раз.");
        }
    });
}
