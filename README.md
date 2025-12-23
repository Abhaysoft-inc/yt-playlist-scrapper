# YouTube Video Downloader

A Python GUI application to download YouTube videos with quality selection and automatic retry functionality.

## Features

- **User-friendly GUI** - Simple and intuitive interface built with Tkinter
- **Quality Selection** - Choose from multiple quality options:
  - Best Quality (highest available)
  - 1080p, 720p, 480p, 360p
  - Audio Only (MP3)
- **Automatic Retry** - Configurable retry attempts (1-10) for failed downloads
- **Progress Tracking** - Real-time progress bar with download speed and ETA
- **Download Log** - Detailed logging of all download activities
- **Custom Save Location** - Choose where to save your downloads

## Installation

1. Install Python (3.7 or higher)

2. Install required dependencies:
```bash
pip install -r requirements.txt
```

## Usage

1. Run the application:
```bash
python youtube_downloader.py
```

2. Enter the YouTube video URL

3. Select your preferred quality

4. Choose the download location (optional)

5. Set the maximum retry attempts (default: 3)

6. Click "Download" and wait for completion

## Requirements

- Python 3.7+
- yt-dlp
- tkinter (usually comes with Python)

## Troubleshooting

If you encounter issues:
- Make sure you have the latest version of yt-dlp: `pip install --upgrade yt-dlp`
- Check your internet connection
- Verify the YouTube URL is valid
- The application will automatically retry failed downloads

## Notes

- Downloads are saved to your Downloads folder by default
- For audio downloads, FFmpeg is required (yt-dlp will use it automatically if installed)
- The application uses yt-dlp which is actively maintained and handles YouTube's changes
