/* ============================================================
   ВСПЛЫВАЮЩИЕ УВЕДОМЛЕНИЯ
   Замена нативным alert(): не блокируют страницу и попадают в стиль.
   ============================================================ */

(function () {
    let host = null;

    function ensureHost() {
        if (!host) {
            host = document.createElement("div");
            host.className = "app-toasts";
            document.body.appendChild(host);
        }
        return host;
    }

    window.showToast = function (message, type) {
        const node = document.createElement("div");
        node.className = "app-toast" + (type ? " app-toast-" + type : "");
        node.setAttribute("role", "status");
        node.textContent = message;
        ensureHost().appendChild(node);

        requestAnimationFrame(function () {
            node.classList.add("is-visible");
        });

        setTimeout(function () {
            node.classList.remove("is-visible");
            setTimeout(function () {
                node.remove();
            }, 250);
        }, 4000);
    };
})();
