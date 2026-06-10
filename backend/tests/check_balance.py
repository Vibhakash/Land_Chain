"""Check wallet balance and estimate gas costs."""
import warnings; warnings.filterwarnings('ignore')
import sys; sys.path.insert(0, '.')
from app.core.config import settings
from web3 import Web3
from web3.middleware import geth_poa_middleware

w3 = Web3(Web3.HTTPProvider(settings.ALCHEMY_URL, request_kwargs={"verify": False}))
w3.middleware_onion.inject(geth_poa_middleware, layer=0)
account = w3.eth.account.from_key(settings.ADMIN_PRIVATE_KEY)
balance = w3.eth.get_balance(account.address)
gas_price = w3.eth.gas_price
print("Balance  :", float(w3.from_wei(balance, "ether")), "MATIC")
print("Gas price:", float(w3.from_wei(gas_price, "gwei")), "gwei")
print("Address  :", account.address)

# Cost at different gas prices for 900k gas
for gwei_val in [25, 30, 50, 80]:
    cost = 900_000 * w3.to_wei(gwei_val, "gwei")
    print(f"Cost @{gwei_val}gwei: {float(w3.from_wei(cost, 'ether')):.5f} MATIC")

# Max affordable gas price given balance
affordable = balance // 900_000
print(f"\nMax affordable gas price: {float(w3.from_wei(affordable, 'gwei')):.1f} gwei")
