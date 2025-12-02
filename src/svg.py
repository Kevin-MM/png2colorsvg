import numpy as np
import potrace
import re
from collections import Counter
from scour import scour

def optimize_svg(svg_string: str) -> str:
    """Optimize and minify an SVG string using scour.
    
    Applies various optimization techniques including viewbox enabling, comment removal,
    metadata removal, color simplification, and whitespace elimination to reduce file size.
    
    Args:
        svg_string: The SVG content as a string.
    
    Returns:
        Optimized SVG string. Returns the original string if optimization fails.
    """
    options = scour.generateDefaultOptions()
    options.enable_viewboxing = True
    options.strip_comments = True
    options.strip_ids = False
    options.remove_metadata = True
    options.indent_type = None
    options.newlines = False
    options.shorten_ids = False
    options.simple_colors = True
    options.style_to_xml = True
    
    try:
        optimized = scour.scourString(svg_string, options)
        return optimized
    except Exception as e:
        print(f"Warning: SVG optimization failed: {e}")
        return svg_string


def build_svg_data(image: np.ndarray, labels: np.ndarray, centers: np.ndarray) -> str:
    """Convert quantized image data to SVG format using potrace vectorization.
    
    Creates an SVG representation by tracing each color cluster using the potrace
    algorithm. Each cluster becomes a set of path elements with the corresponding fill color.
    
    Args:
        image: Original image as a NumPy array (used for dimensions).
        labels: Flattened array of cluster labels for each pixel.
        centers: Array of color centers in BGR format.
    
    Returns:
        Complete SVG string with all traced paths.
    """
    height, width = image.shape[:2]

    svg_header = (
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}">\n'
    )

    svg_paths = [svg_header]

    for idx, color in enumerate(centers):
        mask = (labels == idx).reshape(image.shape[:2]).astype(np.bool_)
        mask = ~mask

        bmp = potrace.Bitmap(mask)
        path = bmp.trace(40)

        for curve in path:
            d = f"M {curve.start_point.x:.2f} {curve.start_point.y:.2f} "

            for segment in curve.segments:
                if segment.is_corner:
                    d += f"L {segment.c.x:.2f} {segment.c.y:.2f} "
                else:
                    d += f"C {segment.c1.x:.2f} {segment.c1.y:.2f}, {segment.c2.x:.2f} {segment.c2.y:.2f}, {segment.end_point.x:.2f} {segment.end_point.y:.2f} "

            d += "Z"

            svg_paths.append(f'<path d="{d}" fill="rgb({color[2]},{color[1]},{color[0]})"/>\n')

    svg_paths.append("</svg>")

    return ''.join(svg_paths)


def remove_background(svg_content: str, image: np.ndarray) -> str:
    """Identify and remove the background color from SVG content.
    
    Detects the most common color along the image boundary (assumed to be the background),
    finds the closest matching color in the SVG, and removes all path elements with that color.
    
    Args:
        svg_content: The SVG content as a string.
        image: Original image as a NumPy array in BGR format.
    
    Returns:
        Modified SVG string with background paths removed.
    """
    h, w = image.shape[:2]
    boundary_colors = []

    for x in range(w):
        boundary_colors.append(tuple(image[0, x]))  # Top edge
        boundary_colors.append(tuple(image[h - 1, x]))  # Bottom edge

    # Left and right edges (excluding corners)
    for y in range(1, h - 1):
        boundary_colors.append(tuple(image[y, 0]))  # Left edge
        boundary_colors.append(tuple(image[y, w - 1]))  # Right edge

    if not boundary_colors:
        return svg_content

    # Most frequent color on the boundary (BGR)
    bg_bgr = Counter(boundary_colors).most_common(1)[0][0]
    bg_rgb = (bg_bgr[2], bg_bgr[1], bg_bgr[0])

    # 2. Parse SVG to find used colors
    # Find all fill="rgb(r,g,b)"
    matches = re.findall(r'fill="rgb\((\d+),(\d+),(\d+)\)"', svg_content)
    unique_colors = set()
    for r, g, b in matches:
        unique_colors.add((int(r), int(g), int(b)))

    if not unique_colors:
        return svg_content

    # 3. Find closest color in SVG to the detected background
    def color_dist(c1: tuple, c2: tuple) -> int:
        return sum((int(a) - int(b)) ** 2 for a, b in zip(c1, c2))

    closest_color = min(unique_colors, key=lambda c: color_dist(c, bg_rgb))

    r, g, b = closest_color
    # Regex to match the path element with this fill color
    # The format in build_svg_data is: <path d="..." fill="rgb(r,g,b)"/>
    # We use a pattern that matches the tag boundaries.
    pattern = fr'<path[^>]*fill="rgb\({r},{g},{b}\)"[^>]*/>\s*'

    new_svg = re.sub(pattern, '', svg_content)
    return new_svg
