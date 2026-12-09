"use strict";

const categories = { all: "Все идеи", cozy: "Для дома", hobby: "Творчество", experience: "Впечатления", tech: "Техника" };
const ideas = [
    { id: "coffee", category: "cozy", name: "Набор для фильтр-кофе", price: 2490, glyph: "◒", theme: "lilac",
      intro: "Воронка, фильтры и кофе для неспешных утренних ритуалов.",
      detail: "К набору можно добавить два сорта кофе и записку с любимым рецептом." },
    { id: "ceramics", category: "experience", name: "Мастер-класс по керамике", price: 3200, glyph: "✿", theme: "lemon",
      intro: "Пара часов за гончарным кругом и собственная чашка на память.",
      detail: "Формат на двоих превращает подарок в совместный план на выходные." },
    { id: "audio", category: "tech", name: "Портативная колонка", price: 4490, glyph: "♫", theme: "sky",
      intro: "Любимые плейлисты дома, на прогулке и в поездках.",
      detail: "Для поездок особенно важны вес, время работы и защита от воды." },
    { id: "sketch", category: "hobby", name: "Набор для городских скетчей", price: 1890, glyph: "✎", theme: "peach",
      intro: "Компактный скетчбук и материалы для зарисовок в городе.",
      detail: "В городской набор удобно положить линер, карандаш и небольшую акварель." },
    { id: "light", category: "cozy", name: "Лампа с тёплым светом", price: 3590, glyph: "✺", theme: "mint",
      intro: "Мягкий свет для чтения и вечернего отдыха.",
      detail: "Небольшая настольная лампа с регулировкой яркости подойдёт для полки или тумбы." },
    { id: "walk", category: "experience", name: "Прогулка с фотографом", price: 5490, glyph: "◎", theme: "pink",
      intro: "Маршрут по любимым местам и серия живых фотографий.",
      detail: "Предложи получателю выбрать дату и район. Такой подарок подойдёт и одному человеку, и паре." },
];

const questions = [
    { key: "person", label: "Получатель", title: "Кому выбираем подарок?", options: ["Другу или подруге", "Партнёру", "Родным", "Коллеге"] },
    { key: "occasion", label: "Повод", title: "Какой повод?", options: ["День рождения", "Праздник", "Благодарность", "Без повода"] },
    { key: "interest", label: "Интересы", title: "Что нравится получателю?", options: ["Уют и кофе", "Рисование", "Новые впечатления", "Гаджеты"] },
    { key: "budget", label: "Бюджет", title: "Какой бюджет?", options: ["До 2 000 ₽", "До 3 500 ₽", "До 5 000 ₽", "До 7 000 ₽"] },
];

const screen = document.querySelector("#screen");
const notice = document.querySelector("#notice");
const answers = {};
const saved = new Set(loadSaved());
const money = amount => new Intl.NumberFormat("ru-RU").format(amount) + "\u00a0₽";
let step = 0;
let filter = "all";
let personalized = false;
let noticeTimer;

function loadSaved() {
    try {
        const items = JSON.parse(localStorage.getItem("gifty-prototype-saved") || "[]");
        return Array.isArray(items) ? items.filter(id => ideas.some(idea => idea.id === id)) : [];
    } catch {
        return [];
    }
}

function saveButton(idea) {
    const active = saved.has(idea.id);
    return `<button type="button" class="heart ${active ? "is-saved" : ""}" data-save="${idea.id}"
        aria-label="Избранное: ${idea.name}" aria-pressed="${active}">${active ? "♥" : "♡"}</button>`;
}

function art(idea) {
    return `<div class="idea-art ${idea.theme}" aria-hidden="true"><span>${idea.glyph}</span></div>`;
}

function cards(items) {
    return `<div class="cards">${items.map(idea => `
        <article class="card">
            <div class="card-art">${art(idea)}${saveButton(idea)}</div>
            <div class="card-copy">
                <p class="card-category">${categories[idea.category]}</p>
                <h3><a href="#idea/${idea.id}">${idea.name}</a></h3>
                <p class="card-intro">${idea.intro}</p>
                <div class="card-bottom"><strong>${money(idea.price)}</strong><a href="#idea/${idea.id}" aria-label="Открыть идею «${idea.name}»">↗</a></div>
            </div>
        </article>`).join("")}</div>`;
}

