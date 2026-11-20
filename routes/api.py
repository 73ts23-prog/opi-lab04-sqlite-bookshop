"""Публічний JSON API книгарні."""

from flask import Blueprint, jsonify, request, url_for
from flask_wtf.csrf import generate_csrf
from werkzeug.exceptions import BadRequest, NotFound

from models import find_products, get_db, get_record, save_record
from validation import text_value

bp = Blueprint('api', __name__)
REVIEW_FIELDS = ('id', 'name', 'message', 'created_at')


@bp.get('/books')
def books():
    return jsonify([dict(row) for row in find_products(request.args.get('q', '').strip())])


@bp.get('/books/<int:book_id>')
def book(book_id):
    row = get_record('products', book_id)
    if row is None or not row['active']:
        raise NotFound('Книжку не знайдено.')
    return jsonify(dict(row))


@bp.get('/genres')
def genres():
    return jsonify(sorted({row['genre'] for row in find_products()}))


@bp.get('/csrf')
def csrf():
    response = jsonify(csrf_token=generate_csrf())
    response.headers['Cache-Control'] = 'no-store'
    return response


def public_review(row):
    return {key: row[key] for key in REVIEW_FIELDS}


@bp.get('/reviews')
def reviews():
    rows = get_db().execute('SELECT id,name,message,created_at FROM feedback ORDER BY id DESC LIMIT 20')
    return jsonify([public_review(row) for row in rows])


@bp.get('/reviews/<int:review_id>')
def review(review_id):
    row = get_record('feedback', review_id)
    if row is None:
        raise NotFound('Відгук не знайдено.')
    return jsonify(public_review(row))


@bp.post('/reviews')
def create_review():
    data = request.get_json()
    if not isinstance(data, dict) or any(not isinstance(data.get(key), str) for key in ('name', 'email', 'message')):
        raise BadRequest('Поля name, email та message мають бути рядками.')
    try:
        record_id = save_record('feedback', data)
    except ValueError as error:
        raise BadRequest(str(error)) from error
    response = jsonify(public_review(get_record('feedback', record_id)))
    response.status_code = 201
    response.headers['Location'] = url_for(f'{request.blueprint}.review', review_id=record_id)
    return response
