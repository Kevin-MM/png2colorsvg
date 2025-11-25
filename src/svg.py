import numpy as np
import potrace


def build_svg_data(image: np.ndarray, labels: np.ndarray, centers: np.ndarray, transparent_background: bool = False) -> str:
    height, width = image.shape[:2]

    svg_header = (
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}">\n'
    )

    svg_paths = [svg_header]

    # Determine the background color index if transparency is requested
    background_idx = -1
    if transparent_background:
        # The most frequent label is assumed to be the background
        background_idx = np.bincount(labels).argmax()

    # Loop over each color cluster
    for idx, color in enumerate(centers):
        if idx == background_idx:
            continue

        mask = (labels == idx).reshape(image.shape[:2]).astype(np.bool_)
        mask = ~mask

        bmp = potrace.Bitmap(mask)
        path = bmp.trace(40)

        # Convert traced path to SVG path string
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
