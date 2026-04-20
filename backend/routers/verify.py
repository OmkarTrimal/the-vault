import asyncio
import logging
from fastapi import APIRouter, HTTPException

from models.schemas import VerifyResponse
from database import get_vault
from services.hasher import compute_sha256

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["verify"])


@router.get("/verify/{vault_id}", response_model=VerifyResponse)
async def verify_vault(vault_id: str):
    """
    Verify the integrity of a vaulted file.
    
    Re-computes the SHA-256 hash of the local file and compares
    it against the stored hash from the time of vaulting.
    If they match, the file has not been tampered with.
    """
    vault = await get_vault(vault_id)
    if not vault:
        raise HTTPException(status_code=404, detail="Vault not found")

    original_hash = vault.get("sha256_hash")
    file_path = vault.get("file_path")

    if not original_hash:
        return VerifyResponse(
            id=vault_id,
            original_hash="",
            current_hash=None,
            is_verified=False,
            message="No hash recorded for this vault. Vault may still be processing."
        )

    if not file_path:
        return VerifyResponse(
            id=vault_id,
            original_hash=original_hash,
            current_hash=None,
            is_verified=False,
            message="Local file path missing. The file may have been moved or deleted."
        )

    try:
        loop = asyncio.get_event_loop()
        current_hash = await loop.run_in_executor(None, compute_sha256, file_path)

        is_match = current_hash == original_hash

        if is_match:
            message = "✅ VERIFIED — File integrity confirmed. The file has not been modified since vaulting."
        else:
            message = (
                "⚠️ MISMATCH — The file has been modified since it was vaulted. "
                f"Original hash: {original_hash[:16]}... "
                f"Current hash: {current_hash[:16]}..."
            )

        return VerifyResponse(
            id=vault_id,
            original_hash=original_hash,
            current_hash=current_hash,
            is_verified=is_match,
            message=message,
        )

    except Exception as e:
        return VerifyResponse(
            id=vault_id,
            original_hash=original_hash,
            current_hash=None,
            is_verified=False,
            message=f"Verification failed: {str(e)}",
        )
