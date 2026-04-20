import uuid
import asyncio
import logging
from datetime import datetime, timezone
from fastapi import APIRouter, BackgroundTasks, HTTPException

from models.schemas import VaultRequest, VaultResponse, VaultStatus
from database import insert_vault, update_vault, get_vault
from services.downloader import VideoDownloader, detect_platform
from services.hasher import compute_sha256
from services.pinata import PinataService
from services.scraper import MetadataScraper

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["vault"])

# Shared service instances
downloader = VideoDownloader()
pinata = PinataService()
scraper = MetadataScraper()


@router.post("/vault", response_model=VaultResponse)
async def create_vault(request: VaultRequest, background_tasks: BackgroundTasks):
    """
    Initiate vaulting of a video from a social media URL.
    
    The vaulting process runs in the background:
    1. Download the video
    2. Scrape metadata (screenshot + comments)
    3. Compute SHA-256 hash
    4. Upload to IPFS via Pinata
    """
    vault_id = str(uuid.uuid4())[:8]
    platform = detect_platform(request.url)
    now = datetime.now(timezone.utc).isoformat()

    # Create vault record
    vault_data = {
        "id": vault_id,
        "url": request.url,
        "platform": platform,
        "status": VaultStatus.PENDING.value,
        "created_at": now,
        "updated_at": now,
    }

    await insert_vault(vault_data)

    # Run vaulting in background
    background_tasks.add_task(
        process_vault,
        vault_id=vault_id,
        url=request.url,
        platform=platform,
        scrape_metadata=request.scrape_metadata,
    )

    return VaultResponse(
        id=vault_id,
        url=request.url,
        platform=platform,
        status=VaultStatus.PENDING.value,
        message=f"Vault initiated! ID: {vault_id}. The video is being downloaded and preserved."
    )


@router.get("/vault/{vault_id}/status")
async def get_vault_status(vault_id: str):
    """Get the current status of a vault operation."""
    vault = await get_vault(vault_id)
    if not vault:
        raise HTTPException(status_code=404, detail="Vault not found")
    return vault


async def process_vault(vault_id: str, url: str, platform: str, scrape_metadata: bool):
    """
    Background task that processes the full vault pipeline.
    
    Steps:
    1. DOWNLOADING — Download video via yt-dlp
    2. SCRAPING — Screenshot + comments (optional)
    3. HASHING — SHA-256 file hash
    4. UPLOADING — Push to IPFS via Pinata
    5. COMPLETED — Done!
    """
    now = lambda: datetime.now(timezone.utc).isoformat()

    try:
        # Step 1: Download
        await update_vault(vault_id, {
            "status": VaultStatus.DOWNLOADING.value,
            "updated_at": now(),
        })

        logger.info(f"[{vault_id}] Downloading from: {url}")

        # Run download in executor (yt-dlp is synchronous)
        loop = asyncio.get_event_loop()
        download_result = await loop.run_in_executor(
            None, downloader.download, url, vault_id
        )

        file_path = download_result['file_path']

        await update_vault(vault_id, {
            "title": download_result.get('title', 'Untitled'),
            "uploader": download_result.get('uploader', 'Unknown'),
            "upload_date": download_result.get('upload_date', ''),
            "file_path": file_path,
            "file_size": download_result.get('file_size', 0),
            "updated_at": now(),
        })

        logger.info(f"[{vault_id}] Downloaded: {file_path}")

        # Step 2: Scrape metadata (optional, non-blocking)
        scrape_result = None
        if scrape_metadata:
            try:
                await update_vault(vault_id, {
                    "status": VaultStatus.SCRAPING.value,
                    "updated_at": now(),
                })

                from pathlib import Path
                scrape_dir = str(Path(file_path).parent)
                scrape_result = await scraper.scrape_post(url, scrape_dir)

                if scrape_result.get("screenshot"):
                    await update_vault(vault_id, {
                        "screenshot_path": scrape_result["screenshot"],
                        "comments": str(scrape_result.get("comments", [])),
                        "updated_at": now(),
                    })

                logger.info(f"[{vault_id}] Metadata scraped successfully")

            except Exception as e:
                logger.warning(f"[{vault_id}] Metadata scraping failed (non-fatal): {e}")

        # Step 3: Hash
        await update_vault(vault_id, {
            "status": VaultStatus.HASHING.value,
            "updated_at": now(),
        })

        sha256_hash = await loop.run_in_executor(
            None, compute_sha256, file_path
        )

        await update_vault(vault_id, {
            "sha256_hash": sha256_hash,
            "updated_at": now(),
        })

        logger.info(f"[{vault_id}] SHA-256: {sha256_hash}")

        # Step 4: Upload to IPFS
        await update_vault(vault_id, {
            "status": VaultStatus.UPLOADING.value,
            "updated_at": now(),
        })

        if pinata.is_configured():
            # Build metadata for IPFS bundle
            vault_metadata = {
                "vault_id": vault_id,
                "original_url": url,
                "platform": platform,
                "title": download_result.get('title', 'Untitled'),
                "uploader": download_result.get('uploader', 'Unknown'),
                "upload_date": download_result.get('upload_date', ''),
                "sha256_hash": sha256_hash,
                "vault_timestamp": now(),
            }

            if scrape_result:
                vault_metadata["scrape_data"] = {
                    "post_text": scrape_result.get("post_text"),
                    "post_author": scrape_result.get("post_author"),
                    "comments": scrape_result.get("comments", []),
                    "scrape_timestamp": scrape_result.get("scrape_timestamp"),
                }

            ipfs_result = await loop.run_in_executor(
                None, pinata.upload_vault_bundle, file_path, vault_metadata, vault_id
            )

            await update_vault(vault_id, {
                "ipfs_cid": ipfs_result['video_cid'],
                "ipfs_url": ipfs_result['video_url'],
                "metadata_cid": ipfs_result['metadata_cid'],
                "updated_at": now(),
            })

            logger.info(f"[{vault_id}] IPFS CID: {ipfs_result['video_cid']}")
        else:
            logger.warning(f"[{vault_id}] Pinata not configured — skipping IPFS upload. "
                          "Video saved locally only.")

        # Step 5: Complete!
        await update_vault(vault_id, {
            "status": VaultStatus.COMPLETED.value,
            "completed_at": now(),
            "updated_at": now(),
        })

        logger.info(f"[{vault_id}] ✅ Vault complete!")

    except Exception as e:
        logger.error(f"[{vault_id}] ❌ Vault failed: {str(e)}")
        await update_vault(vault_id, {
            "status": VaultStatus.FAILED.value,
            "error_message": str(e),
            "updated_at": now(),
        })
