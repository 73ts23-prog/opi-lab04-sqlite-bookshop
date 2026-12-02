"""Фабрика Flask-застосунку навчальної книгарні «Читай»."""

import os
from pathlib import Path
import secrets

import click
from flask import Flask, jsonify, render_template, request, session
from flask_wtf.csrf import CSRFError, CSRFProtect
from werkzeug.exceptions import HTTPException

from models import close_db, create_admin, find_products, get_db, init_db


def create_app(test_config=None):
    """Створює застосунок з окремою БД, CSRF-захистом і маршрутами."""
    app = Flask(__name__, instance_relative_config=True)
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    app.config.from_mapping(
        DATABASE=os.environ.get('BOOKSHOP_DATABASE') or str(Path(app.instance_path) / 'db.sqlite'),
        SECRET_KEY=os.environ.get('SECRET_KEY'),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE='Lax',
        SESSION_COOKIE_SECURE=os.environ.get('BOOKSHOP_HTTPS') == '1',
        MAX_CONTENT_LENGTH=64 * 1024,
    )
    if test_config:
        app.config.update(test_config)
    if not app.config['SECRET_KEY']:
        secret_file = Path(os.environ.get('BOOKSHOP_SECRET_FILE') or Path(app.instance_path) / 'secret.key')
        if not secret_file.exists():
            secret_file.write_text(secrets.token_hex(32), encoding='ascii')
        app.config['SECRET_KEY'] = secret_file.read_text(encoding='ascii').strip()
    Path(app.config['DATABASE']).parent.mkdir(parents=True, exist_ok=True)
    app.teardown_appcontext(close_db)
    CSRFProtect(app)

    from routes.admin import bp as admin_bp
    from routes.api import bp as api_bp
    from routes.feedback import bp as feedback_bp
    from routes.shop import bp as shop_bp
    app.register_blueprint(admin_bp)
    app.register_blueprint(feedback_bp)
    app.register_blueprint(shop_bp)
    app.register_blueprint(api_bp, url_prefix='/api/v1')
    app.register_blueprint(api_bp, url_prefix='/api/v2', name='api_v2')

    @app.get('/reviews')
    def reviews_page():
        return render_template('reviews_api.html')

    @app.get('/apidocs/')
    def api_docs():
        contract = (Path(app.root_path) / 'API.md').read_text(encoding='utf-8')
        return render_template('api_docs.html', contract=contract)

    @app.get('/health')
    def health():
        get_db().execute('SELECT 1 FROM products LIMIT 1').fetchone()
        return jsonify(status='ok')

    @app.errorhandler(HTTPException)
    def http_error(error):
        if request.path.startswith('/api/'):
            response = error.get_response()
            response.set_data(app.json.dumps({'error': error.description}))
            response.content_type = 'application/json'
            return response
        return error

    @app.template_filter('money')
    def money(cents):
        """Форматує цілу кількість копійок як гривні."""
        return f'{cents // 100},{cents % 100:02d} грн'

    @app.context_processor
    def common_context():
        """Додає кількість книжок у кошику до спільного меню."""
        return {'cart_count': sum(session.get('cart', {}).values())}

    @app.get('/')
    def home():
        """Показує перші три активні книжки з бази даних."""
        return render_template('home.html', books=find_products()[:3])

    @app.get('/about')
    def about():
        """Пояснює навчальне призначення книгарні."""
        return render_template('about.html')

    @app.get('/contacts')
    def contacts():
        """Показує автора й посилання на GitHub."""
        return render_template('contacts.html')

    @app.errorhandler(404)
    def not_found(error):
        """Зберігає оформлення сайту для невідомих адрес."""
        if request.path.startswith('/api/'):
            return http_error(error)
        return render_template('404.html'), 404

    @app.errorhandler(CSRFError)
    def csrf_error(error):
        """Просить оновити форму з відсутнім або застарілим токеном."""
        if request.path.startswith('/api/'):
            return http_error(error)
        return render_template('error.html', message='Форма застаріла або не містить захисного токена. Оновіть сторінку й повторіть дію.'), 400

    @app.cli.command('init-db')
    def init_command():
        """Створює схему, не видаляючи наявні дані."""
        init_db()
        click.echo('Базу даних ініціалізовано; наявні записи збережено.')

    @app.cli.command('create-admin')
    @click.option('--username', default='admin', prompt='Логін')
    @click.password_option(prompt='Пароль (не менше 10 символів)')
    def admin_command(username, password):
        """Створює обліковий запис через приховане введення пароля."""
        try:
            create_admin(username, password)
        except ValueError as error:
            raise click.ClickException(str(error)) from error
        click.echo('Адміністратора створено.')

    with app.app_context():
        init_db()
    return app


if __name__ == '__main__':
    create_app().run(host='127.0.0.1', port=5004, debug=False)
