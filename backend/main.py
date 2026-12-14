import os
from contextlib import contextmanager
from datetime import date
from decimal import Decimal
from functools import wraps
from inspect import signature
from pathlib import Path

import mysql.connector
from flask import Flask, request
from flask.json.provider import DefaultJSONProvider
from mysql.connector import Error
from werkzeug.exceptions import HTTPException

from .metrics import dashboard, license_details, next_date
from .models import Asset, AssetCategory, AssetCreate, AssetStatus, Assignment, BillingCycle, Employee, Subscription, SubscriptionStatus, ValidationError, validate_field


class JsonProvider(DefaultJSONProvider):
    @staticmethod
    def default(value):
        if isinstance(value, date):
            return value.isoformat()
        if isinstance(value, Decimal):
            return str(value)
        return DefaultJSONProvider.default(value)


app = Flask(__name__)
app.json = JsonProvider(app)
app.config['MAX_CONTENT_LENGTH'] = 64 * 1024

config_file = Path(__file__).resolve().parents[1] / '.env'
if config_file.exists():
    for line in config_file.read_text(encoding='utf-8-sig').splitlines():
        if line.strip() and not line.lstrip().startswith('#') and '=' in line:
            key, value = line.split('=', 1)
            os.environ.setdefault(key.strip(), value.strip())


class ApiError(HTTPException):
    def __init__(self, code, description):
        super().__init__(description)
        self.code = code


class Database:
    def __init__(self, conn):
        self.cursor = conn.cursor(dictionary=True, buffered=True)

    def execute(self, query, params=()):
        self.cursor.execute(query, params)
        return self.cursor


@contextmanager
def connection():
    conn = mysql.connector.connect(
        host=os.getenv('DB_HOST', '127.0.0.1'),
        port=int(os.getenv('DB_PORT', '3306')),
        user=os.getenv('DB_USER', 'payassured'),
        password=os.getenv('DB_PASSWORD', ''),
        database=os.getenv('DB_NAME', 'payassured'),
        time_zone='+00:00',
        connection_timeout=5,
    )
    try:
        conn.start_transaction(isolation_level='REPEATABLE READ')
        yield Database(conn)
        conn.commit()
    except BaseException:
        conn.rollback()
        raise
    finally:
        conn.close()


@app.after_request
def cors(response):
    origins = os.getenv('CORS_ORIGINS', 'http://localhost:5173,http://127.0.0.1:5173').split(',')
    origin = request.headers.get('Origin')
    if origin and origin in {value.strip() for value in origins}:
        response.headers['Access-Control-Allow-Origin'] = origin
        response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
        response.headers['Access-Control-Allow-Methods'] = 'GET, POST, PATCH, OPTIONS'
        response.vary.add('Origin')
    return response


@app.errorhandler(HTTPException)
def http_error(exc):
    return {'error': {'message': exc.description}}, exc.code


@app.errorhandler(ValidationError)
def validation_error(exc):
    return {'error': {'message': 'Check the supplied fields.',
                      'fields': [{'field': exc.field, 'message': str(exc)}]}}, 422


@app.errorhandler(Error)
def database_error(exc):
    if exc.errno == 1062:
        for key, label in {'employee_id': 'Employee ID', 'email': 'Email address', 'asset_code': 'Asset ID'}.items():
            if "'" + key + "'" in exc.msg or '.' + key + "'" in exc.msg:
                return {'error': {'message': f'{label} already exists.'}}, 409
        return {'error': {'message': 'A record with those values already exists.'}}, 409
    if exc.errno in (1205, 1213):
        return {'error': {'message': 'This record is busy. Retry the operation.'}}, 409
    app.logger.error('Database error %s', exc.errno)
    return {'error': {'message': 'Database operation failed. Check the backend configuration.'}}, 503


def endpoint(method, path, body_model=None, status_code=200, query_fields=None):
    def register(handler):
        @wraps(handler)
        def dispatch(**kwargs):
            if 'id' in kwargs:
                try:
                    kwargs['id'] = int(kwargs['id'])
                except ValueError:
                    raise ApiError(404, 'Invalid resource ID.') from None
                validate_field('id', 'positive', kwargs['id'])
            if body_model is not None:
                body = request.get_json()
                if not isinstance(body, dict):
                    raise ValidationError('body', 'Enter a JSON object.')
                kwargs['body'] = body if body_model is dict else body_model.model_validate(body)
            for name in signature(handler).parameters.keys() - kwargs.keys():
                if name not in request.args:
                    continue
                value = request.args[name]
                kind = (query_fields or {}).get(name)
                if kind == 'positive':
                    try:
                        value = int(value)
                    except ValueError:
                        raise ValidationError(name, 'Enter a valid employee ID.') from None
                kwargs[name] = validate_field(name, kind, value) if kind else value
            return handler(**kwargs), status_code
        app.add_url_rule(path, view_func=dispatch, methods=[method])
        return handler
    return register


