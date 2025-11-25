#!/usr/bin/env python3
"""
Database cleanup utility to remove entries for files that no longer exist.
Run this periodically to keep the database in sync with the filesystem.
"""
import os
import sys

# Add parent directory to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.database import get_db_connection, delete_image

APPROVED_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'io', 'output', 'approved')

def cleanup_database():
    """Remove database entries for images that no longer exist on disk."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT id, filename, file_path FROM images')
    images = cursor.fetchall()
    conn.close()
    
    removed_count = 0
    for img in images:
        filename = img['filename']
        file_path = os.path.join(APPROVED_DIR, filename)
        
        if not os.path.exists(file_path):
            print(f"Removing orphaned entry: {filename}")
            delete_image(filename)
            removed_count += 1
    
    print(f"\nCleanup complete. Removed {removed_count} orphaned entries.")
    
    # Show remaining images
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT COUNT(*) as count FROM images')
    count = cursor.fetchone()['count']
    conn.close()
    print(f"Database now has {count} valid images.")

if __name__ == '__main__':
    cleanup_database()
