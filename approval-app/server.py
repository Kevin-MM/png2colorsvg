import os
import shutil
from flask import Flask, jsonify, request, send_from_directory, render_template

app = Flask(__name__)

# Configuration
IO_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'io'))
PROCESSED_DIR = os.path.join(IO_DIR, 'output', 'processed')
APPROVED_DIR = os.path.join(IO_DIR, 'output', 'approved')
APPROVED_ORIGINALS_DIR = os.path.join(IO_DIR, 'output', 'approved_originals')
REJECTED_DIR = os.path.join(IO_DIR, 'output', 'rejected')

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/items', methods=['GET'])
def get_items():
    """List all processed folders."""
    items = []
    if os.path.exists(PROCESSED_DIR):
        for folder_name in os.listdir(PROCESSED_DIR):
            folder_path = os.path.join(PROCESSED_DIR, folder_name)
            if os.path.isdir(folder_path):
                # Find the original image (assuming it has the same name as the folder + extension)
                # But wait, the original image is moved to the processed folder as well.
                # Let's list all files in the folder.
                files = os.listdir(folder_path)
                original_image = None
                svgs = []
                
                for file in files:
                    if file.lower().endswith(('.png', '.jpg', '.jpeg')):
                        original_image = file
                    elif file.lower().endswith('.svg'):
                        svgs.append(file)
                
                # Sort SVGs to be consistent
                svgs.sort()
                
                if original_image:
                     items.append({
                        'folder': folder_name,
                        'original': original_image,
                        'svgs': svgs
                    })
    return jsonify(items)

@app.route('/approved')
def approved_page():
    return render_template('approved.html')

@app.route('/api/approved', methods=['GET'])
def get_approved_items():
    """List all approved SVGs."""
    items = []
    if os.path.exists(APPROVED_DIR):
        files = os.listdir(APPROVED_DIR)
        svgs = [f for f in files if f.lower().endswith('.svg')]
        svgs.sort()
        items = svgs
    return jsonify(items)

@app.route('/images/<path:subpath>')
def serve_image(subpath):
    """Serve images from the io/output directory."""
    return send_from_directory(os.path.join(IO_DIR, 'output'), subpath)

import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import save_approved_image
from tagger import tagger

@app.route('/api/generate-tags', methods=['POST'])
def generate_tags():
    """Generate tags for an image using CLIP."""
    data = request.json
    folder_name = data.get('folder')
    image_name = data.get('image')
    
    if not image_name:
        return jsonify({'error': 'Missing image name'}), 400
        
    if not folder_name:
        # Assume it's an approved image
        # The image_name is the SVG filename (e.g., "image-3.svg")
        # The original is saved with the same base name but the original extension (e.g., "image-3.png")
        base_name = os.path.splitext(image_name)[0]
        
        # Try to find the original with common extensions
        original_path = None
        for ext in ['.png', '.jpg', '.jpeg']:
            test_path = os.path.join(APPROVED_ORIGINALS_DIR, base_name + ext)
            if os.path.exists(test_path):
                original_path = test_path
                print(f"Found original for approved image: {base_name + ext}")
                break
        
        if not original_path:
            return jsonify({'error': 'Original image not found. Cannot regenerate tags.'}), 404
            
        target_path = original_path
            
    else:
        # Existing logic for processed images
        # Construct path to image
        # If it's an SVG, we should use the original image for tagging because PIL doesn't support SVG
        # and the content is the same.
        target_path = os.path.join(PROCESSED_DIR, folder_name, image_name)
        
        if image_name.lower().endswith('.svg'):
            # Look for original image in the same folder
            folder_path = os.path.join(PROCESSED_DIR, folder_name)
            if os.path.exists(folder_path):
                for file in os.listdir(folder_path):
                    if file.lower().endswith(('.png', '.jpg', '.jpeg')):
                        target_path = os.path.join(folder_path, file)
                        print(f"Using original image for tagging: {file}")
                        break
        
        if not os.path.exists(target_path):
            # Fallback for approved images if needed later
            target_path = os.path.join(APPROVED_DIR, image_name)
            # If approved image is SVG, we might be out of luck unless we stored the original
            # But for now, let's assume we are tagging during review (processed folder)
            if not os.path.exists(target_path):
                 return jsonify({'error': 'Image not found'}), 404
            
    # Generate tags
    print(f"Generating tags for {target_path}")
    tags = tagger.generate_tags(target_path)
    print(f"Generated {len(tags)} tags: {tags}")
    return jsonify({'tags': tags})

from database import get_tags_for_image, update_tags_for_image, delete_image