def get_row(conn, table, record_id, lock=False):
    query = f'SELECT * FROM {table} WHERE id = %s'
    if lock:
        query += ' FOR UPDATE'
    row = conn.execute(query, (record_id,)).fetchone()
    if row is None:
        raise ApiError(404, f'{table.rstrip("s").capitalize()} {record_id} was not found.')
    if table == 'subscriptions':
        row['auto_renewal'] = bool(row['auto_renewal'])
    return row


def insert(conn, table, values):
    columns = ', '.join(values)
    placeholders = ', '.join(['%s'] * len(values))
    cursor = conn.execute(f'INSERT INTO {table} ({columns}) VALUES ({placeholders})', tuple(values.values()))
    return get_row(conn, table, cursor.lastrowid)


def update(conn, table, record_id, values):
    assignments = ', '.join(f'{key} = %s' for key in values)
    conn.execute(f'UPDATE {table} SET {assignments}, updated_at = CURRENT_TIMESTAMP WHERE id = %s',
                 (*values.values(), record_id))
    return get_row(conn, table, record_id)


def changes(model, row, body):
    if not body:
        raise ApiError(422, 'Supply at least one field to update.')
    validated = model.model_validate({**{key: row[key] for key in model.model_fields}, **body})
    return validated.model_dump(include=set(body))


def select_rows(conn, base, filters, order):
    clauses, params = [], []
    for clause, values in filters:
        clauses.append(clause)
        params.extend(values)
    where = ' WHERE ' + ' AND '.join(clauses) if clauses else ''
    return conn.execute(base + where + ' ORDER BY ' + order, params).fetchall()


ASSETS = 'SELECT a.*, e.employee_name AS assigned_employee FROM assets a LEFT JOIN employees e ON e.id = a.assigned_employee_id'
ASSET_SORTS = {
    'purchase_price': 'a.purchase_price ASC, a.id',
    '-purchase_price': 'a.purchase_price DESC, a.id',
    'purchase_date': 'a.purchase_date ASC, a.id',
    '-purchase_date': 'a.purchase_date DESC, a.id',
    'asset_code': 'a.asset_code, a.id',
}


@endpoint('POST', '/employees', Employee, status_code=201)
def create_employee(body: Employee):
    with connection() as conn:
        return {'data': insert(conn, 'employees', body.model_dump())}


@endpoint('GET', '/employees')
def list_employees(department: str | None = None):
    filters = [('lower(department) = lower(%s)', [department])] if department else []
    with connection() as conn:
        return {'data': select_rows(conn, 'SELECT * FROM employees', filters, 'employee_name, id')}


@endpoint('GET', '/employees/<id>')
def get_employee(id: int):
    with connection() as conn:
        row = get_row(conn, 'employees', id)
        assets = select_rows(conn, ASSETS, [('a.assigned_employee_id = %s', [id])], 'a.asset_code')
        return {'data': {**row, 'assigned_assets': assets}}


@endpoint('PATCH', '/employees/<id>', dict)
def edit_employee(id: int, body: dict):
    with connection() as conn:
        values = changes(Employee, get_row(conn, 'employees', id, lock=True), body)
        if 'email' in values:
            values['email'] = values['email'].lower()
        return {'data': update(conn, 'employees', id, values)}


@endpoint('POST', '/assets', AssetCreate, status_code=201)
def create_asset(body: AssetCreate):
    with connection() as conn:
        return {'data': insert(conn, 'assets', body.model_dump())}


@endpoint('GET', '/assets', query_fields=dict(category=AssetCategory, status=AssetStatus, assigned_employee_id='positive'))
def list_assets(category: AssetCategory | None = None, status: AssetStatus | None = None,
                assigned_employee_id: int | None = None, search: str = '', sort: str = 'asset_code'):
    if sort not in ASSET_SORTS:
        raise ApiError(422, 'Sort by asset_code, purchase_price or purchase_date. Prefix with - for descending price or date.')
    filters = [(clause, [value]) for clause, value in [
        ('a.asset_category = %s', category), ('a.asset_status = %s', status),
        ('a.assigned_employee_id = %s', assigned_employee_id),
    ] if value is not None]
    if search.strip():
        filters.append(('(LOCATE(%s, a.asset_name) > 0 OR LOCATE(%s, a.asset_code) > 0 OR LOCATE(%s, a.serial_number) > 0)', [search.strip()] * 3))
    with connection() as conn:
        return {'data': select_rows(conn, ASSETS, filters, ASSET_SORTS[sort])}


