"""Debug nonce and gas issues."""
import os, sys, json, warnings, time
warnings.filterwarnings('ignore')
sys.path.insert(0, '.')

from app.core.config import settings
from web3 import Web3
from web3.middleware import geth_poa_middleware

w3 = Web3(Web3.HTTPProvider(settings.ALCHEMY_URL, request_kwargs={"verify": False}))
w3.middleware_onion.inject(geth_poa_middleware, layer=0)
account = w3.eth.account.from_key(settings.ADMIN_PRIVATE_KEY)

print(f"Admin: {account.address}")
nonce = w3.eth.get_transaction_count(account.address)
nonce_pending = w3.eth.get_transaction_count(account.address, "pending")
print(f"Nonce (confirmed): {nonce}")
print(f"Nonce (pending):   {nonce_pending}")
balance = w3.eth.get_balance(account.address)
print(f"Balance:           {w3.from_wei(balance, 'ether'):.6f} MATIC")

# Check gas price
gas_price = w3.eth.gas_price
print(f"Gas price:         {gas_price} wei ({w3.from_wei(gas_price, 'gwei'):.2f} gwei)")

# Cost of 800,000 gas
cost = 800_000 * gas_price
print(f"Cost for 800k gas: {w3.from_wei(cost, 'ether'):.6f} MATIC")

with open("app/services/abis/LandRegistry.json") as f:
    abi = json.load(f)

contract = w3.eth.contract(
    address=Web3.to_checksum_address(settings.REGISTER_CONTRACT_ADDRESS),
    abi=abi
)

# Try direct transaction with unique survey
unique_survey = f"LIVE-{int(time.time())}"
print(f"\nTesting with survey: {unique_survey}")

fn = contract.functions.registerLand(
    unique_survey,
    "QmLiveDoc999",
    "QmLiveImg999",
    1500,
    '{"lat":13.2,"lng":77.6}',
    "Residential",
    "Maharashtra",
    "Mumbai",
    "Andheri",
    "Versova",
    "ipfs://QmLiveMeta999"
)

try:
    gas_est = fn.estimate_gas({"from": account.address})
    gas_to_use = int(gas_est * 1.3)
    print(f"Gas estimate: {gas_est}, using: {gas_to_use}")
except Exception as e:
    print(f"Gas estimate failed: {e}")
    gas_to_use = 900_000

tx = fn.build_transaction({
    "from": account.address,
    "nonce": nonce,
    "gas": gas_to_use,
    "gasPrice": gas_price,
})

signed = account.sign_transaction(tx)
raw = getattr(signed, "rawTransaction", None) or getattr(signed, "raw_transaction", None)
tx_hash = w3.eth.send_raw_transaction(raw)
print(f"TX sent: {tx_hash.hex()}")

receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)
print(f"Status: {receipt.status}")
print(f"Gas used: {receipt.gasUsed}")
print(f"Block: {receipt.blockNumber}")

if receipt.status == 1:
    events = contract.events.LandRegistered().process_receipt(receipt)
    if events:
        print(f"Token ID: {events[0]['args']['tokenId']}")
        print("SUCCESS!")
else:
    print("REVERTED - Investigate on-chain")
    # Show the revert reason if possible
    try:
        result = w3.eth.call({
            "from": account.address,
            "to": Web3.to_checksum_address(settings.REGISTER_CONTRACT_ADDRESS),
            "data": tx["data"],
            "gas": gas_to_use,
        }, receipt.blockNumber - 1)
        print("Replay result:", result)
    except Exception as e:
        print(f"Revert reason: {e}")
