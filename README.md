```
██████╗  ██████╗ ███╗   ██╗██╗   ██╗██╗  ██╗███████╗██████╗
██╔══██╗██╔════╝ ████╗  ██║██║   ██║██║ ██╔╝██╔════╝██╔══██╗
██████╔╝██║  ███╗██╔██╗ ██║██║   ██║█████╔╝ █████╗  ██████╔╝
██╔══██╗██║   ██║██║╚██╗██║██║   ██║██╔═██╗ ██╔══╝  ██╔══██╗
██████╔╝╚██████╔╝██║ ╚████║╚██████╔╝██║  ██╗███████╗██║  ██║
╚═════╝  ╚═════╝ ╚═╝  ╚═══╝ ╚═════╝ ╚═╝  ╚═╝╚══════╝╚═╝  ╚═╝

              D R O P .  N U K E .  N O R M A L I Z E .

             [ CUDA ACCELERATED ]    [ VERSION 1.1.0 ]
```

## Features

- AI background removal using BiRefNet General Lite
- NVIDIA CUDA acceleration
- Optimized GPU memory allocation
- Automatic GPU memory arena shrinkage
- Live folder monitoring
- Automatic cropping and product normalization
- Transparent WebP export
- One-click Windows launcher
- Tabbed File Explorer integration
- Original image preservation
- No subscription or cloud processing fees

## Performance

Tested on NVIDIA GTX 1660 SUPER (6 GB VRAM).

| Configuration | Seconds per image |
|---|---:|
| BRIA RMBG before optimization | 24.10 |
| BiRefNet Lite before optimization | 8.35 |
| BG nukeR optimized | 0.99 |

Approximately 24x faster than our initial bottleneck.
Performance varies by hardware and image complexity.

## Installation

Requires Windows 11, Python 3.13 and compatible NVIDIA drivers.

    py -3.13 -m pip install -r requirements.txt

The AI model downloads automatically on first launch.

## Usage

1. Launch Launch.bat.
2. Drop images into INPUT.
3. Retrieve normalized images from OUTPUT.
4. Original images are preserved in PROCESSED.

## FROST — local artwork previews

Use the separate `Frost.bat` launcher to make frosted-glass preview copies of normalized images without loading the AI model or changing the original files.

1. Run `Frost.bat` once to create and open `FROST_INPUT`.
2. Copy normalized images into it, then run `Frost.bat` again.
3. Collect 512 × 512 WebP previews from `FROST_OUTPUT`.

You can also drag an image or folder onto `Frost.bat` or run from PowerShell:

    py -3.13 ENGINE/frost.py OUTPUT --strength 0.012 --size 512

The effect combines gentle optical blur and a neutral white veil. The strength can be adjusted between 0.004 and 0.018. Choose `--overwrite` only to regenerate existing preview copies. Input files are never modified. For customer-facing product listings and checkout, retain clear, accurate product names and images; review previews for legibility.

The FROST mode is a local, CPU-only batch process, uses the existing Pillow dependency, and never uploads anything.

To run its tests:

    py -3.13 -m unittest discover -s tests

## Default Configuration

- Model: BiRefNet General Lite
- Resolution: 1000 x 1000
- Product fill: 80%
- Format: Transparent WebP
- Quality: 95%

## Roadmap

- Multiple processing modes
- Graphical interface
- Configurable normalization
- Normalize-only mode
- Single-instance protection
- Live GPU statistics
- Cross-platform support

## Version

v1.1.0