@app.route('/api/image-tags', methods=['GET', 'POST'])
def handle_image_tags():
    """Get or update tags for an approved image."""
    if request.method == 'GET':
        filename = request.args.get('filename')
        if not filename:
            return jsonify({'error': 'Missing filename'}), 400
        tags = get_tags_for_image(filename)
        return jsonify({'tags': tags})
        
    elif request.method == 'POST':
        data = request.json
        filename = data.get('filename')
        tags = data.get('tags')
        
        if not filename or tags is None:
            return jsonify({'error': 'Missing filename or tags'}), 400
            
        success = update_tags_for_image(filename, tags)
        if success:
            return jsonify({'status': 'success'})
        else:
            return jsonify({'error': 'Failed to update tags'}), 500

@app.route('/api/delete-approved', methods=['POST'])
def delete_approved_item():
    """Delete an approved image, its original, and database record."""
    data = request.json
    filename = data.get('filename')
    
    if not filename:
        return jsonify({'error': 'Missing filename'}), 400
        
    # Delete from database
    if not delete_image(filename):
        # Even if DB delete fails (maybe not in DB?), try to delete files
        print(f"Warning: Failed to delete {filename} from database or not found.")
        
    # Delete SVG file
    svg_path = os.path.join(APPROVED_DIR, filename)
    if os.path.exists(svg_path):
        os.remove(svg_path)
        
    # Delete original image
    # Try to find with common extensions
    base_name = os.path.splitext(filename)[0]
    for ext in ['.png', '.jpg', '.jpeg']:
        original_path = os.path.join(APPROVED_ORIGINALS_DIR, base_name + ext)
        if os.path.exists(original_path):
            os.remove(original_path)
            break
            
    return jsonify({'status': 'success'})

@app.route('/api/approve', methods=['POST'])
def approve_item():
    """Approve a specific SVG and delete the rest."""
    data = request.json
    folder_name = data.get('folder')
    svg_name = data.get('svg')
    tags = data.get('tags', [])
    original_image = data.get('original', '')
    
    if not folder_name or not svg_name:
        return jsonify({'error': 'Missing folder or svg name'}), 400
    
    source_folder = os.path.join(PROCESSED_DIR, folder_name)
    source_svg_path = os.path.join(source_folder, svg_name)
    
    if not os.path.exists(source_svg_path):
        return jsonify({'error': 'File not found'}), 404
        
    # Move approved SVG
    os.makedirs(APPROVED_DIR, exist_ok=True)
    destination_svg_path = os.path.join(APPROVED_DIR, svg_name)
    
    # Handle duplicate names in approved folder
    final_filename = svg_name
    if os.path.exists(destination_svg_path):
        base, ext = os.path.splitext(svg_name)
        counter = 1
        while os.path.exists(os.path.join(APPROVED_DIR, f"{base}_{counter}{ext}")):
            counter += 1
        final_filename = f"{base}_{counter}{ext}"
        destination_svg_path = os.path.join(APPROVED_DIR, final_filename)

    shutil.copy2(source_svg_path, destination_svg_path)
    
    # Save original image if it exists
    if original_image:
        original_source_path = os.path.join(source_folder, original_image)
        if os.path.exists(original_source_path):
            os.makedirs(APPROVED_ORIGINALS_DIR, exist_ok=True)
            # Use the final filename base but keep original extension
            base_name = os.path.splitext(final_filename)[0]
            orig_ext = os.path.splitext(original_image)[1]
            destination_original_path = os.path.join(APPROVED_ORIGINALS_DIR, base_name + orig_ext)
            shutil.copy2(original_source_path, destination_original_path)
    
    # Save metadata to database
    # Extract color count from filename (e.g., image-3.svg -> 3)
    try:
        colors_used = int(svg_name.rsplit('-', 1)[1].split('.')[0])
    except:
        colors_used = 0
        
    save_approved_image(
        filename=final_filename,
        original_image=original_image,
        file_path=destination_svg_path,
        colors_used=colors_used,
        tags_data=tags
    )
    
    # Delete the processed folder
    shutil.rmtree(source_folder)
    
    return jsonify({'status': 'success'})

@app.route('/api/reject', methods=['POST'])
def reject_item():
    """Reject the entire folder (permanently delete)."""
    data = request.json
    folder_name = data.get('folder')
    
    if not folder_name:
        return jsonify({'error': 'Missing folder name'}), 400
        
    source_folder = os.path.join(PROCESSED_DIR, folder_name)
    
    if not os.path.exists(source_folder):
        return jsonify({'error': 'Folder not found'}), 404
    
    # Permanently delete the folder
    try:
        shutil.rmtree(source_folder)
        return jsonify({'status': 'success'})
    except Exception as e:
        print(f"Error deleting folder {source_folder}: {e}")
        return jsonify({'error': str(e)}), 500

def start_server():
    app.run(debug=True, port=5000, use_reloader=False)

if __name__ == "__main__":
    start_server()
