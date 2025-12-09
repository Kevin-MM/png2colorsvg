import os
import os.path
from time import sleep
import cv2
import argparse
import uuid
import json
from src.quantize import quantize
from src.svg import build_svg_data, remove_background, optimize_svg
import shutil
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

SLEEP_TIME = 1
PROCESSING_DIR = os.path.join("io", "processing")


def log(message: str) -> None:
    """Print a timestamped log message.
    
    Args:
        message: The message to log.
    """
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{timestamp}] {message}")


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


def process_single_file(file_path: str) -> tuple[bool, str]:
    """Process a single image file.
    
    This function is called by worker processes. It processes one image file,
    generating all SVG variations and tags.
    
    Args:
        file_path: Path to the file in the processing directory.
        
    Returns:
        Tuple of (success: bool, message: str) indicating the result.
    """
    # Import tagger inside worker process to avoid pickling issues
    from src.tagger import tagger
    
    try:
        filename = os.path.basename(file_path)
        log(f"Started processing: {filename}")
        
        # Read the image
        image = cv2.imread(file_path)

        if image is None:
            # Move to rejected
            rejected_dir = os.path.join("io", "rejected")
            os.makedirs(rejected_dir, exist_ok=True)
            shutil.move(file_path, os.path.join(rejected_dir, filename))
            return False, f"File rejected (invalid image): {filename}"

        # Create output directory
        output_guid = str(uuid.uuid4())
        output_dir = os.path.join("io", "output", output_guid)
        os.makedirs(output_dir, exist_ok=True)

        # Generate tags for the image
        tags = tagger.generate_tags(file_path, top_k=10)
        tags_file = os.path.join(output_dir, "tags.json")
        with open(tags_file, "w") as f:
            json.dump(tags, f, indent=2)

        # Generate SVG variations (2-10 colors)
        for k in range(2, 11):
            output_file = os.path.join(output_dir, f"{k}.svg")
            write_to_file(image, k, output_file, transparent_background=True)

        # Move original file to output directory
        _, ext = os.path.splitext(filename)
        original_image_path = os.path.join(output_dir, f"original{ext}")
        shutil.move(file_path, original_image_path)

        return True, f"Finished processing: {filename} -> {output_guid}"
    
    except Exception as e:
        return False, f"Error processing {os.path.basename(file_path)}: {str(e)}"


def atomic_grab_file(input_dir: str, processing_dir: str) -> str | None:
    """Atomically grab a file from the input directory.
    
    Uses os.rename() which is atomic at the OS level to ensure only one
    process/thread can grab each file.
    
    Args:
        input_dir: Directory to grab files from.
        processing_dir: Directory to move grabbed files to.
        
    Returns:
        Path to the grabbed file in processing_dir, or None if no files available.
    """
    try:
        files = os.listdir(input_dir)
        if not files:
            return None
            
        for filename in files:
            src_path = os.path.join(input_dir, filename)
            dst_path = os.path.join(processing_dir, filename)
            
            try:
                # Atomic operation - only one process will succeed
                os.rename(src_path, dst_path)
                return dst_path
            except (FileNotFoundError, OSError):
                # File was already grabbed by another process
                continue
                
        return None
    except Exception as e:
        log(f"Error in atomic_grab_file: {e}")
        return None


def main() -> None:
    """Main entry point for the PNG to SVG converter.

    Continuously monitors the io/input directory for new image files. Files are
    processed in parallel using multiple worker processes. For each valid image,
    generates SVG files with 2-10 colors (with transparent backgrounds) and stores
    them in a GUID-named directory under io/output. Also generates a tags.json file
    containing the top 10 auto-generated tags with confidence scores using CLIP.
    Invalid images are moved to io/rejected.

    Exits on KeyboardInterrupt (Ctrl+C).
    """
    parser = argparse.ArgumentParser(description="Convert PNG to color SVG.")
    parser.add_argument(
        "--workers",
        type=int,
        default=1,
        help="Number of parallel worker processes (default: 4)"
    )
    args = parser.parse_args()

    try:
        # Ensure directories exist
        os.makedirs(os.path.join("io", "input"), exist_ok=True)
        os.makedirs(os.path.join("io", "output"), exist_ok=True)
        os.makedirs(os.path.join("io", "rejected"), exist_ok=True)
        os.makedirs(PROCESSING_DIR, exist_ok=True)

        log(f"Entering watch mode with {args.workers} worker(s).")

        with ProcessPoolExecutor(max_workers=args.workers) as executor:
            while True:
                # Check for files and submit them for processing
                futures = []
                
                # First, check for any leftover files in processing directory
                # (These might be from interrupted previous runs)
                if os.path.exists(PROCESSING_DIR):
                    processing_files = [f for f in os.listdir(PROCESSING_DIR) 
                                       if os.path.isfile(os.path.join(PROCESSING_DIR, f))]
                    if processing_files:
                        log(f"Found {len(processing_files)} file(s) in processing directory")
                    for filename in processing_files:
                        file_path = os.path.join(PROCESSING_DIR, filename)
                        future = executor.submit(process_single_file, file_path)
                        futures.append(future)
                
                # Then grab new files from input directory
                while True:
                    file_path = atomic_grab_file(
                        os.path.join("io", "input"),
                        PROCESSING_DIR
                    )
                    if file_path is None:
                        break
                    
                    # Submit to worker pool
                    future = executor.submit(process_single_file, file_path)
                    futures.append(future)
                
                # Wait for all submitted tasks to complete and log results
                if futures:
                    for future in as_completed(futures):
                        success, message = future.result()
                        log(message)
                
                # Sleep before checking for new files
                sleep(SLEEP_TIME)

    except KeyboardInterrupt:
        log("Exiting program.")
    except Exception as e:
        log(f"Fatal error: {e}")


if __name__ == "__main__":
    main()
