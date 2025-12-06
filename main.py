import os.path
from time import sleep
import cv2
import argparse
import uuid
import json
from src.quantize import quantize
from src.svg import build_svg_data, remove_background, optimize_svg
from src.tagger import tagger
import shutil

SLEEP_TIME = 1


def write_to_file(
    image: cv2.Mat,
    output_colors: int,
    output_file: str,
    transparent_background: bool = False,
) -> None:
    """Generate and write an optimized SVG file from an image.

    Args:
        image: NumPy array representing the input image (BGR format).
        output_colors: Number of colors to quantize the image to.
        output_file: Path where the SVG file will be written.
        transparent_background: If True, removes the background color from the SVG.
    """
    _, labels, centers = quantize(image, output_colors)
    data = build_svg_data(image, labels, centers)

    if transparent_background:
        data = remove_background(data, image)

    optimized_data = optimize_svg(data)

    with open(output_file, "w") as f:
        f.write(optimized_data)


def main() -> None:
    """Main entry point for the PNG to SVG converter.

    Continuously monitors the io/input directory for new image files. For each valid
    image, generates SVG files with 2-10 colors (with transparent backgrounds) and
    stores them in a GUID-named directory under io/output. Also generates a tags.json
    file containing the top 10 auto-generated tags with confidence scores using CLIP.
    Invalid images are moved to io/rejected. The original input file is preserved in
    the output directory.

    Exits on KeyboardInterrupt (Ctrl+C).
    """
    parser = argparse.ArgumentParser(description="Convert PNG to color SVG.")
    args = parser.parse_args()

    try:
        # Ensure input/output directories exist since we removed .gitkeep
        os.makedirs(os.path.join("io", "input"), exist_ok=True)
        os.makedirs(os.path.join("io", "output"), exist_ok=True)
        os.makedirs(os.path.join("io", "rejected"), exist_ok=True)

        print("Entering watch mode.")

        while True:
            for file in os.listdir(os.path.join("io", "input")):
                print(f"Started processing: {file}")
                file_path = os.path.join("io", "input", file)
                image = cv2.imread(file_path)

                if image is None:
                    rejected_dir = os.path.join("io", "rejected")
                    os.makedirs(rejected_dir, exist_ok=True)
                    shutil.move(file_path, os.path.join(rejected_dir, file))
                    print(f"File rejected: {file}")
                    continue

                output_guid = str(uuid.uuid4())
                output_dir = os.path.join("io", "output", output_guid)
                os.makedirs(output_dir, exist_ok=True)
                print(f"  Processing into output directory: {output_guid}")

                # Generate tags for the image
                print("  Generating tags...")
                tags = tagger.generate_tags(file_path, top_k=10)
                tags_file = os.path.join(output_dir, "tags.json")
                with open(tags_file, "w") as f:
                    json.dump(tags, f, indent=2)
                print(f"  Saved {len(tags)} tags to tags.json")

                for k in range(2, 11):
                    output_file = os.path.join(output_dir, f"{k}.svg")
                    write_to_file(image, k, output_file, transparent_background=True)
                    print(f"    Generated k={k}")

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
