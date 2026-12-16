"use strict";

const form = document.querySelector("#chat");
const input = form.querySelector("textarea");
const send = form.querySelector(".send");
const profile = document.querySelector("#profile");
const messages = document.querySelector("#messages");
const statusLine = document.querySelector("#status");
const dialog = document.querySelector("dialog");
const credentials = document.querySelector("#credentials");
const shops = {wb: "Wildberries", ozon: "Ozon", avito: "Авито", yandex: "Яндекс Маркет"};
const conditions = {wb_wallet: "с WB Кошельком", ozon_card: "с Ozon Картой", yandex_pay: "с картой Яндекс Пэй"};
const money = new Intl.NumberFormat("ru-RU", {style: "currency", currency: "RUB", minimumFractionDigits: 0});
let conversationId;

if (document.body.classList.contains("embedded")) {
    document.addEventListener("keydown", event => {
        if (event.key === "Escape" && !dialog.open && window.parent !== window) {
            window.parent.location.hash = "home";
        }
    });
}

function append(parent, tag, text, className = "") {
    const element = document.createElement(tag);
    element.className = className;
    element.textContent = text;
    parent.append(element);
    return element;
}

async function request(path, body, method = "POST") {
    const response = await fetch("/api/v1/assistant/" + path, {
        method, headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)
    });
    const data = await response.json();
    if (!response.ok) {
        const message = data.error?.message || data.message || "Не удалось выполнить запрос.";
        const unavailable = data.failed_marketplaces?.map(name => shops[name]).join(", ");
        throw new Error(unavailable ? `${message} Недоступны ${unavailable}.` : message);
    }
    return data;
}

function renderPick(parent, {product, reason}) {
    const card = append(parent, "article", "", "offer");
    const details = [shops[product.marketplace]];
    if (product.rating != null) details.push("★ " + product.rating);
    if (product.reviews_count != null) details.push("Отзывов " + product.reviews_count);
    append(card, "p", details.join(" · "), "offer-shop");
    append(card, "h3", product.title);
    append(card, "p", reason);
    const footer = append(card, "div", "", "actions");
    const price = append(footer, "p", money.format(product.price / 100), "offer-price");
    if (product.price_condition) append(price, "small", conditions[product.price_condition]);
    const link = append(footer, "a", "В магазин ↗", "button");
    link.href = product.url;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
}

function renderFeedback(parent, id) {
    const section = append(parent, "div", "", "feedback");
    const title = "Насколько полезна подборка?";
    append(section, "p", title);
    const stars = append(section, "div", "", "feedback-stars");
    stars.setAttribute("role", "group");
    stars.setAttribute("aria-label", title);
    const status = append(section, "small", "", "feedback-status");
    status.setAttribute("role", "status");
    const buttons = [];

    for (let rating = 1; rating <= 5; rating++) {
        const button = append(stars, "button", "☆");
        button.type = "button";
        button.setAttribute("aria-label", `Оценить на ${rating} из 5`);
        button.onclick = async () => {
            buttons.forEach(star => { star.disabled = true; });
            status.textContent = "Сохраняем оценку…";
            try {
                const saved = await request("feedback", {conversation_id: id, rating});
                buttons.forEach((star, index) => {
                    if (index < saved.rating) star.textContent = "★";
                });
                status.textContent = `Спасибо! Оценка ${saved.rating} из 5 сохранена.`;
            } catch (error) {
                buttons.forEach(star => { star.disabled = false; });
                status.textContent = error.message;
            }
        };
        buttons.push(button);
    }
}

function renderAnswer(answer) {
    const block = append(messages, "div", "", "answer");
    append(block, "p", answer.message);
    for (const pick of answer.recommendations) renderPick(block, pick);
    if (answer.failed_marketplaces.length) {
        const names = answer.failed_marketplaces.map(name => shops[name]);
        append(block, "small", "Часть запросов завершилась ошибкой (" + names.join(", ") + ").");
    }
    if (answer.feedback_available) renderFeedback(block, answer.conversation_id);
    messages.scrollTop = block.offsetTop - 12;
}

function updateButton() {
    send.disabled = input.disabled || !input.value.trim();
}

input.addEventListener("input", updateButton);
input.addEventListener("keydown", event => {
    if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
        event.preventDefault();
        if (!send.disabled) form.requestSubmit();
    }
});

document.querySelector("#examples").addEventListener("click", event => {
    const example = event.target.closest("[data-example]")?.dataset.example;
    if (example) {
        input.value = example;
        updateButton();
        input.focus();
    }
});

form.addEventListener("submit", async event => {
    event.preventDefault();
    if (send.disabled) return;
    const body = {message: input.value.trim()};
    if (conversationId) body.conversation_id = conversationId;
    else if (profile?.value) body.recipient_id = Number(profile.value);
    const outgoing = append(messages, "p", body.message, "outgoing");
    document.body.classList.add("started");
    input.value = "";
    input.disabled = true;
    if (profile) profile.disabled = true;
    updateButton();
    statusLine.textContent = "Подбираю подарок. Поиск по магазинам может занять несколько минут…";
    messages.scrollTop = messages.scrollHeight;
    try {
        const answer = await request("chat", body);
        conversationId = answer.conversation_id;
        input.placeholder = "Дополните пожелания или уточните условия поиска";
        statusLine.textContent = "";
        renderAnswer(answer);
    } catch (error) {
        outgoing.remove();
        if (!conversationId) document.body.classList.remove("started");
        input.value = body.message;
        statusLine.textContent = error.message;
        statusLine.scrollIntoView({block: "nearest"});
    } finally {
        if (profile) profile.disabled = Boolean(conversationId);
        input.disabled = false;
        updateButton();
        input.focus({preventScroll: true});
    }
});

document.querySelector("#login")?.addEventListener("click", () => dialog.showModal());
document.querySelector("#cancel").addEventListener("click", () => dialog.close());
dialog.addEventListener("close", () => credentials.reset());
credentials.addEventListener("submit", async event => {
    event.preventDefault();
    try {
        await request("session", Object.fromEntries(new FormData(credentials)));
        location.reload();
    } catch (error) {
        credentials.querySelector("[role=alert]").textContent = error.message;
    }
});

document.querySelector("#logout")?.addEventListener("click", async () => {
    try {
        await request("session", {}, "DELETE");
        location.reload();
    } catch (error) {
        statusLine.textContent = error.message;
    }
});


const greeting = document.querySelector("#greeting");
if (greeting) {
    const variants = [
        "я рад тебя видеть!", "как здорово, что ты здесь!", "рад нашей встрече!",
        "приятно снова тебя видеть!", "здорово, что мы снова вместе!",
    ];
    let next = 0;
    try {
        next = Number(sessionStorage.getItem("gifty-greeting")) % variants.length || 0;
    } catch {}
    let visible = false;
    function welcome() {
        if (document.body.classList.contains("started")) return;
        greeting.textContent = variants[next];
        next = (next + 1) % variants.length;
        try { sessionStorage.setItem("gifty-greeting", String(next)); } catch {}
    }
    if (window.parent === window) {
        welcome();
    } else {
        new IntersectionObserver(([entry]) => {
            if (entry.isIntersecting && !visible) welcome();
            visible = entry.isIntersecting;
        }).observe(document.body);
    }
}
