import os.path
from time import sleep
import cv2
import argparse
import uuid
from src.quantize import quantize
from src.svg import build_svg_data, remove_background
import shutil
from io import StringIO
from scour import scour

SLEEP_TIME = 1


def optimize_svg(svg_string):
    """Optimize/minify SVG string using scour."""
    options = scour.generateDefaultOptions()
    options.enable_viewboxing = True
    options.strip_comments = True
    options.strip_ids = False
    options.remove_metadata = True
    options.indent_type = None  # No indentation for smaller file
    options.newlines = False    # Remove newlines
    options.shorten_ids = False
    options.simple_colors = True
    options.style_to_xml = True
    
    # Use scourString for direct string processing
    try:
        optimized = scour.scourString(svg_string, options)
        return optimized
    except Exception as e:
        print(f"Warning: SVG optimization failed: {e}")
        # Return original if optimization fails
        return svg_string


def write_to_file(image, output_colors, output_file, transparent_background=False):
    _, labels, centers = quantize(image, output_colors)
    data = build_svg_data(image, labels, centers)
    
    if transparent_background:
        data = remove_background(data, image)
    
    # Optimize SVG before writing
    optimized_data = optimize_svg(data)

    with open(output_file, 'w') as f:
        f.write(optimized_data)


def main():
    parser = argparse.ArgumentParser(description="Convert PNG to color SVG.")
    args = parser.parse_args()

    try:
        # Running in watch mode
        print("Entering watch mode.")

        while True:
            for file in os.listdir(os.path.join("io", "input")):
                print(f"Started processing: {file}")
                file_path = os.path.join("io", "input", file)
                image = cv2.imread(file_path)

                if image is None:
                    # Move to rejected if not a valid image
                    rejected_dir = os.path.join("io", "rejected")
                    os.makedirs(rejected_dir, exist_ok=True)
                    shutil.move(file_path, os.path.join(rejected_dir, file))
                    print(f"File rejected: {file}")
                    continue

                # Generate a GUID for the output directory
                output_guid = str(uuid.uuid4())
                output_dir = os.path.join("io", "output", output_guid)
                os.makedirs(output_dir, exist_ok=True)
                print(f"  Processing into output directory: {output_guid}")

                # Generate SVGs for k=2 to k=10
                for k in range(2, 11):
                    output_file = os.path.join(output_dir, f"{k}.svg")
                    
                    # Generate and write SVG
                    write_to_file(image, k, output_file, transparent_background=True)
                    print(f"    Generated k={k}")

                # Move input file to output directory as original.{ext}
                _, ext = os.path.splitext(file)
                original_image_path = os.path.join(output_dir, f"original{ext}")
                shutil.move(file_path, original_image_path)
                
                print(f"Finished processing: {file}")

            sleep(SLEEP_TIME)


    except KeyboardInterrupt:
        print("Exiting program.")
    except Exception as e:
        print(e)


if __name__ == "__main__":
    main()
