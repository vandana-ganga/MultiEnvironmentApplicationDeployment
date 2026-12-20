from flask import Flask,jsonify,render_template, request, redirect, url_for
from flask_pymongo import PyMongo
from bson.objectid import ObjectId
from datetime import datetime
from dotenv import load_dotenv
import os
import logging
from flask_cors import CORS

# Load environment variables from the .env file
load_dotenv()

logging.basicConfig(
    level=os.getenv('LOG_LEVEL', 'INFO'),
    format='%(asctime)s [%(levelname)s] [backend-prod] %(message)s',
)
log = logging.getLogger(__name__)
# Keep MongoDB driver chatter (heartbeats, command events) out of the app logs
logging.getLogger('pymongo').setLevel(logging.WARNING)

app = Flask(__name__)
CORS(app)

app.config['MONGO_URI'] = os.getenv('MONGO_URI')

# Initialize MongoDB client
mongo = PyMongo(app)
log.info("Starting %s backend, MongoDB database: %s", os.getenv('APP_ENV', 'production'), mongo.db.name)


@app.route('/health')
def health():
    """Liveness/readiness probe used by Docker healthchecks."""
    try:
        mongo.cx.admin.command('ping')
        return jsonify({"status": "ok", "environment": "Production", "database": mongo.db.name})
    except Exception as exc:
        log.error("Health check failed: %s", exc)
        return jsonify({"status": "error", "environment": "Production", "error": str(exc)}), 503


@app.errorhandler(Exception)
def handle_error(exc):
    log.exception("Unhandled error on %s %s", request.method, request.path)
    return jsonify({"error": str(exc), "environment": "Production"}), 500

@app.route('/')
def index():
    todos = mongo.db.todos.find().sort('created_at', -1)
    return render_template('index.html', todos=todos)

@app.route('/add', methods=['POST'])
def add():
    title = request.form.get('title')
    description = request.form.get('description')
    if title:
        todo = {
            'title': title,
            'description': description,
            'completed': False,
            'created_at': datetime.utcnow()
        }
        mongo.db.todos.insert_one(todo)
    return redirect(url_for('index'))

@app.route('/complete/<id>')
def complete(id):
    todo = mongo.db.todos.find_one({'_id': ObjectId(id)})
    if todo:
        mongo.db.todos.update_one(
            {'_id': ObjectId(id)},
            {'$set': {'completed': not todo.get('completed', False)}}
        )
    return redirect(url_for('index'))

@app.route('/delete/<id>')
def delete(id):
    mongo.db.todos.delete_one({'_id': ObjectId(id)})
    return redirect(url_for('index'))

@app.route('/api/tickets', methods=['GET'])
def get_tickets():
    """Fetch production environment tickets"""
    todos = list(mongo.db.todos.find({}, {"_id": 0, "title": 1, "description": 1, "completed": 1, "created_at": 1}))
    
    for todo in todos:
        todo["created_at"] = todo["created_at"].isoformat() if "created_at" in todo else None
    
    
    return jsonify({"tasks": todos, "environment": "Production"})

if __name__ == '__main__':
    # Local fallback only; in the container the app is served by gunicorn.
    app.run(
        host="0.0.0.0",
        port=int(os.getenv('PORT', 3002)),
        debug=os.getenv('FLASK_DEBUG', '0') == '1',
    )
