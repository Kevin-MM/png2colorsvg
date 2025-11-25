import os
import sys
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add approval-app to path to import database
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'approval-app')))

from database import get_images, get_image_details, get_all_tags, get_image_by_id, get_popular_tags
from storage import get_storage_provider

app = Flask(__name__)
CORS(app) # Enable CORS for Vue.js frontend

storage = get_storage_provider()

@app.route('/api/images', methods=['GET'])
def list_images():
    limit = int(request.args.get('limit', 20))
    offset = int(request.args.get('offset', 0))
    tag = request.args.get('tag')
    
    images = get_images(limit, offset, tag)
    
    # Filter out images where file doesn't exist and enhance with URL
    valid_images = []
    for img in images:
        file_path = storage.get_image_path(img['filename'])
        if os.path.exists(file_path):
            img['url'] = storage.get_image_url(img['filename'])
            valid_images.append(img)
        
    return jsonify(valid_images)

@app.route('/api/image/<int:image_id>', methods=['GET'])
def image_details(image_id):
    image = get_image_by_id(image_id)
    if not image:
        return jsonify({'error': 'Image not found'}), 404
        
    image['url'] = storage.get_image_url(image['filename'])
    return jsonify(image)

@app.route('/api/tags', methods=['GET'])
def list_tags():
    tags = get_all_tags()
    return jsonify(tags)

@app.route('/api/popular-tags', methods=['GET'])
def popular_tags():
    limit = int(request.args.get('limit', 20))
    tags = get_popular_tags(limit)
    return jsonify(tags)

@app.route('/api/download/<int:image_id>', methods=['GET'])
def download_image(image_id):
    """Download endpoint that doesn't expose filename in URL"""
    image = get_image_by_id(image_id)
    if not image:
        return jsonify({'error': 'Image not found'}), 404
    
    try:
        path = storage.get_image_path(image['filename'])
        directory = os.path.dirname(path)
        # Return file with a generic name
        return send_from_directory(directory, image['filename'], as_attachment=True, download_name='logo.svg')
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@app.route('/images/<path:filename>')
def serve_image(filename):
    # Only used if using LocalStorage
    try:
        path = storage.get_image_path(filename)
        directory = os.path.dirname(path)
        return send_from_directory(directory, filename)
    except NotImplementedError:
        return jsonify({'error': 'Storage provider does not support direct serving'}), 400

if __name__ == '__main__':
    app.run(debug=True, port=5001)
