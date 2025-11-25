import os.path
from time import sleep
import cv2
import argparse
from src.quantize import quantize
from src.svg import build_svg_data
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
    data = build_svg_data(image, labels, centers, transparent_background)
    
    # Optimize SVG before writing
    optimized_data = optimize_svg(data)

    with open(output_file, 'w') as f:
        f.write(optimized_data)


def main():
    parser = argparse.ArgumentParser(description="Convert PNG to color SVG.")


    parser.add_argument(
        "--max-output-colors",
        type=int,
        default=5,
        help=(
            "Used to specify the maximum number of quantization steps to be used. "
            "For example if 4 is given, the program will output 3 svgs. output-2.svg will be 2 "
            "colors, output-3.svg will be 3 colors, and output-4.svg will be 4 colors. The default value is 5. "
            "Possible values are between 2 and 20 inclusive."
        ),
    )
    args = parser.parse_args()

    try:
        # Running in watch mode
        print("Entering watch mode.")

        if args.max_output_colors < 2 or args.max_output_colors > 20:
            raise Exception(parser._option_string_actions["--max-output-colors"].help)

        while True:
            for file in os.listdir(os.path.join("io", "input")):
                print(f"Started processing: {file}")
                file_path = os.path.join("io", "input", file)
                image = cv2.imread(file_path)

                if image is None:
                    shutil.move(file_path, os.path.join("io", "output", "rejected", file))
                    print(f"File rejected: {file}")
                    continue

                dir_path = os.path.join("io", "output", "processed", os.path.splitext(file)[0])
                os.makedirs(dir_path, exist_ok=True)

                i = 2
                while i <= args.max_output_colors:
                    file_name, _ = os.path.splitext(file)
                    output_file = os.path.join(dir_path, f"{file_name}-{i}.svg")
                    write_to_file(image, i, output_file, transparent_background=True)
                    i += 1

                shutil.move(file_path, os.path.join(dir_path, file))
                print(f"Finished processing: {file}")

            sleep(SLEEP_TIME)


    except KeyboardInterrupt:
        print("Exiting program.")
    except Exception as e:
        print(e)


if __name__ == "__main__":
    main()