function home() {
    return `
        <section class="hero">
            <div class="hero-copy">
                <p class="kicker"><span aria-hidden="true">✦</span> Персональный подбор подарков</p>
                <h1>Подарок, который <em>запомнят.</em></h1>
                <p class="intro">Расскажи о человеке, поводе и бюджете. Gifty соберёт идеи, которые можно сравнить и сохранить.</p>
                <div class="actions">
                    <a class="button primary" href="#quiz">Подобрать подарок <span aria-hidden="true">↗</span></a>
                    <a class="button secondary" href="#ideas">Смотреть идеи</a>
                </div>
            </div>
            <div class="stage" aria-hidden="true">
                <div class="stage-grid"></div><div class="orbit orbit-one"></div><div class="orbit orbit-two"></div>
                <span class="spark spark-one">✦</span><span class="spark spark-two">✧</span><span class="spark spark-three">✦</span>
                <div class="gift"><i class="bow"></i><i class="gift-box"></i><i class="gift-lid"></i><i class="ribbon"></i></div>
                <div class="stage-note note-top"><i>✷</i><div><small>Повод</small><strong>День рождения</strong></div></div>
                <div class="stage-note note-bottom"><i>₽</i><div><small>Бюджет</small><strong>До 5 000 ₽</strong></div></div>
            </div>
        </section>
        <section class="collection home-collection">
            <div class="section-title"><h2>С чего начать</h2><a class="text-link" href="#ideas">Все идеи <span aria-hidden="true">↗</span></a></div>
            ${cards(ideas.slice(0, 3))}
        </section>`;
}

function quiz() {
    const question = questions[step];
    return `
        <section class="quiz">
            <div class="quiz-aside">
                <p class="kicker"><span aria-hidden="true">✦</span> Подбор подарка</p>
                <h2>Начнём с человека</h2>
                <p>Четыре коротких вопроса, чтобы сузить выбор.</p>
                <ol>${questions.map((item, index) => `<li ${index === step ? 'aria-current="step"' : ""}>
                    <span>${index < step ? "✓" : index + 1}</span>${item.label}</li>`).join("")}</ol>
            </div>
            <form class="quiz-form">
                <p class="kicker">Шаг ${step + 1} из ${questions.length}</p>
                <fieldset>
                    <legend>${question.title}</legend>
                    ${question.options.map((value, index) => `<label class="quiz-option">
                        <input type="radio" name="answer" value="${index}" ${answers[question.key] === index ? "checked" : ""} required>
                        <span>${value}</span></label>`).join("")}
                </fieldset>
                <div class="quiz-actions">
                    ${step ? '<button type="button" class="button secondary" data-back>Назад</button>' : '<a class="button secondary" href="#home">На главную</a>'}
                    <button class="button primary" type="submit">${step === questions.length - 1 ? "Показать идеи" : "Далее"} <span aria-hidden="true">→</span></button>
                </div>
            </form>
        </section>`;
}

function catalog() {
    const interests = ["cozy", "hobby", "experience", "tech"];
    const limit = [2000, 3500, 5000, 7000][answers.budget];
    const match = idea => Number(idea.category === interests[answers.interest]);
    const available = personalized
        ? ideas.filter(idea => idea.price <= limit).sort((a, b) => match(b) - match(a))
        : ideas;
    const items = filter === "all" ? available : available.filter(idea => idea.category === filter);
    return `<section class="collection inner-page">
        <div class="section-title"><div><p class="kicker">${personalized ? "Результаты подбора" : "Каталог прототипа"}</p>
        <h1>${personalized ? "Идеи для твоего случая" : "Идеи подарков"}</h1>
        <p class="intro">${personalized ? questions.map(({ key, options }) => options[answers[key]]).join(" · ") : "Открой карточку, чтобы узнать больше, или сохрани идею на потом."}</p></div>
        ${personalized ? '<a href="#quiz" class="button secondary">Изменить ответы</a>' : ""}</div>
        <div class="filters" aria-label="Категории">${Object.entries(categories).map(([key, title]) =>
            `<button type="button" data-filter="${key}" aria-pressed="${filter === key}">${title}</button>`).join("")}
            ${personalized ? '<button type="button" data-reset>Сбросить подбор</button>' : ""}</div>
        ${items.length ? cards(items) : '<div class="empty"><h2>В этой категории пока пусто</h2><p>Выбери другую категорию или измени бюджет.</p></div>'}
    </section>`;
}

