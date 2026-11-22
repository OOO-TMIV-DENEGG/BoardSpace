/* ============================================================
   SNAKE_JS.JS
   Змейка на игровом столе: кости-еда, сукно, счёт, рекорд.
   Поле замкнуто: края сквозные — выходишь справа, входишь слева.
   Управление: стрелки / WASD, рестарт — Пробел или клик.
   ============================================================ */

(function () {
    'use strict';

    var canvas = document.getElementById('snake-canvas');
    if (!canvas) return;

    var lengthEl = document.getElementById('snake-length');
    var pointsEl = document.getElementById('snake-points');
    var bestLenEl = document.getElementById('snake-best-length');
    var bestPtsEl = document.getElementById('snake-best-points');
    var statusEl = document.getElementById('snake-status');

    function announce(text) {
        if (statusEl) statusEl.textContent = text;
    }

    var BEST_LEN_KEY = 'snake_best_length';
    var BEST_PTS_KEY = 'snake_best_points';

    // Поле 20x20 клеток, логический размер 600x600
    var GRID = 20;
    var BASE = 600;
    var CELL = BASE / GRID;

    var SPEED_START = 120;  // мс на клетку
    var SPEED_STEP = 3;     // ускорение за каждую кость
    var SPEED_MIN = 70;

    // спринт: удерживаешь текущее направление — змейка постепенно ускоряется
    var HOLD_DELAY = 250;       // мс удержания до начала ускорения (раньше — отзывчивее)
    var HOLD_RAMP = 3;          // чем делится hold сверх задержки (меньше — быстрее разгон)
    var HOLD_MAX_BOOST = 50;    // максимальное ускорение, мс от базового тика
    var keysHeld = {};          // code -> { x, y }
    var holdMs = 0;             // сколько мс уже удерживается текущее направление
    var prevFrame = 0;

    var STATE_READY = 'ready';
    var STATE_RUNNING = 'running';
    var STATE_PAUSED = 'paused';
    var STATE_OVER = 'over';

    var ctx = canvas.getContext('2d');
    var dpr = Math.min(window.devicePixelRatio || 1, 2);

    // Бэкинг-стор с учётом плотности пикселей (чёткие линии)
    canvas.width = BASE * dpr;
    canvas.height = BASE * dpr;
    ctx.scale(dpr, dpr);

    var state = STATE_READY;
    var snake = [];
    var prevSnake = [];      // позиции сегментов до текущего тика (для плавности)
    var dir = { x: 1, y: 0 };
    var dirQueue = [];       // буфер направлений (до 3 ходов)
    var dice = [];           // кубики на поле: { x, y, value, born }
    var points = 0;          // очки: сумма граней собранных костей
    var length = 3;          // длина змейки (сегменты)
    var bestLength = 3;
    var bestPoints = 0;
    var tickMs = SPEED_START;
    var lastTick = 0;
    var rafId = null;

    // ---------- утилиты ----------

    function themeColors() {
        var light = document.body.classList.contains('light-theme');
        return {
            felt: getComputedStyle(canvas).backgroundColor,
            grid: light ? 'rgba(0, 0, 0, 0.05)' : 'rgba(255, 255, 255, 0.04)',
            snake: light ? '#6243ba' : '#a48fff',
            snakeHead: light ? '#4e3491' : '#7b51d3',
            eyes: '#15152c',
            dieFace: light ? '#ffffff' : '#f2f1f5',
            dieBorder: light ? 'rgba(0, 0, 0, 0.18)' : 'rgba(255, 255, 255, 0.25)',
            pips: '#1f2240',
            text: light ? '#1a1d2e' : '#f2f1f5',
            muted: light ? '#6b7089' : '#9992a3',
            overlay: light ? 'rgba(245, 246, 250, 0.82)' : 'rgba(13, 18, 32, 0.82)',
        };
    }

    function loadBest() {
        var bl = 3, bp = 0;
        try {
            bl = parseInt(localStorage.getItem(BEST_LEN_KEY) || '3', 10);
            bp = parseInt(localStorage.getItem(BEST_PTS_KEY) || '0', 10);
        } catch (err) { bl = 3; bp = 0; }
        bestLength = isNaN(bl) ? 3 : bl;
        bestPoints = isNaN(bp) ? 0 : bp;
        bestLenEl.textContent = String(bestLength);
        bestPtsEl.textContent = String(bestPoints);
    }

    function saveBest() {
        if (length > bestLength) {
            bestLength = length;
            try { localStorage.setItem(BEST_LEN_KEY, String(bestLength)); } catch (err) { /* приватный режим */ }
            bestLenEl.textContent = String(bestLength);
        }
        if (points > bestPoints) {
            bestPoints = points;
            try { localStorage.setItem(BEST_PTS_KEY, String(bestPoints)); } catch (err) { /* приватный режим */ }
            bestPtsEl.textContent = String(bestPoints);
        }
    }

    function updateScore() {
        lengthEl.textContent = String(length);
        pointsEl.textContent = String(points);
    }

    // ---------- логика ----------

    function resetGame() {
        snake = [
            { x: 10, y: 10 },
            { x: 9, y: 10 },
            { x: 8, y: 10 },
        ];
        dir = { x: 1, y: 0 };
        dirQueue = [];
        prevSnake = snake.map(function (s) { return { x: s.x, y: s.y }; });
        dice = [];
        points = 0;
        length = snake.length;
        tickMs = SPEED_START;
        holdMs = 0;
        updateScore();
        placeDie();
        state = STATE_READY;
        lastTick = performance.now();
        announce('Новая партия. Нажми стрелку, чтобы начать.');
    }

    var DICE_ON_FIELD = 10; // кубиков одновременно на поле

    function spawnDice() {
        var free = [];
        var taken = {};
        snake.forEach(function (s) { taken[s.x + ':' + s.y] = true; });
        dice.forEach(function (d) { taken[d.x + ':' + d.y] = true; });
        for (var x = 0; x < GRID; x++) {
            for (var y = 0; y < GRID; y++) {
                if (!taken[x + ':' + y]) free.push({ x: x, y: y });
            }
        }
        // добираем кубики до нужного количества (сколько осталось свободных клеток)
        while (dice.length < DICE_ON_FIELD && free.length) {
            var idx = Math.floor(Math.random() * free.length);
            var cell = free.splice(idx, 1)[0];
            dice.push({ x: cell.x, y: cell.y, value: 1 + Math.floor(Math.random() * 6), born: performance.now() });
        }
    }

    // одна кость: ближняя к голове (для совместимости с прежней логикой рендера)
    function placeDie() { spawnDice(); }

    function setDirection(dx, dy) {
        if (state === STATE_READY) state = STATE_RUNNING;
        if (state !== STATE_RUNNING) return;

        // Буфер на 3 хода: быстрые двойные повороты не теряются.
        var last = dirQueue.length ? dirQueue[dirQueue.length - 1] : dir;
        if (last.x === dx && last.y === dy) return;          // то же направление
        if (last.x === -dx && last.y === -dy) return;        // разворот на 180
        if (dirQueue.length >= 3) return;
        dirQueue.push({ x: dx, y: dy });
    }

    function step() {
        prevSnake = snake.map(function (s) { return { x: s.x, y: s.y }; });

        // берём из буфера первый валидный поворот
        while (dirQueue.length) {
            var nd = dirQueue.shift();
            if (!(dir.x === -nd.x && dir.y === -nd.y)) {
                dir = nd;
                holdMs = 0; // спрут начинается заново после каждого поворота
                break;
            }
        }

        // сквозные края: вышли за границу — появились с противоположной стороны
        var head = {
            x: (snake[0].x + dir.x + GRID) % GRID,
            y: (snake[0].y + dir.y + GRID) % GRID,
        };

        // свой хвост (хвост уйдёт, если кость не съедена)
        var eatenIdx = -1;
        for (var di = 0; di < dice.length; di++) {
            if (dice[di].x === head.x && dice[di].y === head.y) { eatenIdx = di; break; }
        }
        var willEat = eatenIdx >= 0;
        var bodyLimit = willEat ? snake.length : snake.length - 1;
        for (var i = 0; i < bodyLimit; i++) {
            if (snake[i].x === head.x && snake[i].y === head.y) {
                return gameOver();
            }
        }

        snake.unshift(head);

        if (willEat) {
            points += dice[eatenIdx].value; // очки = число на грани кубика
            length = snake.length;          // длина = сегменты (+1 за косточку)
            dice.splice(eatenIdx, 1);
            updateScore();
            pulseScore();
            spawnRing(head);
            tickMs = Math.max(SPEED_MIN, SPEED_START - points * SPEED_STEP);
            spawnDice(); // добираем до 10 кубиков
        } else {
            snake.pop();
        }
    }

    function gameOver() {
        state = STATE_OVER;
        deathAt = performance.now();
        saveBest();
        submitScore();
        announce('Игра окончена. Длина: ' + length + ', очки: ' + points + '. Пробел или клик — сыграть ещё.');
    }

    function togglePause() {
        if (state === STATE_RUNNING) {
            state = STATE_PAUSED;
            announce('Пауза. Нажми P, чтобы продолжить.');
        } else if (state === STATE_PAUSED) {
            state = STATE_RUNNING;
            announce('Игра продолжается.');
            lastTick = performance.now();
        }
    }

    function pauseIfRunning() {
        if (state === STATE_RUNNING) state = STATE_PAUSED;
    }

    // микро-пульс счёта при съедании (уважает prefers-reduced-motion)
    var reducedMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    function pulseScore() {
        if (reducedMotion) return;
        [lengthEl, pointsEl].forEach(function (el) {
            el.classList.remove('snake_pulse');
            void el.offsetWidth; // перезапуск анимации
            el.classList.add('snake_pulse');
        });
    }

    // ---------- отрисовка ----------

    function roundRect(x, y, w, h, r) {
        ctx.beginPath();
        ctx.moveTo(x + r, y);
        ctx.arcTo(x + w, y, x + w, y + h, r);
        ctx.arcTo(x + w, y + h, x, y + h, r);
        ctx.arcTo(x, y + h, x, y, r);
        ctx.arcTo(x, y, x + w, y, r);
        ctx.closePath();
    }

    // пипсы на грани кости: позиции на сетке 3x3
    var PIP_LAYOUT = {
        1: [4],
        2: [0, 8],
        3: [0, 4, 8],
        4: [0, 2, 6, 8],
        5: [0, 2, 4, 6, 8],
        6: [0, 2, 3, 5, 6, 8],
    };

    // pop-анимация появления кости (scale 0.4 -> 1 за 200 мс)
    function dieScale(d, now) {
        if (!d.born || reducedMotion) return 1;
        var t = Math.min(1, (now - d.born) / 200);
        var eased = 1 - Math.pow(1 - t, 3); // easeOutCubic
        return 0.4 + 0.6 * eased;
    }

    function drawDie(c, colors, now) {
        var scale = dieScale(c, now);
        var size = Math.max(2, CELL * 0.72 * scale);
        var pad = (CELL - size) / 2;
        var x = c.x * CELL + pad;
        var y = c.y * CELL + pad;
        var r = Math.min(size / 2, size * 0.24);

        ctx.fillStyle = colors.dieFace;
        roundRect(x, y, size, size, r);
        ctx.fill();
        ctx.strokeStyle = colors.dieBorder;
        ctx.lineWidth = 1;
        ctx.stroke();

        var pip = size * 0.14;
        var cell3 = size / 3;
        var slots = PIP_LAYOUT[c.value] || PIP_LAYOUT[1];
        ctx.fillStyle = colors.pips;
        slots.forEach(function (slot) {
            var sx = slot % 3;
            var sy = Math.floor(slot / 3);
            var px = x + cell3 * sx + cell3 / 2 - pip / 2;
            var py = y + cell3 * sy + cell3 / 2 - pip / 2;
            ctx.beginPath();
            ctx.arc(px + pip / 2, py + pip / 2, pip / 2, 0, Math.PI * 2);
            ctx.fill();
        });
    }

    // интерполированная позиция сегмента: позиция до тика -> текущая.
    // Каждый сегмент честно движется из своей прошлой клетки — хвост не «телепортируется».
    // Края поля сквозные: дельту берём по кратчайшей дуге тора, чтобы сегмент
    // уезжал за край, а не тянулся через всё поле.
    function segmentPos(i, t) {
        var cur = snake[i];
        var prev = prevSnake[i] || cur;
        var dx = cur.x - prev.x;
        var dy = cur.y - prev.y;
        if (dx > GRID / 2) dx -= GRID; else if (dx < -GRID / 2) dx += GRID;
        if (dy > GRID / 2) dy -= GRID; else if (dy < -GRID / 2) dy += GRID;
        return {
            x: prev.x + dx * t,
            y: prev.y + dy * t,
        };
    }

    // скругление угла ленты: квадратичная кривая через угол клетки
    function bendPoint(ax, ay, corner, b, radiusCells) {
        // возвращает пару точек (до угла, после угла) для quadraticCurveTo
        var cut = Math.max(0, Math.min(0.5, radiusCells));
        return {
            p1: { x: corner.x + (ax - corner.x) * cut, y: corner.y + (ay - corner.y) * cut },
            p2: { x: corner.x + (b.x - corner.x) * cut, y: corner.y + (b.y - corner.y) * cut },
        };
    }

    // непрерывный корпус змейки: лента через интерполированные центры сегментов.
    // На сквозных краях сегмент уходит за одну сторону и входит с противоположной:
    // ленту рвём на прогоны, а шов рисуем дважды — с обеих сторон поля.
    function drawSnake(colors, t) {
        var w = CELL * 0.72;
        var half = w / 2;

        ctx.lineJoin = 'round';
        ctx.lineCap = 'round';

        var pts = [];
        for (var i = 0; i < snake.length; i++) {
            var p = segmentPos(i, t);
            pts.push({ x: p.x * CELL + CELL / 2, y: p.y * CELL + CELL / 2 });
        }

        // разбиваем на прогоны: соседние точки дальше 1.5 клетки — шов замыкания поля
        var runs = [[]];
        for (var s = 0; s < pts.length; s++) {
            var cur = pts[s];
            var prevPt = runs[runs.length - 1][runs[runs.length - 1].length - 1];
            if (prevPt && (Math.abs(cur.x - prevPt.x) > CELL * 1.5 || Math.abs(cur.y - prevPt.y) > CELL * 1.5)) {
                runs.push([]);
            }
            runs[runs.length - 1].push(cur);
        }

        // одна дуга ленты; off = BASE рисует её копию на противоположной стороне шва
        function strokeArc(run, off) {
            ctx.beginPath();
            ctx.moveTo(run[0].x + off, run[0].y);
            for (var i = 1; i < run.length - 1; i++) {
                // скругляем угол: линия до точки среза, дуга через угол, линия после
                var bend = bendPoint(run[i - 1].x + off, run[i - 1].y, run[i], run[i + 1], 0.35);
                ctx.lineTo(bend.p1.x, bend.p1.y);
                ctx.quadraticCurveTo(run[i].x + off, run[i].y + off, bend.p2.x, bend.p2.y);
            }
            if (run.length > 1) {
                ctx.lineTo(run[run.length - 1].x + off, run[run.length - 1].y);
            }
            ctx.strokeStyle = colors.snake;
            ctx.lineWidth = w;
            ctx.stroke();
        }

        runs.forEach(function (run) {
            if (run.length < 2) {
                if (runs.length > 1) {
                    // одиночная точка на шве — круг с обеих сторон поля
                    [0, BASE].forEach(function (off) {
                        ctx.beginPath();
                        ctx.arc(run[0].x + off, run[0].y, half, 0, Math.PI * 2);
                        ctx.arc(run[0].x, run[0].y + off, half, 0, Math.PI * 2);
                        ctx.fillStyle = colors.snake;
                        ctx.fill();
                    });
                }
                return;
            }
            if (runs.length > 1) {
                [0, BASE].forEach(function (off) { strokeArc(run, off); });
            } else {
                strokeArc(run, 0);
            }
        });

        // голова: у края рисуем с обеих сторон шва
        var h = segmentPos(0, t);
        var hx = h.x * CELL + CELL / 2;
        var hy = h.y * CELL + CELL / 2;
        ctx.fillStyle = colors.snakeHead;
        var offs = (hx < half || hx > BASE - half || hy < half || hy > BASE - half)
            ? [0, BASE] : [0];
        offs.forEach(function (off) {
            ctx.beginPath();
            ctx.arc(hx + off, hy, half, 0, Math.PI * 2);
            ctx.fill();

            // глазки смотрят по направлению движения
            ctx.fillStyle = colors.eyes;
            var eyeR = CELL * 0.09;
            var perpX = -dir.y, perpY = dir.x;
            var eyeOff = half * 0.42;
            var fwdOff = half * 0.3;
            var e1 = { x: hx + off + perpX * eyeOff + dir.x * fwdOff, y: hy + perpY * eyeOff + dir.y * fwdOff };
            var e2 = { x: hx + off - perpX * eyeOff + dir.x * fwdOff, y: hy - perpY * eyeOff + dir.y * fwdOff };
            ctx.beginPath(); ctx.arc(e1.x, e1.y, eyeR, 0, Math.PI * 2); ctx.fill();
            ctx.beginPath(); ctx.arc(e2.x, e2.y, eyeR, 0, Math.PI * 2); ctx.fill();
            ctx.fillStyle = colors.snakeHead;
        });
    }

    // расходящееся кольцо на месте съеденной кости
    var rings = [];

    function spawnRing(cell) {
        if (reducedMotion) return;
        rings.push({ x: cell.x, y: cell.y, t0: performance.now() });
    }

    function drawRings(colors, now) {
        rings = rings.filter(function (ring) {
            var t = (now - ring.t0) / 350;
            if (t >= 1) return false;
            var radius = CELL * (0.4 + t * 1.1);
            ctx.strokeStyle = colors.snake;
            ctx.globalAlpha = 0.5 * (1 - t);
            ctx.lineWidth = 2.5;
            ctx.beginPath();
            ctx.arc(ring.x * CELL + CELL / 2, ring.y * CELL + CELL / 2, radius, 0, Math.PI * 2);
            ctx.stroke();
            ctx.globalAlpha = 1;
            return true;
        });
    }

    // мягкая смерть: короткая вспышка поля перед оверлеем
    var deathAt = 0;

    function drawDeathFlash(colors, now) {
        if (reducedMotion) return;
        var t = (now - deathAt) / 400;
        if (t >= 1) return;
        ctx.fillStyle = colors.snake;
        ctx.globalAlpha = 0.18 * (1 - t);
        ctx.fillRect(0, 0, BASE, BASE);
        ctx.globalAlpha = 1;
    }

    function drawOverlay(colors, title, sub) {
        ctx.fillStyle = colors.overlay;
        ctx.fillRect(0, 0, BASE, BASE);

        ctx.textAlign = 'center';
        ctx.fillStyle = colors.text;
        ctx.font = '700 34px Inter, sans-serif';
        ctx.fillText(title, BASE / 2, BASE / 2 - 10);

        ctx.fillStyle = colors.muted;
        ctx.font = '400 16px Inter, sans-serif';
        ctx.fillText(sub, BASE / 2, BASE / 2 + 26);
    }

    function draw(now) {
        // доля прогресса до следующего тика (для плавного скольжения)
        var t = 0;
        if (state === STATE_RUNNING) {
            t = Math.min(1, (now - lastTick) / tickMs);
        } else {
            t = 1; // пауза/готов/проигрыш — сегменты в целевых клетках
        }
        var colors = themeColors();

        // сукно
        ctx.fillStyle = colors.felt;
        ctx.fillRect(0, 0, BASE, BASE);

        // сетка игрового поля
        ctx.strokeStyle = colors.grid;
        ctx.lineWidth = 1;
        for (var g = 1; g < GRID; g++) {
            ctx.beginPath();
            ctx.moveTo(g * CELL, 0);
            ctx.lineTo(g * CELL, BASE);
            ctx.stroke();
            ctx.beginPath();
            ctx.moveTo(0, g * CELL);
            ctx.lineTo(BASE, g * CELL);
            ctx.stroke();
        }

        drawRings(colors, now);
        dice.forEach(function (d) { drawDie(d, colors, now); });
        drawSnake(colors, t);
        drawDeathFlash(colors, now);

        if (state === STATE_READY) {
            drawOverlay(colors, 'Змейка', 'Нажми стрелку, чтобы начать');
        } else if (state === STATE_PAUSED) {
            drawOverlay(colors, 'Пауза', 'Нажми P, чтобы продолжить');
        } else if (state === STATE_OVER) {
            drawOverlay(colors, 'Игра окончена', 'Длина: ' + length + ' · Очки: ' + points + ' · Пробел — заново');
        }
    }

    // ---------- цикл ----------

    function heldCurrentDir() {
        for (var code in keysHeld) {
            var v = keysHeld[code];
            if (v.x === dir.x && v.y === dir.y) return true;
        }
        return false;
    }

    function loop(now) {
        rafId = requestAnimationFrame(loop);

        // спрут: удержание направления плавно ускоряет после паузы-задержки
        var dt = prevFrame ? now - prevFrame : 0;
        prevFrame = now;
        if (state === STATE_RUNNING && heldCurrentDir()) {
            holdMs = Math.min(holdMs + dt, HOLD_DELAY + HOLD_RAMP * HOLD_MAX_BOOST);
        } else {
            holdMs = Math.max(0, holdMs - dt * 2); // плавный спад
        }
        var boost = holdMs > HOLD_DELAY
            ? Math.min(HOLD_MAX_BOOST, (holdMs - HOLD_DELAY) / HOLD_RAMP)
            : 0;
        var effectiveTick = Math.max(SPEED_MIN, tickMs - boost);

        if (state === STATE_RUNNING && now - lastTick >= effectiveTick) {
            lastTick = now;
            step();
        }
        draw(now);
    }

    // ---------- управление ----------

    var KEY_DIRS = {
        ArrowUp: { x: 0, y: -1 }, KeyW: { x: 0, y: -1 },
        ArrowDown: { x: 0, y: 1 }, KeyS: { x: 0, y: 1 },
        ArrowLeft: { x: -1, y: 0 }, KeyA: { x: -1, y: 0 },
        ArrowRight: { x: 1, y: 0 }, KeyD: { x: 1, y: 0 },
    };

    document.addEventListener('keydown', function (e) {
        var t = e.target;
        if (t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA')) return;

        if (KEY_DIRS[e.code]) {
            e.preventDefault(); // чтобы страница не прокручивалась
            keysHeld[e.code] = KEY_DIRS[e.code];
            setDirection(KEY_DIRS[e.code].x, KEY_DIRS[e.code].y);
        } else if (e.code === 'KeyP') {
            if (state === STATE_RUNNING || state === STATE_PAUSED) {
                e.preventDefault();
                togglePause();
            }
        } else if (e.code === 'Space') {
            if (state === STATE_OVER) {
                e.preventDefault();
                resetGame();
            }
        }
    });

    document.addEventListener('keyup', function (e) {
        delete keysHeld[e.code];
    });

    window.addEventListener('blur', function () {
        keysHeld = {}; // при потере фокуса клавиши «отпускаем»
    });

    canvas.addEventListener('click', function () {
        if (state === STATE_OVER) resetGame();
        canvas.focus();
    });

    // авто-пауза: ушли со вкладки или окна
    document.addEventListener('visibilitychange', pauseIfRunning);
    window.addEventListener('blur', pauseIfRunning);

    // свайпы на мобильных
    var touchStart = null;

    canvas.addEventListener('touchstart', function (e) {
        var t = e.changedTouches[0];
        touchStart = { x: t.clientX, y: t.clientY };
    }, { passive: true });

    canvas.addEventListener('touchend', function (e) {
        if (!touchStart) return;
        var t = e.changedTouches[0];
        var dx = t.clientX - touchStart.x;
        var dy = t.clientY - touchStart.y;
        touchStart = null;

        var THRESHOLD = 24;
        if (Math.abs(dx) < THRESHOLD && Math.abs(dy) < THRESHOLD) {
            if (state === STATE_OVER) resetGame();
            return;
        }
        if (Math.abs(dx) > Math.abs(dy)) {
            setDirection(dx > 0 ? 1 : -1, 0);
        } else {
            setDirection(0, dy > 0 ? 1 : -1);
        }
    }, { passive: true });

    // ---------- вписывание канваса в доступное место (страница без скролла) ----------

    var boardWrap = canvas.parentElement;

    function fitCanvas() {
        if (!boardWrap) return;
        var rect = boardWrap.getBoundingClientRect();
        var size = Math.max(200, Math.floor(Math.min(rect.width - 24, rect.height - 24)));
        canvas.style.width = size + 'px';
        canvas.style.height = size + 'px';
    }

    if (window.ResizeObserver && boardWrap) {
        new ResizeObserver(fitCanvas).observe(boardWrap);
    }
    window.addEventListener('resize', fitCanvas);
    fitCanvas();

    // ---------- шторка лидеров (мобильные) ----------

    var drawer = document.getElementById('snake-drawer');
    var drawerOpen = document.getElementById('snake-drawer-open');
    var drawerClose = document.getElementById('snake-drawer-close');
    var drawerBackdrop = document.getElementById('snake-drawer-backdrop');

    function setDrawer(open) {
        if (!drawer) return;
        drawer.classList.toggle('open', open);
        drawer.setAttribute('aria-hidden', open ? 'false' : 'true');
        if (drawerOpen) drawerOpen.setAttribute('aria-expanded', open ? 'true' : 'false');
    }

    if (drawerOpen) drawerOpen.addEventListener('click', function () { setDrawer(true); });
    if (drawerClose) drawerClose.addEventListener('click', function () { setDrawer(false); });
    if (drawerBackdrop) drawerBackdrop.addEventListener('click', function () { setDrawer(false); });

    // ---------- отправка результата и обновление лидерборда ----------

    var userIdEl = document.getElementById('snake-user-id');
    window.__snakeUserId = userIdEl ? parseInt(userIdEl.dataset.id, 10) : null;

    function renderLeaders(leaders) {
        var lists = [
            document.getElementById('snake-leaders-list'),
            document.getElementById('snake-leaders-list-mobile'),
        ];
        lists.forEach(function (ol) {
            if (!ol) return;
            ol.innerHTML = '';
            leaders.forEach(function (l, i) {
                var li = document.createElement('li');
                if (window.__snakeUserId && l.user_id === window.__snakeUserId) li.className = 'me';
                li.innerHTML =
                    '<span class="pos">' + (i + 1) + '</span>' +
                    '<span class="name"></span>' +
                    '<span class="len" title="длина">' + l.length + '</span>' +
                    '<span class="pts" title="очки">' + l.points + '</span>';
                li.querySelector('.name').textContent = l.name;
                ol.appendChild(li);
            });
            if (!leaders.length) {
                var li = document.createElement('li');
                li.className = 'snake_leaders_empty';
                li.textContent = 'Пока никто не играл. Стань первым!';
                ol.appendChild(li);
            }
        });
    }

    function submitScore() {
        // гости не попадают в серверный топ
        var authed = document.body.dataset.user === '1';
        if (!authed || length <= 3) return; // нет смысла отправлять стартовую змейку

        var csrfEl = document.querySelector('#snake-drawer [name=csrfmiddlewaretoken], form [name=csrfmiddlewaretoken]');
        var csrf = csrfEl ? csrfEl.value : '';

        var fd = new FormData();
        fd.set('length', String(length));
        fd.set('points', String(points));
        if (csrf) fd.set('csrfmiddlewaretoken', csrf);

        fetch('/snake/score/', {
            method: 'POST',
            headers: { 'X-Requested-With': 'XMLHttpRequest' },
            body: fd,
        })
            .then(function (r) { return r.json(); })
            .then(function (data) {
                if (data.ok && data.leaders) {
                    renderLeaders(data.leaders);
                    if (data.position) {
                        announce('Результат сохранён. Твоё место в топе: ' + data.position);
                    }
                }
            })
            .catch(function () { /* оффлайн — просто пропускаем */ });
    }

    // ---------- старт ----------

    loadBest();
    resetGame();
    rafId = requestAnimationFrame(loop);
})();
