import cv2
import numpy as np
import potrace

SCALE_FACTOR = 1
OUTPUT_COLORS = 6

# Load and resize
image = cv2.imread("logo.png")
image = cv2.resize(image, None, fx=SCALE_FACTOR, fy=SCALE_FACTOR, interpolation=cv2.INTER_AREA)



# Save to file
cv2.imwrite("quantized.png", quantized)

# Start SVG file with viewBox
height, width = image.shape[:2]

svg_header = (
    f'<svg xmlns="http://www.w3.org/2000/svg" '
    f'viewBox="0 0 {width} {height}" '
    f'width="{width}" height="{height}">\n'
)

svg_paths = []

# Loop over each color cluster
for idx, color in enumerate(centers):
    if idx == 0:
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

# Write final SVG
with open(f"output.svg", "w") as f:
    f.write(svg_header)
    for p in svg_paths:
        f.write(p)
    f.write("</svg>")
