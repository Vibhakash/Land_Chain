"""Test the registerLand static call to see if it reverts."""
import os, sys, json, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, '.')

from app.core.config import settings
from web3 import Web3
from web3.middleware import geth_poa_middleware

w3 = Web3(Web3.HTTPProvider(settings.ALCHEMY_URL, request_kwargs={"verify": False}))
w3.middleware_onion.inject(geth_poa_middleware, layer=0)
account = w3.eth.account.from_key(settings.ADMIN_PRIVATE_KEY)

with open("app/services/abis/LandRegistry.json") as f:
    abi = json.load(f)

contract = w3.eth.contract(
    address=Web3.to_checksum_address(settings.REGISTER_CONTRACT_ADDRESS),
    abi=abi
)

# Try a static call first to see if it reverts
try:
    result = contract.functions.registerLand(
        "TEST-SURVEY-001",
        "QmTestDocHash",
        "QmTestImageHash",
        1200,
        '{"lat":13.1,"lng":77.5}',
        "Residential",
        "Karnataka",
        "Bengaluru",
        "Bangalore North",
        "Yelahanka",
        "ipfs://QmTestMetadataHash"
    ).call({"from": account.address})
    print("Static call succeeded:", result)
except Exception as e:
    print("Static call reverted with:", str(e))
