import logging
from fastapi import APIRouter, HTTPException, Query
from typing import Optional

from models.schemas import VaultRecord, ArchiveListResponse
from database import get_all_vaults, get_vault, delete_vault

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["archive"])


@router.get("/archive", response_model=ArchiveListResponse)
async def list_archive(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    platform: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
):
    """
    List all vaulted items with pagination and filtering.
    
    Supports filtering by platform, status, and text search.
    """
    records, total = await get_all_vaults(
        limit=limit,
        offset=offset,
        platform=platform,
        status=status,
        search=search,
    )

    return ArchiveListResponse(
        records=[VaultRecord(**r) for r in records],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/archive/{vault_id}", response_model=VaultRecord)
async def get_archive_item(vault_id: str):
    """Get full details of a single vault record."""
    vault = await get_vault(vault_id)
    if not vault:
        raise HTTPException(status_code=404, detail="Vault record not found")
    return VaultRecord(**vault)


@router.delete("/archive/{vault_id}")
async def delete_archive_item(vault_id: str):
    """
    Remove a vault record from the local index.
    
    Note: The content on IPFS remains — this only removes 
    the record from your local database.
    """
    success = await delete_vault(vault_id)
    if not success:
        raise HTTPException(status_code=404, detail="Vault record not found")
    return {
        "message": f"Vault record {vault_id} removed from local index. "
                   "Note: IPFS content remains on the network."
    }
