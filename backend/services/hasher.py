import hashlib
import logging

logger = logging.getLogger(__name__)

CHUNK_SIZE = 8192  # 8KB chunks for memory efficiency


def compute_sha256(file_path: str) -> str:
    """
    Compute SHA-256 hash of a file.
    
    Uses chunked reading to handle large video files
    without loading the entire file into memory.
    
    Args:
        file_path: Path to the file to hash
        
    Returns:
        Hex string of the SHA-256 hash
    """
    sha256 = hashlib.sha256()

    try:
        with open(file_path, "rb") as f:
            while True:
                chunk = f.read(CHUNK_SIZE)
                if not chunk:
                    break
                sha256.update(chunk)

        hex_digest = sha256.hexdigest()
        logger.info(f"SHA-256 for {file_path}: {hex_digest}")
        return hex_digest

    except FileNotFoundError:
        raise Exception(f"File not found: {file_path}")
    except PermissionError:
        raise Exception(f"Permission denied reading: {file_path}")
    except Exception as e:
        raise Exception(f"Error computing hash: {str(e)}")


def verify_hash(file_path: str, expected_hash: str) -> bool:
    """
    Verify a file's SHA-256 hash against an expected value.
    
    Args:
        file_path: Path to the file to verify
        expected_hash: Expected SHA-256 hex string
        
    Returns:
        True if hashes match, False otherwise
    """
    actual_hash = compute_sha256(file_path)
    matches = actual_hash == expected_hash

    if matches:
        logger.info(f"Hash verification PASSED for {file_path}")
    else:
        logger.warning(
            f"Hash verification FAILED for {file_path}. "
            f"Expected: {expected_hash}, Got: {actual_hash}"
        )

    return matches
