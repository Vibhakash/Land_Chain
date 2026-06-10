"""Test land registration directly to see the actual error."""
import os, sys, json, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, '.')

import asyncio
from app.core.config import settings
from app.services.pinata_service import upload_json
from app.services.blockchain_service import BlockchainService

async def test():
    # Test IPFS upload
    metadata = {
        "name": "Test Land",
        "description": "Test",
        "attributes": [{"trait_type": "Survey Number", "value": "TEST-999"}]
    }
    
    print("Testing IPFS JSON upload...")
    try:
        cid = await upload_json(metadata, name="test-land")
        print(f"IPFS upload OK: {cid}")
    except Exception as e:
        print(f"IPFS upload FAILED: {e}")
        return
    
    # Test blockchain registration
    print("\nTesting blockchain registration...")
    try:
        svc = BlockchainService()
        result = svc.register_land(
            survey_number="TEST-999-UNIQUE",
            ipfs_doc_hash="QmTestDoc",
            ipfs_image_hash="QmTestImg",
            area_sqft=1200,
            gps_coordinates='{"lat":13.1,"lng":77.5}',
            land_type="Residential",
            state="Karnataka",
            district="Bengaluru",
            taluk="Bangalore North",
            village="Yelahanka",
            token_uri=f"ipfs://{cid}",
        )
        print(f"Blockchain registration OK: {result}")
    except Exception as e:
        print(f"Blockchain registration FAILED: {e}")
        import traceback; traceback.print_exc()

asyncio.run(test())
