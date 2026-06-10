"""
Pinata IPFS service — upload files and JSON metadata to Pinata.
Returns IPFS CIDs (Content Identifiers) that are then stored on-chain.
SSL verification is disabled to work around corporate/dev certificate issues.
"""
import ssl
import httpx
from app.core.config import settings

_PINATA_BASE = "https://api.pinata.cloud"
_GATEWAY     = "https://gateway.pinata.cloud/ipfs"

# Create a permissive SSL context for development environments where
# the local certificate chain may be incomplete or self-signed.
_SSL_CTX = ssl.create_default_context()
_SSL_CTX.check_hostname = False
_SSL_CTX.verify_mode = ssl.CERT_NONE


def _headers() -> dict:
    return {
        "pinata_api_key":        settings.PINATA_API_KEY,
        "pinata_secret_api_key": settings.PINATA_SECRET_API_KEY,
    }


async def upload_file(file_bytes: bytes, filename: str, content_type: str = "application/octet-stream") -> str:
    """
    Upload raw bytes to Pinata IPFS.

    Returns:
        IPFS CID string (e.g. ``"QmXyz..."``)
    """
    async with httpx.AsyncClient(timeout=60, verify=False) as client:
        resp = await client.post(
            f"{_PINATA_BASE}/pinning/pinFileToIPFS",
            headers=_headers(),
            files={"file": (filename, file_bytes, content_type)},
        )
    resp.raise_for_status()
    return resp.json()["IpfsHash"]


async def upload_json(data: dict, name: str = "metadata") -> str:
    """
    Upload a JSON object to Pinata IPFS.

    Returns:
        IPFS CID string.
    """
    async with httpx.AsyncClient(timeout=60, verify=False) as client:
        resp = await client.post(
            f"{_PINATA_BASE}/pinning/pinJSONToIPFS",
            headers={**_headers(), "Content-Type": "application/json"},
            json={"pinataContent": data, "pinataMetadata": {"name": name}},
        )
    resp.raise_for_status()
    return resp.json()["IpfsHash"]


def get_gateway_url(cid: str) -> str:
    """Return the public Pinata gateway URL for a given CID."""
    return f"{_GATEWAY}/{cid}"
