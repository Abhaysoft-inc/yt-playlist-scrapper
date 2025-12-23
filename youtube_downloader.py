import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import yt_dlp
import threading
import os
from pathlib import Path


class YouTubeDownloader:
    def __init__(self, root):
        self.root = root
        self.root.title("YouTube Video Downloader")
        self.root.geometry("900x750")
        self.root.resizable(True, True)
        
        self.download_path = str(Path.home() / "Downloads")
        self.is_downloading = False
        self.max_retries = 3
        self.playlist_videos = []
        self.is_playlist = False
        
        self.setup_ui()
        
    def setup_ui(self):
        # Main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
        # URL input
        ttk.Label(main_frame, text="Video/Playlist URL:").grid(row=0, column=0, sticky=tk.W, pady=5)
        url_frame = ttk.Frame(main_frame)
        url_frame.grid(row=0, column=1, columnspan=2, sticky=(tk.W, tk.E), pady=5, padx=5)
        
        self.url_entry = ttk.Entry(url_frame, width=50)
        self.url_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        self.fetch_playlist_btn = ttk.Button(url_frame, text="Fetch Playlist", command=self.fetch_playlist)
        self.fetch_playlist_btn.pack(side=tk.LEFT, padx=5)
        
        # Quality selection
        ttk.Label(main_frame, text="Quality:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.quality_var = tk.StringVar(value="best")
        quality_frame = ttk.Frame(main_frame)
        quality_frame.grid(row=1, column=1, sticky=tk.W, pady=5, padx=5)
        
        qualities = [
            ("Best Quality", "best"),
            ("1080p", "1080"),
            ("720p", "720"),
            ("480p", "480"),
            ("360p", "360"),
            ("Audio Only (MP3)", "audio")
        ]
        
        for text, value in qualities:
            ttk.Radiobutton(quality_frame, text=text, variable=self.quality_var, 
                          value=value).pack(side=tk.LEFT, padx=5)
        
        # Download path
        ttk.Label(main_frame, text="Save to:").grid(row=2, column=0, sticky=tk.W, pady=5)
        path_frame = ttk.Frame(main_frame)
        path_frame.grid(row=2, column=1, columnspan=2, sticky=(tk.W, tk.E), pady=5, padx=5)
        
        self.path_entry = ttk.Entry(path_frame, width=40)
        self.path_entry.insert(0, self.download_path)
        self.path_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        ttk.Button(path_frame, text="Browse", command=self.browse_folder).pack(side=tk.LEFT, padx=5)
        
        # Retry settings
        ttk.Label(main_frame, text="Max Retries:").grid(row=3, column=0, sticky=tk.W, pady=5)
        self.retry_var = tk.IntVar(value=3)
        retry_spinbox = ttk.Spinbox(main_frame, from_=1, to=10, textvariable=self.retry_var, width=10)
        retry_spinbox.grid(row=3, column=1, sticky=tk.W, pady=5, padx=5)
        
        # Playlist section
        self.playlist_frame = ttk.LabelFrame(main_frame, text="Playlist Videos (Select to Download)", padding="5")
        self.playlist_frame.grid(row=4, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=10, padx=5)
        self.playlist_frame.grid_remove()  # Hide initially
        
        # Playlist controls
        playlist_controls = ttk.Frame(self.playlist_frame)
        playlist_controls.pack(fill=tk.X, pady=5)
        
        ttk.Button(playlist_controls, text="Select All", command=self.select_all_videos).pack(side=tk.LEFT, padx=5)
        ttk.Button(playlist_controls, text="Deselect All", command=self.deselect_all_videos).pack(side=tk.LEFT, padx=5)
        self.playlist_count_label = ttk.Label(playlist_controls, text="")
        self.playlist_count_label.pack(side=tk.LEFT, padx=10)
        
        # Playlist tree view with scrollbar
        tree_frame = ttk.Frame(self.playlist_frame)
        tree_frame.pack(fill=tk.BOTH, expand=True)
        
        tree_scroll = ttk.Scrollbar(tree_frame)
        tree_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.playlist_tree = ttk.Treeview(tree_frame, columns=('Title', 'Duration'), 
                                         show='tree headings', height=8,
                                         yscrollcommand=tree_scroll.set)
        tree_scroll.config(command=self.playlist_tree.yview)
        
        self.playlist_tree.heading('#0', text='Select')
        self.playlist_tree.heading('Title', text='Video Title')
        self.playlist_tree.heading('Duration', text='Duration')
        
        self.playlist_tree.column('#0', width=50, stretch=False)
        self.playlist_tree.column('Title', width=500)
        self.playlist_tree.column('Duration', width=80, stretch=False)
        
        self.playlist_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # Bind click event to toggle checkboxes
        self.playlist_tree.bind('<Button-1>', self.on_tree_click)
        
        main_frame.rowconfigure(4, weight=1)
        
        # Progress bar
        ttk.Label(main_frame, text="Progress:").grid(row=5, column=0, sticky=tk.W, pady=5)
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(main_frame, variable=self.progress_var, 
                                           maximum=100, length=400)
        self.progress_bar.grid(row=5, column=1, columnspan=2, sticky=(tk.W, tk.E), pady=5, padx=5)
        
        # Status label
        self.status_label = ttk.Label(main_frame, text="Ready", foreground="blue")
        self.status_label.grid(row=6, column=0, columnspan=3, pady=5)
        
        # Log area
        ttk.Label(main_frame, text="Download Log:").grid(row=7, column=0, sticky=tk.W, pady=5)
        self.log_text = scrolledtext.ScrolledText(main_frame, height=10, width=70, wrap=tk.WORD)
        self.log_text.grid(row=8, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5, padx=5)
        
        # Configure row weight for log area
        main_frame.rowconfigure(8, weight=1)
        
        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=9, column=0, columnspan=3, pady=10)
        
        self.download_btn = ttk.Button(button_frame, text="Download", command=self.start_download)
        self.download_btn.pack(side=tk.LEFT, padx=5)
        
        ttk.Button(button_frame, text="Clear Log", command=self.clear_log).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Exit", command=self.root.quit).pack(side=tk.LEFT, padx=5)
        
    def browse_folder(self):
        folder = filedialog.askdirectory(initialdir=self.download_path)
        if folder:
            self.download_path = folder
            self.path_entry.delete(0, tk.END)
            self.path_entry.insert(0, folder)
    
    def log_message(self, message):
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.root.update_idletasks()
    
    def clear_log(self):
        self.log_text.delete(1.0, tk.END)
    
    def update_status(self, message, color="blue"):
        self.status_label.config(text=message, foreground=color)
        self.root.update_idletasks()
    
    def on_tree_click(self, event):
        """Toggle checkbox on tree item click"""
        item = self.playlist_tree.identify('item', event.x, event.y)
        if item:
            current_tags = self.playlist_tree.item(item, 'tags')
            if 'checked' in current_tags:
                self.playlist_tree.item(item, tags=('unchecked',), text='☐')
            else:
                self.playlist_tree.item(item, tags=('checked',), text='☑')
            self.update_playlist_count()
    
    def select_all_videos(self):
        """Select all videos in playlist"""
        for item in self.playlist_tree.get_children():
            self.playlist_tree.item(item, tags=('checked',), text='☑')
        self.update_playlist_count()
    
    def deselect_all_videos(self):
        """Deselect all videos in playlist"""
        for item in self.playlist_tree.get_children():
            self.playlist_tree.item(item, tags=('unchecked',), text='☐')
        self.update_playlist_count()
    
    def update_playlist_count(self):
        """Update the count of selected videos"""
        selected = sum(1 for item in self.playlist_tree.get_children() 
                      if 'checked' in self.playlist_tree.item(item, 'tags'))
        total = len(self.playlist_tree.get_children())
        self.playlist_count_label.config(text=f"Selected: {selected}/{total}")
    
    def fetch_playlist(self):
        """Fetch playlist videos"""
        url = self.url_entry.get().strip()
        if not url:
            messagebox.showwarning("No URL", "Please enter a YouTube playlist URL!")
            return
        
        self.fetch_playlist_btn.config(state='disabled')
        self.update_status("Fetching playlist...", "orange")
        
        thread = threading.Thread(target=self.fetch_playlist_thread, args=(url,), daemon=True)
        thread.start()
    
    def fetch_playlist_thread(self, url):
        """Fetch playlist information in background thread"""
        try:
            self.log_message("Fetching playlist information...")
            
            ydl_opts = {
                'extract_flat': True,
                'quiet': True,
                'no_warnings': True,
            }
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
                
                if 'entries' in info:
                    # It's a playlist
                    self.playlist_videos = []
                    self.playlist_tree.delete(*self.playlist_tree.get_children())
                    
                    for entry in info['entries']:
                        if entry:
                            video_info = {
                                'url': entry.get('url') or f"https://www.youtube.com/watch?v={entry.get('id')}",
                                'title': entry.get('title', 'Unknown Title'),
                                'duration': entry.get('duration', 0),
                                'id': entry.get('id', '')
                            }
                            self.playlist_videos.append(video_info)
                            
                            duration_str = self.format_duration(video_info['duration'])
                            item = self.playlist_tree.insert('', 'end', text='☑', 
                                                            values=(video_info['title'], duration_str),
                                                            tags=('checked',))
                    
                    self.is_playlist = True
                    self.playlist_frame.grid()
                    self.update_playlist_count()
                    self.log_message(f"Found {len(self.playlist_videos)} videos in playlist")
                    self.update_status(f"Playlist loaded: {len(self.playlist_videos)} videos", "green")
                else:
                    # Single video
                    self.is_playlist = False
                    self.playlist_frame.grid_remove()
                    self.log_message("This is a single video URL")
                    self.update_status("Single video detected", "blue")
                    
        except Exception as e:
            self.log_message(f"Error fetching playlist: {str(e)}")
            self.update_status("Failed to fetch playlist", "red")
            messagebox.showerror("Error", f"Failed to fetch playlist:\n{str(e)}")
        finally:
            self.fetch_playlist_btn.config(state='normal')
    
    def format_duration(self, seconds):
        """Format duration in seconds to readable format"""
        if not seconds:
            return "N/A"
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        secs = seconds % 60
        if hours > 0:
            return f"{hours}:{minutes:02d}:{secs:02d}"
        return f"{minutes}:{secs:02d}"
    
    def progress_hook(self, d):
        if d['status'] == 'downloading':
            try:
                total = d.get('total_bytes') or d.get('total_bytes_estimate', 0)
                downloaded = d.get('downloaded_bytes', 0)
                
                if total > 0:
                    percentage = (downloaded / total) * 100
                    self.progress_var.set(percentage)
                    
                    speed = d.get('speed', 0)
                    speed_str = f"{speed / 1024 / 1024:.2f} MB/s" if speed else "N/A"
                    eta = d.get('eta', 0)
                    
                    status = f"Downloading: {percentage:.1f}% | Speed: {speed_str} | ETA: {eta}s"
                    self.update_status(status, "green")
            except Exception as e:
                pass
                
        elif d['status'] == 'finished':
            self.progress_var.set(100)
            self.update_status("Download completed! Processing...", "green")
    
    def download_video(self, url, quality, attempt=1, video_num=None, total_videos=None):
        try:
            if video_num is None:
                self.log_message(f"Attempt {attempt}/{self.max_retries}: Starting download...")
            else:
                self.log_message(f"Attempt {attempt}/{self.max_retries}")
            self.log_message(f"URL: {url}")
            self.log_message(f"Quality: {quality}")
            
            # Configure yt-dlp options
            ydl_opts = {
                'outtmpl': os.path.join(self.download_path, '%(title)s.%(ext)s'),
                'progress_hooks': [self.progress_hook],
                'retries': 10,
                'fragment_retries': 10,
                'nocheckcertificate': True,
            }
            
            # Set format based on quality selection
            if quality == "audio":
                ydl_opts['format'] = 'bestaudio/best'
                ydl_opts['postprocessors'] = [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }]
            elif quality == "best":
                ydl_opts['format'] = 'bestvideo+bestaudio/best'
            else:
                ydl_opts['format'] = f'bestvideo[height<={quality}]+bestaudio/best[height<={quality}]'
            
            # Download the video
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                title = info.get('title', 'Unknown')
                self.log_message(f"Successfully downloaded: {title}")
                
            self.update_status("Download completed successfully!", "green")
            self.progress_var.set(100)
            if video_num is None:
                messagebox.showinfo("Success", f"Video downloaded successfully!\n\nSaved to: {self.download_path}")
            return True
            
        except Exception as e:
            error_msg = str(e)
            self.log_message(f"Error on attempt {attempt}: {error_msg}")
            
            if attempt < self.max_retries:
                self.log_message(f"Retrying... ({attempt + 1}/{self.max_retries})")
                self.update_status(f"Retrying... ({attempt + 1}/{self.max_retries})", "orange")
                return self.download_video(url, quality, attempt + 1, video_num, total_videos)
            else:
                self.update_status("Download failed after all retries", "red")
                self.log_message(f"Download failed after {self.max_retries} attempts")
                if video_num is None:
                    messagebox.showerror("Download Failed", 
                                       f"Failed to download video after {self.max_retries} attempts.\n\nError: {error_msg}")
                return False
    
    def start_download(self):
        if self.is_downloading:
            messagebox.showwarning("Download in Progress", "A download is already in progress!")
            return
        
        url = self.url_entry.get().strip()
        if not url:
            messagebox.showwarning("No URL", "Please enter a YouTube URL!")
            return
        
        quality = self.quality_var.get()
        self.max_retries = self.retry_var.get()
        self.download_path = self.path_entry.get()
        
        # Create download directory if it doesn't exist
        os.makedirs(self.download_path, exist_ok=True)
        
        # Check if we're downloading from playlist
        if self.is_playlist and self.playlist_videos:
            # Get selected videos
            selected_videos = []
            for item in self.playlist_tree.get_children():
                if 'checked' in self.playlist_tree.item(item, 'tags'):
                    index = self.playlist_tree.index(item)
                    selected_videos.append(self.playlist_videos[index])
            
            if not selected_videos:
                messagebox.showwarning("No Selection", "Please select at least one video to download!")
                return
            
            # Start playlist download
            self.is_downloading = True
            self.download_btn.config(state='disabled')
            self.fetch_playlist_btn.config(state='disabled')
            self.progress_var.set(0)
            
            thread = threading.Thread(target=self.download_playlist_thread, 
                                    args=(selected_videos, quality), daemon=True)
            thread.start()
        else:
            # Single video download
            self.is_downloading = True
            self.download_btn.config(state='disabled')
            self.progress_var.set(0)
            
            thread = threading.Thread(target=self.download_thread, args=(url, quality), daemon=True)
            thread.start()
    
    def download_thread(self, url, quality):
        try:
            self.download_video(url, quality)
        finally:
            self.is_downloading = False
            self.download_btn.config(state='normal')
    
    def download_playlist_thread(self, videos, quality):
        """Download multiple videos from playlist"""
        try:
            total_videos = len(videos)
            successful = 0
            failed = 0
            
            self.log_message(f"Starting download of {total_videos} videos...")
            
            for index, video_info in enumerate(videos, 1):
                self.log_message(f"\n{'='*60}")
                self.log_message(f"Downloading video {index}/{total_videos}")
                self.log_message(f"Title: {video_info['title']}")
                
                self.update_status(f"Downloading {index}/{total_videos}: {video_info['title'][:50]}...", "green")
                
                if self.download_video(video_info['url'], quality, attempt=1, video_num=index, total_videos=total_videos):
                    successful += 1
                else:
                    failed += 1
                
                # Update overall progress
                overall_progress = (index / total_videos) * 100
                self.progress_var.set(overall_progress)
            
            self.log_message(f"\n{'='*60}")
            self.log_message(f"Playlist download completed!")
            self.log_message(f"Successful: {successful}, Failed: {failed}")
            
            if failed == 0:
                self.update_status(f"All {successful} videos downloaded successfully!", "green")
                messagebox.showinfo("Success", 
                                  f"Successfully downloaded {successful} videos!\n\nSaved to: {self.download_path}")
            else:
                self.update_status(f"Completed: {successful} succeeded, {failed} failed", "orange")
                messagebox.showwarning("Partially Complete", 
                                     f"Downloaded {successful} videos successfully.\n{failed} videos failed.\n\nCheck the log for details.")
        finally:
            self.is_downloading = False
            self.download_btn.config(state='normal')
            self.fetch_playlist_btn.config(state='normal')


def main():
    root = tk.Tk()
    app = YouTubeDownloader(root)
    root.mainloop()


if __name__ == "__main__":
    main()
