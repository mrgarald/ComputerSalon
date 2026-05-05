import sys
import os

sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from app import app, init_db

if __name__ == '__main__':
    init_db()
    app.run(host='127.0.0.1', port=5004, debug=False)