from pathlib import Path

from flask import send_from_directory

from backend.main import app

PUBLIC = Path(__file__).resolve().parent / 'frontend' / 'public'


@app.get('/')
def home():
    return send_from_directory(PUBLIC, 'index.html')


@app.get('/app.js')
def frontend_script():
    return send_from_directory(PUBLIC, 'app.js')


@app.get('/style.css')
def frontend_styles():
    return send_from_directory(PUBLIC, 'style.css')


@app.get('/config')
def frontend_config():
    return {'apiUrl': ''}, 200, {'Cache-Control': 'no-store'}
