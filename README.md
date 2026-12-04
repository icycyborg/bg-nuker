██████╗  ██████╗ ███╗   ██╗██╗   ██╗██╗  ██╗███████╗██████╗
██╔══██╗██╔════╝ ████╗  ██║██║   ██║██║ ██╔╝██╔════╝██╔══██╗
██████╔╝██║  ███╗██╔██╗ ██║██║   ██║█████╔╝ █████╗  ██████╔╝
██╔══██╗██║   ██║██║╚██╗██║██║   ██║██╔═██╗ ██╔══╝  ██╔══██╗
██████╔╝╚██████╔╝██║ ╚████║╚██████╔╝██║  ██╗███████╗██║  ██║
╚═════╝  ╚═════╝ ╚═╝  ╚═══╝ ╚═════╝ ╚═╝  ╚═╝╚══════╝╚═╝  ╚═╝

              D R O P .  N U K E .  N O R M A L I Z E .

             [ CUDA ACCELERATED ]    [ VERSION 1.1.0 ]

A local, GPU-accelerated AI background removal and
product image normalization utility for Windows.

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
