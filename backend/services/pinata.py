import os
import json
import requests
import logging
from pathlib import Path
from config import PINATA_JWT, PINATA_UPLOAD_URL, PINATA_GATEWAY

logger = logging.getLogger(__name__)


class PinataService:
    """Upload and pin files to IPFS via Pinata API."""

    def __init__(self):
        self.jwt = PINATA_JWT
        self.upload_url = PINATA_UPLOAD_URL
        self.gateway = PINATA_GATEWAY

    @property
    def headers(self):
        return {
            "Authorization": f"Bearer {self.jwt}"
        }

    def is_configured(self) -> bool:
        """Check if Pinata is configured with a valid JWT."""
        return bool(self.jwt) and self.jwt != "your_pinata_jwt_token_here"

    def upload_file(self, file_path: str, name: str = None) -> dict:
        """
        Upload a single file to IPFS via Pinata.
        
        Args:
            file_path: Path to the file to upload
            name: Optional display name for the file on Pinata
            
        Returns:
            dict with 'cid' and 'url' keys
        """
        if not self.is_configured():
            raise Exception(
                "Pinata is not configured. Please set PINATA_JWT in your .env file. "
                "Sign up at https://www.pinata.cloud/ to get a free API key."
            )

        if not os.path.exists(file_path):
            raise Exception(f"File not found: {file_path}")

        file_name = name or os.path.basename(file_path)

        try:
            with open(file_path, "rb") as f:
                files = {
                    "file": (file_name, f)
                }
                data = {
                    "name": file_name
                }

                logger.info(f"Uploading to Pinata: {file_name} ({os.path.getsize(file_path)} bytes)")

                response = requests.post(
                    self.upload_url,
                    headers=self.headers,
                    files=files,
                    data=data,
                    timeout=300  # 5 min timeout for large videos
                )

            if response.status_code == 200:
                result = response.json()
                # Pinata v3 response format
                file_data = result.get("data", {})
                cid = file_data.get("cid", "")

                if not cid:
                    raise Exception(f"No CID in Pinata response: {result}")

                ipfs_url = f"https://{self.gateway}/files/{cid}"

                logger.info(f"Uploaded to IPFS! CID: {cid}")

                return {
                    "cid": cid,
                    "url": ipfs_url,
                    "pinata_id": file_data.get("id", ""),
                    "size": file_data.get("size", 0),
                }
            else:
                error_detail = response.text
                raise Exception(
                    f"Pinata upload failed (HTTP {response.status_code}): {error_detail}"
                )

        except requests.exceptions.Timeout:
            raise Exception("Pinata upload timed out. The file may be too large for your connection.")
        except requests.exceptions.ConnectionError:
            raise Exception("Cannot connect to Pinata. Check your internet connection.")
        except Exception as e:
            if "Pinata" in str(e) or "configured" in str(e):
                raise
            raise Exception(f"Error uploading to Pinata: {str(e)}")

    def upload_vault_bundle(self, video_path: str, metadata: dict, vault_id: str) -> dict:
        """
        Upload a video + metadata JSON as a vault bundle.
        
        Uploads the video file and a metadata.json to Pinata, 
        returning CIDs for both.
        
        Args:
            video_path: Path to the video file
            metadata: Dict of vault metadata
            vault_id: Vault ID for naming
            
        Returns:
            dict with 'video_cid', 'video_url', 'metadata_cid', 'metadata_url'
        """
        # Upload the video
        video_result = self.upload_file(
            video_path,
            name=f"vault_{vault_id}_video{Path(video_path).suffix}"
        )

        # Create metadata JSON file
        metadata_path = str(Path(video_path).parent / "metadata.json")
        metadata['ipfs_video_cid'] = video_result['cid']
        metadata['ipfs_video_url'] = video_result['url']

        with open(metadata_path, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2, ensure_ascii=False)

        # Upload the metadata
        metadata_result = self.upload_file(
            metadata_path,
            name=f"vault_{vault_id}_metadata.json"
        )

        return {
            "video_cid": video_result['cid'],
            "video_url": video_result['url'],
            "metadata_cid": metadata_result['cid'],
            "metadata_url": metadata_result['url'],
        }

    def get_file_url(self, cid: str) -> str:
        """Get the gateway URL for a CID."""
        return f"https://{self.gateway}/files/{cid}"