@endpoint('GET', '/assets/<id>')
def get_asset(id: int):
    with connection() as conn:
        rows = select_rows(conn, ASSETS, [('a.id = %s', [id])], 'a.id')
        if not rows:
            raise ApiError(404, f'Asset {id} was not found.')
        return {'data': rows[0]}


@endpoint('PATCH', '/assets/<id>', dict)
def edit_asset(id: int, body: dict):
    with connection() as conn:
        row = get_row(conn, 'assets', id, lock=True)
        values = changes(Asset, row, body)
        new_status = values.get('asset_status', row['asset_status'])
        if (new_status == 'Assigned') != (row['assigned_employee_id'] is not None):
            raise ApiError(409, 'Use Assign or Unassign before making this status change.')
        return {'data': update(conn, 'assets', id, values)}


@endpoint('POST', '/assets/<id>/assign', Assignment)
def assign_asset(id: int, body: Assignment):
    with connection() as conn:
        row = get_row(conn, 'assets', id, lock=True)
        employee = get_row(conn, 'employees', body.model_dump()["employee_id"], lock=True)
        if row['asset_status'] != 'Available':
            raise ApiError(409, 'Only available assets can be assigned.')
        if employee['employment_status'] != 'Active':
            raise ApiError(409, 'Only active employees can receive assets.')
        return {'data': update(conn, 'assets', id, {
            'asset_status': 'Assigned', 'assigned_employee_id': employee['id'],
        })}


@endpoint('POST', '/assets/<id>/unassign')
def unassign_asset(id: int):
    with connection() as conn:
        row = get_row(conn, 'assets', id, lock=True)
        if row['asset_status'] != 'Assigned':
            raise ApiError(409, 'This asset currently has no assignment.')
        return {'data': update(conn, 'assets', id, {
            'asset_status': 'Available', 'assigned_employee_id': None,
        })}


def subscription_data(row):
    return {**row, 'auto_renewal': bool(row['auto_renewal']), **license_details(row)}


@endpoint('POST', '/subscriptions', Subscription, status_code=201)
def create_subscription(body: Subscription):
    with connection() as conn:
        return {'data': subscription_data(insert(conn, 'subscriptions', body.model_dump()))}


@endpoint('GET', '/subscriptions', query_fields=dict(status=SubscriptionStatus, billing_cycle=BillingCycle))
def list_subscriptions(status: SubscriptionStatus | None = None, billing_cycle: BillingCycle | None = None, search: str = ''):
    filters = [(clause, [value]) for clause, value in [
        ('subscription_status = %s', status), ('billing_cycle = %s', billing_cycle),
    ] if value is not None]
    if search.strip():
        filters.append(('(LOCATE(%s, subscription_name) > 0 OR LOCATE(%s, service_provider) > 0)', [search.strip()] * 2))
    with connection() as conn:
        rows = select_rows(conn, 'SELECT * FROM subscriptions', filters, 'next_renewal_date, id')
        return {'data': [subscription_data(row) for row in rows]}


@endpoint('GET', '/subscriptions/<id>')
def get_subscription(id: int):
    with connection() as conn:
        return {'data': subscription_data(get_row(conn, 'subscriptions', id))}


@endpoint('PATCH', '/subscriptions/<id>', dict)
def edit_subscription(id: int, body: dict):
    with connection() as conn:
        values = changes(Subscription, get_row(conn, 'subscriptions', id, lock=True), body)
        return {'data': subscription_data(update(conn, 'subscriptions', id, values))}


@endpoint('POST', '/subscriptions/<id>/renew')
def renew_subscription(id: int):
    with connection() as conn:
        row = get_row(conn, 'subscriptions', id, lock=True)
        if row['subscription_status'] != 'Active':
            raise ApiError(409, 'Only active subscriptions can be renewed.')
        try:
            renewal_date = next_date(row['next_renewal_date'], row['billing_cycle'])
        except (ValueError, OverflowError):
            raise ApiError(422, 'Renewal would exceed the supported date range.') from None
        return {'data': subscription_data(update(conn, 'subscriptions', id, {'next_renewal_date': renewal_date}))}


def dashboard_data():
    with connection() as conn:
        return dashboard(
            conn.execute('SELECT * FROM assets').fetchall(),
            conn.execute('SELECT * FROM subscriptions').fetchall(),
        )


@endpoint('GET', '/dashboard/summary')
def summary():
    return {'data': dashboard_data()[0]}


@endpoint('GET', '/dashboard/expenses')
def expenses():
    return {'data': dashboard_data()[1]}


@endpoint('GET', '/dashboard/upcoming-renewals')
def upcoming_renewals():
    return {'data': [subscription_data(row) for row in dashboard_data()[2]]}




