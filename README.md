# png2colorsvg

png2colorsvg is a batch processing tool written in Python that automatically converts PNG images into color SVG files. The tool generates multiple SVG variations with 2-10 colors, each with transparent backgrounds.

## Features

- 🎨 **Color Quantization**: Uses k-means clustering to intelligently reduce images to 2-10 colors
- 🔄 **Automatic Vectorization**: Traces bitmap images into smooth vector paths using potrace
- 🌟 **Transparent Backgrounds**: Automatically detects and removes background colors
- 📦 **Batch Processing**: Watches a directory and automatically processes new images
- ⚡ **Optimized Output**: Minimizes SVG file size using scour optimization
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

## Usage

```bash
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
python main.py
```


> IMPORTANT: The io directory and it's subdirectories are created the first time the program is run.



1. Place PNG images in the `io/input/` directory
2. The tool will automatically process each image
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
    └── original.png   # Original input image
```

### Rationale

Converting PNGs to colored SVGs is not an exact science.  Each input image will be quantized into a varying number of colors before being vectorized.  Some images will be better converted than others, and some images will be better converted with more colors than others.  Since the program creates multiple variation of each input image, you can inspect the outputs and pick which one you like best.

## Project Structure

```
png2colorsvg/
├── main.py              # Entry point and file watcher
├── requirements.txt     # Python dependencies
├── src/
│   ├── quantize.py     # K-means color quantization
│   └── svg.py          # SVG generation and optimization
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
