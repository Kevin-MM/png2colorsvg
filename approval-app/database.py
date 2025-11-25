import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'io', 'output', 'tags.db')

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initialize the database with the schema."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Create tables
    cursor.executescript('''
        CREATE TABLE IF NOT EXISTS images (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT UNIQUE NOT NULL,
            original_image TEXT,
            file_path TEXT,
            approved_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            colors_used INTEGER
        );

        CREATE TABLE IF NOT EXISTS tags (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tag_name TEXT UNIQUE NOT NULL,
            category TEXT
        );

        CREATE TABLE IF NOT EXISTS image_tags (
            image_id INTEGER,
            tag_id INTEGER,
            is_auto_generated BOOLEAN DEFAULT 0,
            confidence_score REAL,
            FOREIGN KEY (image_id) REFERENCES images(id) ON DELETE CASCADE,
            FOREIGN KEY (tag_id) REFERENCES tags(id),
            PRIMARY KEY (image_id, tag_id)
        );

        CREATE INDEX IF NOT EXISTS idx_image_tags_tag ON image_tags(tag_id);
        CREATE INDEX IF NOT EXISTS idx_tags_name ON tags(tag_name);
        CREATE INDEX IF NOT EXISTS idx_images_filename ON images(filename);
    ''')
    
    conn.commit()
    conn.close()

def save_approved_image(filename, original_image, file_path, colors_used, tags_data):
    """
    Save an approved image and its tags to the database.
    tags_data is a list of dicts: {'name': 'tagname', 'is_auto': True/False, 'confidence': 0.95}
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # Insert image
        cursor.execute('''
            INSERT OR REPLACE INTO images (filename, original_image, file_path, colors_used, approved_date)
            VALUES (?, ?, ?, ?, ?)
        ''', (filename, original_image, file_path, colors_used, datetime.now()))
        
        image_id = cursor.lastrowid
        if image_id == 0: # In case of REPLACE on existing row where rowid might not change or be returned as expected in some sqlite versions/drivers, but usually lastrowid works for insert.
             # If replace happened, we might need to fetch the ID.
             cursor.execute('SELECT id FROM images WHERE filename = ?', (filename,))
             image_id = cursor.fetchone()['id']

        # Clear existing tags for this image (if re-approving/updating)
        cursor.execute('DELETE FROM image_tags WHERE image_id = ?', (image_id,))
        
        # Insert tags
        for tag in tags_data:
            tag_name = tag['name'].lower().strip()
            
            # Ensure tag exists in tags table
            cursor.execute('INSERT OR IGNORE INTO tags (tag_name) VALUES (?)', (tag_name,))
            
            # Get tag_id
            cursor.execute('SELECT id FROM tags WHERE tag_name = ?', (tag_name,))
            tag_id = cursor.fetchone()['id']
            
            # Link tag to image
            cursor.execute('''
                INSERT INTO image_tags (image_id, tag_id, is_auto_generated, confidence_score)
                VALUES (?, ?, ?, ?)
            ''', (image_id, tag_id, tag.get('is_auto', False), tag.get('confidence', None)))
            
        conn.commit()
        return True
    except Exception as e:
        print(f"Database error: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()

def get_all_tags():
    """Return a list of all unique tags in the database."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT tag_name FROM tags ORDER BY tag_name')
    tags = [row['tag_name'] for row in cursor.fetchall()]
    conn.close()
    return tags

