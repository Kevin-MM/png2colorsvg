# png2colorsvg

png2colorsvg is a batch processing tool written in Python that automatically converts PNG images into color SVG files. The tool generates multiple SVG variations with 2-10 colors, each with transparent backgrounds.

## Features

- 🎨 **Color Quantization**: Uses k-means clustering to intelligently reduce images to 2-10 colors
- 🔄 **Automatic Vectorization**: Traces bitmap images into smooth vector paths using potrace
- 🌟 **Transparent Backgrounds**: Automatically detects and removes background colors
- 🏷️ **AI-Powered Tagging**: Automatically generates semantic tags using CLIP (OpenAI's vision model)
- 📦 **Batch Processing**: Watches a directory and automatically processes new images
- ⚡ **Parallel Processing**: Processes multiple images simultaneously using worker processes
- 🔒 **Thread-Safe**: Atomic file operations prevent race conditions
- 🎯 **Optimized Output**: Minimizes SVG file size using scour optimization
- 🆔 **GUID Organization**: Each processed image gets its own unique output directory

## Installation (Tested on Linux)

1. **Clone the repository:**
```bash
git clone https://github.com/Kevin-MM/png2colorsvg.git
cd png2colorsvg
```

2. **Create a virtual environment (recommended):**
```bash
python -m venv .venv
```

3. **Install dependencies:**
```bash
.venv/bin/pip install -r requirements.txt
```

## Requirements

- Python 3.8+
- numpy==2.2.6
- opencv-python==4.12.0.88
- potracer==0.0.4
- scour
- Pillow
- torch (CPU version)
- torchvision
- CLIP (OpenAI's vision model)

## Usage

### Basic Usage

```bash
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
python main.py
```

### Configure Worker Count

Control the number of parallel workers (default: 4):

```bash
# Use 8 parallel workers for faster processing
python main.py --workers 8

# Use 1 worker for sequential processing
python main.py --workers 1
```

> **TIP**: Set workers to match your CPU core count for optimal performance.

> IMPORTANT: The io directory and its subdirectories are created the first time the program is run.

### Workflow

1. Place PNG images in the `io/input/` directory
2. The tool will automatically process each image in parallel
3. Generated SVGs will appear in `io/output/{GUID}/`
4. Invalid images are moved to `io/rejected/`

### Output Structure

For each processed image, a new directory with a unique GUID is created:

```
io/output/
└── {uuid}/
    ├── 2.svg          # 2-color version
    ├── 3.svg          # 3-color version
    ├── 4.svg          # 4-color version
    ├── ...
    ├── 10.svg         # 10-color version
    ├── original.png   # Original input image
    └── tags.json      # Auto-generated semantic tags with confidence scores
```

### Rationale

Converting PNGs to colored SVGs is not an exact science.  Each input image will be quantized into a varying number of colors before being vectorized.  Some images will be better converted than others, and some images will be better converted with more colors than others.  Since the program creates multiple variation of each input image, you can inspect the outputs and pick which one you like best.

## Image Tagging

png2colorsvg automatically generates semantic tags for every processed image using **CLIP** (Contrastive Language-Image Pre-Training), OpenAI's powerful vision-language model. This helps categorize and describe images without manual labeling.

### How It Works

1. **AI Model**: Uses the CLIP ViT-B/32 model to understand image content
2. **Tag Matching**: Compares each image against a curated list of tags (`src/tags.txt`)
3. **Confidence Scores**: Returns the top 10 tags with confidence scores (0-1 range)
4. **Automatic Output**: Saves results to `tags.json` in each output directory

### Tags File Format

The `tags.json` file contains an array of tag objects:

```json
[
  {
    "name": "logo",
    "confidence": 0.8542,
    "is_auto": true
  },
  {
    "name": "icon",
    "confidence": 0.7123,
    "is_auto": true
  }
]
```

### Customizing Tags

You can customize the available tags by editing `src/tags.txt`:
- One tag per line
- Tags are automatically lowercased and deduplicated
- Delete the `src/tags_embeddings.pt` file to force re-computation after changes

### Performance

- **First Run**: Takes longer as CLIP embeddings are computed for all tags
- **Cached Embeddings**: Subsequent runs are much faster using cached embeddings in `src/tags_embeddings.pt`
- **CPU Processing**: Uses CPU by default to avoid CUDA compatibility issues

## Project Structure

```
png2colorsvg/
├── main.py              # Entry point and file watcher
├── requirements.txt     # Python dependencies
├── src/
│   ├── quantize.py     # K-means color quantization
│   ├── svg.py          # SVG generation and optimization
│   ├── tagger.py       # CLIP-based image tagging
│   ├── tags.txt        # List of available tags (customizable)
│   └── tags_embeddings.pt  # Cached CLIP embeddings (generated)
├── io/
│   ├── input/          # Drop images here
│   ├── output/         # Processed SVGs appear here
│   └── rejected/       # Invalid images moved here
```

## Stopping the Tool

Press `Ctrl+C` to gracefully exit the watch mode.

## Error Handling

- **Invalid Images**: Files that can't be read as images are moved to `io/rejected/`
- **Processing Errors**: Error messages are printed to console
- **Optimization Failures**: Falls back to unoptimized SVG if scour fails

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- Built with [OpenCV](https://opencv.org/) for image processing
- Uses [potrace](https://potrace.sourceforge.net/) for vectorization
- Optimized with [scour](https://github.com/scour-project/scour) for SVG minification

## Troubleshooting

### Images not processing?
- Ensure images are valid PNG files
- Check the `io/rejected/` directory for failed files
- Verify file permissions
