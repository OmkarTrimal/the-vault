import yt_dlp
import re
import os
import logging
import requests
from pathlib import Path
from config import DOWNLOAD_DIR

logger = logging.getLogger(__name__)


def detect_platform(url: str) -> str:
    """Detect the platform from a URL."""
    url_lower = url.lower()
    if any(domain in url_lower for domain in ["twitter.com", "x.com", "fxtwitter.com", "vxtwitter.com"]):
        return "twitter"
    elif any(domain in url_lower for domain in ["t.me", "telegram.org", "telegram.me"]):
        return "telegram"
    else:
        return "unknown"


def sanitize_filename(name: str) -> str:
    """Remove unsafe characters from filename."""
    name = re.sub(r'[<>:"/\\|?*]', '_', name)
    name = re.sub(r'\s+', '_', name)
    name = name[:200]  # Limit length
    return name


class VideoDownloader:
    """Downloads videos from X/Twitter and Telegram using yt-dlp."""

    def __init__(self, download_dir: Path = DOWNLOAD_DIR):
        self.download_dir = download_dir
        self.download_dir.mkdir(parents=True, exist_ok=True)

    def download(self, url: str, vault_id: str) -> dict:
        """
        Download a video from URL.
        
        Returns dict with:
            - file_path: path to downloaded file
            - title: video title
            - uploader: uploader name
            - upload_date: date of upload
            - platform: detected platform
        """
        platform = detect_platform(url)
        output_dir = self.download_dir / vault_id
        output_dir.mkdir(parents=True, exist_ok=True)

        # yt-dlp options
        ydl_opts = {
            'format': 'best[ext=mp4]/best',
            'outtmpl': str(output_dir / '%(title).100s_%(id)s.%(ext)s'),
            'noplaylist': True,
            'no_warnings': False,
            'quiet': False,
            'extract_flat': False,
            'socket_timeout': 30,
            'retries': 3,
            'fragment_retries': 3,
        }

        result = {
            'file_path': None,
            'title': None,
            'uploader': None,
            'upload_date': None,
            'platform': platform,
            'file_size': 0,
        }

        # Twitter API Fast Path (vxtwitter)
        if platform == "twitter":
            match = re.search(r'(?:twitter\.com|x\.com|fxtwitter\.com|vxtwitter\.com)/(?:#!/)?([^/]+)/status/(\d+)', url)
            if match:
                username, status_id = match.groups()
                api_url = f"https://api.vxtwitter.com/{username}/status/{status_id}"
                try:
                    logger.info(f"Trying vxtwitter fast-path: {api_url}")
                    r = requests.get(api_url, timeout=10)
                    if r.status_code == 200:
                        data = r.json()
                        media = data.get("media_extended", [])
                        video_url = next((m.get("url") for m in media if m.get("type") == "video"), None)
                        
                        if video_url:
                            logger.info(f"Downloading MP4 directly from vxtwitter: {video_url}")
                            file_name = sanitize_filename(f"{data.get('user_screen_name', 'twitter')}_{status_id}") + ".mp4"
                            file_path = str(output_dir / file_name)
                            
                            with requests.get(video_url, stream=True, timeout=60) as vr:
                                vr.raise_for_status()
                                with open(file_path, 'wb') as f:
                                    for chunk in vr.iter_content(chunk_size=8192):
                                        f.write(chunk)
                                        
                            result['file_path'] = file_path
                            result['file_size'] = os.path.getsize(file_path)
                            result['title'] = data.get('text', 'Twitter Video').replace('\n', ' ')[:100]
                            result['uploader'] = data.get('user_name', 'Unknown')
                            result['upload_date'] = data.get('date_epoch', '') # Alternatively can use data['date']
                            return result
                except Exception as e:
                    logger.warning(f"Fast vxtwitter download failed, falling back to yt-dlp: {e}")

        # Twitter/X specific options
        if platform == "twitter":
            ydl_opts.update({
                'format': 'best',
            })

        # Telegram specific options
        elif platform == "telegram":
            ydl_opts.update({
                'format': 'best',
            })

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                # Extract info first
                logger.info(f"Extracting info from: {url}")
                info = ydl.extract_info(url, download=True)

                if info is None:
                    raise Exception("Failed to extract video info. The video may be deleted or unavailable.")

                # Get the downloaded file path
                if 'requested_downloads' in info and info['requested_downloads']:
                    file_path = info['requested_downloads'][0]['filepath']
                else:
                    # Fallback: find the file in the output directory
                    file_path = self._find_downloaded_file(output_dir)

                if file_path and os.path.exists(file_path):
                    result['file_path'] = file_path
                    result['file_size'] = os.path.getsize(file_path)
                else:
                    raise Exception("Download completed but file not found on disk.")

                result['title'] = info.get('title', 'Untitled')
                result['uploader'] = info.get('uploader') or info.get('uploader_id') or 'Unknown'
                result['upload_date'] = info.get('upload_date', '')

                logger.info(f"Downloaded: {result['title']} ({result['file_size']} bytes)")

        except yt_dlp.utils.DownloadError as e:
            error_msg = str(e)
            if "404" in error_msg or "not found" in error_msg.lower():
                raise Exception(f"Video not found — it may have been deleted. Original error: {error_msg}")
            elif "private" in error_msg.lower() or "login" in error_msg.lower():
                raise Exception(f"Video is private or requires login. Original error: {error_msg}")
            else:
                raise Exception(f"Download failed: {error_msg}")
        except Exception as e:
            if "Failed to extract" in str(e) or "Download completed" in str(e):
                raise
            raise Exception(f"Unexpected error during download: {str(e)}")

        return result

    def _find_downloaded_file(self, directory: Path) -> str | None:
        """Find the most recently created file in a directory."""
        files = list(directory.glob("*.*"))
        if not files:
            return None
        # Sort by modification time, newest first
        files.sort(key=lambda f: f.stat().st_mtime, reverse=True)
        return str(files[0])
