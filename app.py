#!/usr/bin/env python3
"""
Trading212 Backend Proxy - Wersja do Chmury (Railway/Heroku)
Automatycznie detekcjonuje PORT z zmiennych środowiskowych
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import requests
import base64
import os

app = Flask(__name__)
CORS(app)

TRADING212_BASE_URL = 'https://live.trading212.com/api/v0'

def create_auth_header(api_key, api_secret):
    """Tworzy nagłówek Authorization do Trading212 API"""
    credentials = f"{api_key}:{api_secret}"
    encoded = base64.b64encode(credentials.encode()).decode()
    return f"Basic {encoded}"

@app.route('/health', methods=['GET'])
def health():
    """Endpoint do sprawdzenia czy backend działa"""
    return jsonify({'status': 'ok', 'message': 'Trading212 Backend is running!'})

@app.route('/api/trading212/<path:endpoint>', methods=['GET', 'POST', 'PUT', 'DELETE'])
def proxy_trading212(endpoint):
    """
    Główny proxy endpoint - przekazuje żądania do Trading212 API
    """
    try:
        # Pobierz klucze z nagłówków żądania
        api_key = request.headers.get('X-API-Key')
        api_secret = request.headers.get('X-API-Secret')
        
        if not api_key or not api_secret:
            return jsonify({'error': 'Missing X-API-Key or X-API-Secret headers'}), 400
        
        # Konstruuj URL do Trading212 API
        url = f"{TRADING212_BASE_URL}/{endpoint}"
        
        # Skopiuj query parameters
        if request.query_string:
            url = f"{url}?{request.query_string.decode()}"
        
        # Przygotuj nagłówki
        headers = {
            'Authorization': create_auth_header(api_key, api_secret),
            'Content-Type': 'application/json'
        }
        
        # Wykonaj żądanie do Trading212
        if request.method == 'GET':
            response = requests.get(url, headers=headers, timeout=10)
        elif request.method == 'POST':
            response = requests.post(url, headers=headers, json=request.get_json(), timeout=10)
        elif request.method == 'PUT':
            response = requests.put(url, headers=headers, json=request.get_json(), timeout=10)
        elif request.method == 'DELETE':
            response = requests.delete(url, headers=headers, timeout=10)
        
        # Zwróć odpowiedź
        if response.status_code in [200, 201, 204]:
            try:
                return jsonify(response.json()), response.status_code
            except:
                return '', response.status_code
        else:
            return jsonify({
                'error': 'Trading212 API Error',
                'status': response.status_code,
                'details': response.text[:500]
            }), response.status_code
    
    except requests.exceptions.Timeout:
        return jsonify({'error': 'Request timeout - Trading212 API is slow'}), 504
    except requests.exceptions.ConnectionError:
        return jsonify({'error': 'Cannot connect to Trading212 API'}), 503
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    # Pobierz port z zmiennych środowiskowych (Railway)
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
