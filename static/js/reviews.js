const panel = document.querySelector('[data-reviews]');
const form = document.querySelector('#review-form');
const status = document.querySelector('#review-status');
const list = document.querySelector('#review-list');
const submit = form.querySelector('button[type=submit]');

async function requestReviews(options) {
    const response = await fetch(panel.dataset.list, options);
    const data = await response.json();
    if (!response.ok) {
        throw new Error(data.error || 'Не вдалося виконати запит.');
    }
    return data;
}

function displayReview(review) {
    const item = document.createElement('li');
    const name = document.createElement('strong');
    const message = document.createElement('p');
    name.textContent = review.name;
    message.textContent = review.message;
    item.append(name, message);
    return item;
}

async function loadReviews() {
    status.textContent = 'Завантажуємо відгуки…';
    try {
        const reviews = await requestReviews();
        list.replaceChildren(...reviews.map(displayReview));
        status.textContent = reviews.length ? '' : 'Відгуків ще немає.';
    } catch (error) {
        status.textContent = 'Не вдалося завантажити відгуки. Оновіть сторінку.';
    }
}

form.addEventListener('submit', async (event) => {
    event.preventDefault();
    const {csrf_token, ...review} = Object.fromEntries(new FormData(form));
    submit.disabled = true;
    status.textContent = 'Зберігаємо відгук…';
    try {
        const saved = await requestReviews({
            method: 'POST',
            headers: {'Content-Type': 'application/json', 'X-CSRFToken': csrf_token},
            body: JSON.stringify(review),
        });
        list.prepend(displayReview(saved));
        if (list.children.length > 20) {
            list.lastElementChild.remove();
        }
        form.reset();
        status.textContent = 'Дякуємо! Відгук збережено.';
    } catch (error) {
        status.textContent = error instanceof SyntaxError || error instanceof TypeError
            ? 'Не вдалося отримати відповідь. Перевірте з’єднання.'
            : error.message;
    } finally {
        submit.disabled = false;
    }
});

submit.disabled = true;
loadReviews().finally(() => { submit.disabled = false; });
