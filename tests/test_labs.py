from pathlib import Path

import pytest

from app import create_app
from validation import email_value, price_cents, whole_number


@pytest.mark.parametrize(('amount', 'expected'), [('10,05', 1005), ('0.01', 1), ('12', 1200)])
def test_price_to_cents(amount, expected):
    assert price_cents(amount) == expected


@pytest.mark.parametrize('amount', ['-1', '12.005', 'NaN'])
def test_invalid_price(amount):
    with pytest.raises(ValueError):
        price_cents(amount)


def test_email_normalization():
    assert email_value(' Reader@EXAMPLE.COM ') == 'reader@example.com'


def test_fraction_is_not_whole():
    with pytest.raises(ValueError):
        whole_number('1.5', 'Кількість')


@pytest.fixture
def client(tmp_path: Path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'test.sqlite'), 'SECRET_KEY': 'test-only'})
    return app.test_client()


@pytest.mark.parametrize('prefix', ['/api/v1', '/api/v2'])
def test_catalog_api(client, prefix):
    books = client.get(f'{prefix}/books?q=КОБЗАР').json
    assert [book['title'] for book in books] == ['Кобзар']
    assert client.get(f"{prefix}/books/{books[0]['id']}").json == books[0]
    assert books[0]['genre'] in client.get(f'{prefix}/genres').json
    assert client.get(f'{prefix}/books/999999').status_code == 404
    assert client.get(f'{prefix}/books/{2**63}').status_code == 404


@pytest.mark.parametrize('prefix', ['/api/v1', '/api/v2'])
def test_review_lifecycle(client, prefix):
    payload = {'name': 'Читач', 'email': 'reader@example.test', 'message': 'Дякую за каталог!'}
    denied = client.post(f'{prefix}/reviews', json=payload)
    assert denied.status_code == 400 and 'error' in denied.json
    token = client.get(f'{prefix}/csrf').json['csrf_token']
    headers = {'X-CSRFToken': token}
    invalid = client.post(f'{prefix}/reviews', json={**payload, 'email': 'invalid'}, headers=headers)
    assert invalid.status_code == 400 and 'error' in invalid.json
    response = client.post(f'{prefix}/reviews', json=payload, headers=headers)
    assert response.status_code == 201
    assert response.headers['Location'].startswith(f'{prefix}/reviews/')
    assert 'email' not in response.json
    assert client.get(response.headers['Location']).json == response.json
    assert client.get(f'{prefix}/reviews').json == [response.json]


def test_health_reviews_page_and_catalog_sort(client):
    assert client.get('/health').json == {'status': 'ok'}
    assert b'reviews.js' in client.get('/reviews').data
    html = client.get('/catalog?sort=price_asc').text
    assert html.index('>Лісова пісня</') < html.index('>Кобзар</')
