#!/usr/bin/env python3
"""
Entry point for the SVG Approval Server.
Launches the web interface for reviewing and approving/rejecting processed images.
"""

import sys
import os

# Add approval-app to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'approval-app'))

from server import start_server

if __name__ == "__main__":
    print("Starting approval server at http://localhost:5000")
    start_server()
