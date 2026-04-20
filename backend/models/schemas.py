from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum


class Platform(str, Enum):
    TWITTER = "twitter"
    TELEGRAM = "telegram"
    UNKNOWN = "unknown"


class VaultStatus(str, Enum):
    PENDING = "pending"
    DOWNLOADING = "downloading"
    SCRAPING = "scraping_metadata"
    HASHING = "hashing"
    UPLOADING = "uploading_to_ipfs"
    COMPLETED = "completed"
    FAILED = "failed"


class VaultRequest(BaseModel):
    """Request to vault a video."""
    url: str = Field(..., description="URL of the video to vault")
    scrape_metadata: bool = Field(
        default=True,
        description="Whether to scrape metadata (screenshot + comments)"
    )


class VaultResponse(BaseModel):
    """Response after initiating a vault."""
    id: str
    url: str
    platform: str
    status: str
    message: str


class VaultRecord(BaseModel):
    """Full vault record."""
    id: str
    url: str
    platform: str
    status: str
    title: Optional[str] = None
    uploader: Optional[str] = None
    upload_date: Optional[str] = None
    file_path: Optional[str] = None
    file_size: Optional[int] = None
    sha256_hash: Optional[str] = None
    ipfs_cid: Optional[str] = None
    ipfs_url: Optional[str] = None
    metadata_cid: Optional[str] = None
    screenshot_path: Optional[str] = None
    comments: Optional[str] = None
    error_message: Optional[str] = None
    created_at: str
    completed_at: Optional[str] = None
    updated_at: str


class VerifyResponse(BaseModel):
    """Response from verification check."""
    id: str
    original_hash: str
    current_hash: Optional[str] = None
    is_verified: bool
    message: str


class ArchiveListResponse(BaseModel):
    """Paginated list of vault records."""
    records: list[VaultRecord]
    total: int
    limit: int
    offset: int