function favorites() {
    const items = ideas.filter(idea => saved.has(idea.id));
    return `<section class="collection inner-page">
        <div class="section-title"><h1>Избранное</h1></div>
        ${items.length ? cards(items) : `<div class="empty"><div class="empty-mark" aria-hidden="true">♡</div>
            <h2>Здесь появятся подарки</h2><p>Нажми на сердечко в карточке, чтобы сохранить идею.</p>
            <a class="button primary" href="#ideas">Посмотреть идеи <span aria-hidden="true">↗</span></a></div>`}
    </section>`;
}

function details(idea) {
    return `<section class="detail inner-page">
        <a class="text-link back-link" href="#ideas">← К идеям</a>
        <div class="detail-grid">
            <div class="detail-art">${art(idea)}${saveButton(idea)}</div>
            <div class="detail-copy">
                <p class="kicker">${categories[idea.category]}</p><h1>${idea.name}</h1>
                <p class="intro">${idea.intro}</p><p class="detail-price">Ориентир по цене <strong>${money(idea.price)}</strong></p>
                <div class="tip"><h2>Как выбрать</h2><p>${idea.detail}</p></div>
                <a class="button secondary" href="#saved">Открыть избранное <span aria-hidden="true">↗</span></a>
            </div>
        </div>
    </section>`;
}

function render() {
    const [page, id] = (location.hash.slice(1) || "home").split("/");
    const idea = page === "idea" && ideas.find(item => item.id === id);
    const views = { home, quiz, ideas: catalog, saved: favorites };
    const view = Object.hasOwn(views, page) ? page : "home";
    screen.innerHTML = idea ? details(idea) : views[view]();
    for (const link of document.querySelectorAll("[data-nav]")) {
        if (link.dataset.nav === (idea ? "ideas" : view)) link.setAttribute("aria-current", "page");
        else link.removeAttribute("aria-current");
    }
    const count = document.querySelector(".saved-count");
    count.textContent = saved.size;
    count.hidden = !saved.size;
}

screen.addEventListener("submit", event => {
    if (!event.target.matches(".quiz-form")) return;
    event.preventDefault();
    const question = questions[step];
    const answer = new FormData(event.target).get("answer");
    if (answer === null || !question.options[Number(answer)]) return;
    answers[question.key] = Number(answer);
    if (step < questions.length - 1) {
        step += 1;
        render();
        screen.focus({ preventScroll: true });
        return;
    }
    personalized = true;
    filter = "all";
    step = 0;
    location.hash = "ideas";
});

screen.addEventListener("click", event => {
    const button = event.target.closest("button");
    if (!button) return;
    if (button.dataset.save) {
        const id = button.dataset.save;
        const remove = saved.has(id);
        if (remove) saved.delete(id);
        else saved.add(id);
        try {
            localStorage.setItem("gifty-prototype-saved", JSON.stringify([...saved]));
        } catch {
            // Selections remain available until reload if storage is disabled.
        }
        render();
        (screen.querySelector(`[data-save="${id}"]`) || screen).focus({ preventScroll: true });
        notice.textContent = remove ? "Идея убрана из избранного" : "Идея сохранена";
        clearTimeout(noticeTimer);
        noticeTimer = setTimeout(() => { notice.textContent = ""; }, 2500);
    } else if (button.dataset.filter) {
        filter = button.dataset.filter;
        render();
        screen.querySelector(`[data-filter="${filter}"]`).focus({ preventScroll: true });
    } else if (button.hasAttribute("data-reset")) {
        personalized = false;
        filter = "all";
        render();
        screen.focus({ preventScroll: true });
    } else if (button.hasAttribute("data-back")) {
        step -= 1;
        render();
        screen.focus({ preventScroll: true });
    }
});

window.addEventListener("hashchange", () => {
    render();
    window.scrollTo(0, 0);
    screen.focus({ preventScroll: true });
});
render();
