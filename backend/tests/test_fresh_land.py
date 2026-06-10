"""Check what survey numbers exist on-chain and test registration with a fresh one."""
import os, sys, json, warnings, time
warnings.filterwarnings('ignore')
sys.path.insert(0, '.')

from app.core.config import settings
from app.services.blockchain_service import BlockchainService

svc = BlockchainService()

# Check total lands on-chain
total = svc.total_lands()
print(f"Total lands on chain: {total}")

# Try to call registerLand with a truly unique survey number
unique_survey = f"TEST-{int(time.time())}"
print(f"Using survey number: {unique_survey}")

try:
    result = svc.register_land(
        survey_number=unique_survey,
        ipfs_doc_hash="QmTestDocHashNew",
        ipfs_image_hash="QmTestImgHashNew",
        area_sqft=1200,
        gps_coordinates='{"lat":13.1,"lng":77.5}',
        land_type="Residential",
        state="Karnataka",
        district="Bengaluru",
        taluk="Bangalore North",
        village="Yelahanka",
        token_uri=f"ipfs://QmTestMetadataNew",
    )
    print(f"Result: {result}")
    if result.get("status") == 1:
        print(f"SUCCESS! Token ID: {result.get('token_id')}")
    else:
        print("REVERTED - check contract state")
except Exception as e:
    print(f"ERROR: {e}")
    import traceback; traceback.print_exc()
