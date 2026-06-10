"""Test with higher gas and debug the revert."""
import os, sys, json, warnings, time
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

unique_survey = f"SRV-{int(time.time())}"
print(f"Survey: {unique_survey}")
print(f"Admin address: {account.address}")
balance = w3.eth.get_balance(account.address)
print(f"Balance: {w3.from_wei(balance, 'ether')} MATIC")

# Try to estimate gas first
try:
    gas_estimate = contract.functions.registerLand(
        unique_survey,
        "QmTestDoc123",
        "QmTestImg123",
        1200,
        '{"lat":13.1,"lng":77.5}',
        "Residential",
        "Karnataka",
        "Bengaluru",
        "Bangalore North",
        "Yelahanka",
        "ipfs://QmTest"
    ).estimate_gas({"from": account.address})
    print(f"Estimated gas: {gas_estimate}")
except Exception as e:
    print(f"Gas estimation FAILED (this means it reverts): {e}")
    # This gives us the revert reason