def search_images_by_tags(tags, match_all=False):
    """Search images that have specific tags."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    placeholders = ','.join(['?'] * len(tags))
    
    if match_all:
        query = f'''
            SELECT i.* FROM images i
            JOIN image_tags it ON i.id = it.image_id
            JOIN tags t ON it.tag_id = t.id
            WHERE t.tag_name IN ({placeholders})
            GROUP BY i.id
            HAVING COUNT(DISTINCT t.id) = ?
        '''
        params = tags + [len(tags)]
    else:
        query = f'''
            SELECT DISTINCT i.* FROM images i
            JOIN image_tags it ON i.id = it.image_id
            JOIN tags t ON it.tag_id = t.id
            WHERE t.tag_name IN ({placeholders})
        '''
        params = tags
        
    cursor.execute(query, params)
    images = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return images

def get_tags_for_image(filename):
    """Get all tags for a specific image filename."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT t.tag_name, it.is_auto_generated, it.confidence_score
        FROM tags t
        JOIN image_tags it ON t.id = it.tag_id
        JOIN images i ON i.id = it.image_id
        WHERE i.filename = ?
    ''', (filename,))
    
    tags = []
    for row in cursor.fetchall():
        tags.append({
            'name': row['tag_name'],
            'is_auto': bool(row['is_auto_generated']),
            'confidence': row['confidence_score']
        })
        
    conn.close()
    return tags

def update_tags_for_image(filename, tags_data):
    """Update tags for an existing image."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # Get image ID
        cursor.execute('SELECT id FROM images WHERE filename = ?', (filename,))
        result = cursor.fetchone()
        if not result:
            return False
            
        image_id = result['id']
        
        # Clear existing tags
        cursor.execute('DELETE FROM image_tags WHERE image_id = ?', (image_id,))
        
        # Insert new tags
        for tag in tags_data:
            tag_name = tag['name'].lower().strip()
            
            # Ensure tag exists
            cursor.execute('INSERT OR IGNORE INTO tags (tag_name) VALUES (?)', (tag_name,))
            
            # Get tag_id
            cursor.execute('SELECT id FROM tags WHERE tag_name = ?', (tag_name,))
            tag_id = cursor.fetchone()['id']
            
            # Link tag
            cursor.execute('''
                INSERT INTO image_tags (image_id, tag_id, is_auto_generated, confidence_score)
                VALUES (?, ?, ?, ?)
            ''', (image_id, tag_id, tag.get('is_auto', False), tag.get('confidence', None)))
            
        conn.commit()
        return True
    except Exception as e:
        print(f"Database error: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()

def delete_image(filename):
    """Delete an image and its tags from the database."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('DELETE FROM images WHERE filename = ?', (filename,))
        conn.commit()
        return cursor.rowcount > 0
    except Exception as e:
        print(f"Database error: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()


def get_images(limit=20, offset=0, tag=None):
    """Get approved images with pagination and optional tag filtering."""
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        if tag:
            query = '''
                SELECT DISTINCT i.* FROM images i
                JOIN image_tags it ON i.id = it.image_id
                JOIN tags t ON it.tag_id = t.id
                WHERE t.tag_name = ?
                ORDER BY i.approved_date DESC
                LIMIT ? OFFSET ?
            '''
            params = (tag, limit, offset)
        else:
            query = '''
                SELECT * FROM images
                ORDER BY approved_date DESC
                LIMIT ? OFFSET ?
            '''
            params = (limit, offset)

        cursor.execute(query, params)
        images = [dict(row) for row in cursor.fetchall()]
        
        # Add tags to each image
        for img in images:
            img['tags'] = get_tags_for_image(img['filename'])
        
        return images
    finally:
        conn.close()

def get_image_details(filename):
    """Get full details for an image including tags."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('SELECT * FROM images WHERE filename = ?', (filename,))
        row = cursor.fetchone()
        if not row:
            return None
        
        image = dict(row)
        conn.close() # Close before calling another function that opens a connection
        
        # Get tags using existing function
        image['tags'] = get_tags_for_image(filename)
        return image
    except Exception as e:
        print(f"Database error: {e}")
        return None
    finally:
        # Ensure connection is closed if not already
        try:
            conn.close()
        except:
            pass

def get_image_by_id(image_id):
    """Get full details for an image by ID including tags."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('SELECT * FROM images WHERE id = ?', (image_id,))
        row = cursor.fetchone()
        if not row:
            return None
        
        image = dict(row)
        filename = image['filename']
        conn.close() # Close before calling another function that opens a connection
        
        # Get tags using existing function
        image['tags'] = get_tags_for_image(filename)
        return image
    except Exception as e:
        print(f"Database error: {e}")
        return None
    finally:
        # Ensure connection is closed if not already
        try:
            conn.close()
        except:
            pass

def get_popular_tags(limit=20):
    """Get most popular tags by usage count, excluding unused tags and orphaned images."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # Get all images with their tags
        cursor.execute('''
            SELECT i.filename, t.tag_name
            FROM images i
            INNER JOIN image_tags it ON i.id = it.image_id
            INNER JOIN tags t ON it.tag_id = t.id
        ''')
        
        rows = cursor.fetchall()
        
        # Count tags only for images that actually exist on disk
        from pathlib import Path
        APPROVED_DIR = Path(__file__).parent.parent / 'io' / 'output' / 'approved'
        
        tag_counts = {}
        for row in rows:
            filename = row['filename']
            tag_name = row['tag_name']
            file_path = APPROVED_DIR / filename
            
            # Only count if file exists
            if file_path.exists():
                tag_counts[tag_name] = tag_counts.get(tag_name, 0) + 1
        
        # Sort by count (descending) then by name (ascending)
        sorted_tags = sorted(tag_counts.items(), key=lambda x: (-x[1], x[0]))
        
        # Return just the tag names, up to limit
        return [tag for tag, count in sorted_tags[:limit]]
    except Exception as e:
        print(f"Database error: {e}")
        return []
    finally:
        conn.close()

# Initialize DB on module import if it doesn't exist
if not os.path.exists(DB_PATH):
    init_db()
