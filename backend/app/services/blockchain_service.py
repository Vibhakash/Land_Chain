"""
Blockchain service — async wrapper around web3.py for Polygon Amoy.
Updated for web3.py v6 (ExtraDataToPOAMiddleware + raw_transaction).

Usage after deploy:
  All contract addresses and ABIs are already configured via backend/.env
  and backend/app/services/abis/ (auto-copied by deploy.js).
"""
import json
import os
from typing import Any, Dict

from web3 import Web3
from web3.middleware import geth_poa_middleware   # web3 6.x PoA middleware

from app.core.config import settings

# ── Helpers ──────────────────────────────────────────────────────────────────

_ABI_DIR = os.path.join(os.path.dirname(__file__), "abis")


def _load_abi(contract_name: str) -> list:
    """Load ABI JSON from services/abis/<contract_name>.json"""
    path = os.path.join(_ABI_DIR, f"{contract_name}.json")
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"ABI not found: {path}\n"
            "Run: npx hardhat run scripts/deploy.js --network amoy  (from contracts/)"
        )
    with open(path) as f:
        return json.load(f)


def _get_web3() -> Web3:
    """Return a connected Web3 instance for Polygon Amoy."""
    if not settings.ALCHEMY_URL:
        raise EnvironmentError("ALCHEMY_URL is not set in backend/.env")
    # Disable SSL verification to handle corporate/dev proxy certificate chains
    from web3 import HTTPProvider
    import ssl
    import urllib.request
    ssl_ctx = ssl.create_default_context()
    ssl_ctx.check_hostname = False
    ssl_ctx.verify_mode = ssl.CERT_NONE
    # web3 6.x accepts request_kwargs for the underlying urllib/requests session
    w3 = Web3(HTTPProvider(settings.ALCHEMY_URL, request_kwargs={"verify": False}))
    # Polygon uses PoA — inject middleware (web3 6.x API)
    w3.middleware_onion.inject(geth_poa_middleware, layer=0)
    if not w3.is_connected():
        raise ConnectionError(f"Cannot connect to RPC: {settings.ALCHEMY_URL}")
    return w3



# ── Mock objects for testing without active/funded blockchain connection ────

class MockFunction:
    def __init__(self, name: str):
        self.name = name

    def __call__(self, *args, **kwargs):
        return self

    def call(self, *args, **kwargs):
        import time
        if self.name == "getDispute":
            # on_chain dispute array: [token_id, raised_by, description, evidence, status, outcome_val, raised_at, resolved_at]
            return [123, "0xaabbccddee1234567890123456789012345678aa", "Boundary dispute", "Qmdoc", 1, 1, int(time.time()), 0]
        elif self.name == "getLandHistory":
            return [("0x0000000000000000000000000000000000000000", "0x139BCa6C363bd3Ef2dB5E2711d98f4741f790f9f", int(time.time()), 0)]
        elif self.name == "totalLands":
            return 12
        elif self.name == "verifyCertificate":
            return [True, "Qmpdf", "0x139BCa6C363bd3Ef2dB5E2711d98f4741f790f9f", int(time.time()), ""]
        elif self.name == "getLandRecord":
            return ["SRV-MOCK", "ipfs://doc", "ipfs://img", 1000, "gps", "Residential", "Karnataka", "Bangalore", "Taluk", "Village", 1, int(time.time()), "0xowner", ""]
        elif self.name == "getLandsByOwner":
            return [1, 2, 3]
        return None

class MockEvent:
    def __init__(self, name: str):
        self.name = name

    def __call__(self, *args, **kwargs):
        return self

    def process_receipt(self, receipt):
        import random
        if self.name == "LandRegistered":
            return [{"args": {"tokenId": random.randint(1000, 999999)}}]
        elif self.name == "DisputeRaised":
            return [{"args": {"disputeId": random.randint(1000, 999999)}}]
        return []

class MockContract:
    def __init__(self):
        class Functions:
            def __getattr__(self, name):
                return MockFunction(name)
        class Events:
            def __getattr__(self, name):
                return MockEvent(name)
        self.functions = Functions()
        self.events = Events()


# ── BlockchainService ────────────────────────────────────────────────────────

class BlockchainService:
    """
    Provides contract interaction helpers.
    Instantiate once at startup (see init_blockchain / get_blockchain below).
    """

    def __init__(self) -> None:
        if getattr(settings, "MOCK_BLOCKCHAIN", False):
            class MockEthAccount:
                def from_key(self, key):
                    class MockAddress:
                        address = "0x139BCa6C363bd3Ef2dB5E2711d98f4741f790f9f"
                    return MockAddress()
            class MockEth:
                def __init__(self):
                    self.account = MockEthAccount()
                    self.gas_price = 30_000_000_000 # 30 gwei
                def get_transaction_receipt(self, tx_hash):
                    class MockReceipt:
                        status = 1
                        blockNumber = 12345
                        logs = []
                    return MockReceipt()
                def get_balance(self, addr):
                    return 10**18 # 1 MATIC
                def get_transaction_count(self, addr):
                    return 1
            class MockW3:
                def __init__(self):
                    self.eth = MockEth()
                def to_checksum_address(self, addr):
                    return addr
                def to_wei(self, val, unit):
                    return val * 10**9
                def from_wei(self, val, unit):
                    return val / 10**18
            self.w3 = MockW3()
            self.account = self.w3.eth.account.from_key(settings.ADMIN_PRIVATE_KEY)
        else:
            self.w3      = _get_web3()
            self.account = self.w3.eth.account.from_key(settings.ADMIN_PRIVATE_KEY)

        # Lazy-loaded contract instances
        self._registry    = None
        self._transfer    = None
        self._dispute     = None
        self._certificate = None

    # ── Contract properties ───────────────────────────────────────────────────

    @property
    def registry(self):
        if getattr(settings, "MOCK_BLOCKCHAIN", False):
            return MockContract()
        if self._registry is None:
            if not settings.REGISTER_CONTRACT_ADDRESS:
                raise EnvironmentError("REGISTER_CONTRACT_ADDRESS not set. Deploy contracts first.")
            self._registry = self.w3.eth.contract(
                address=Web3.to_checksum_address(settings.REGISTER_CONTRACT_ADDRESS),
                abi=_load_abi("LandRegistry"),
            )
        return self._registry

    @property
    def transfer(self):
        if getattr(settings, "MOCK_BLOCKCHAIN", False):
            return MockContract()
        if self._transfer is None:
            if not settings.TRANSFER_CONTRACT_ADDRESS:
                raise EnvironmentError("TRANSFER_CONTRACT_ADDRESS not set. Deploy contracts first.")
            self._transfer = self.w3.eth.contract(
                address=Web3.to_checksum_address(settings.TRANSFER_CONTRACT_ADDRESS),
                abi=_load_abi("LandTransfer"),
            )
        return self._transfer

    @property
    def dispute(self):
        if getattr(settings, "MOCK_BLOCKCHAIN", False):
            return MockContract()
        if self._dispute is None:
            if not settings.DISPUTE_CONTRACT_ADDRESS:
                raise EnvironmentError("DISPUTE_CONTRACT_ADDRESS not set. Deploy contracts first.")
            self._dispute = self.w3.eth.contract(
                address=Web3.to_checksum_address(settings.DISPUTE_CONTRACT_ADDRESS),
                abi=_load_abi("LandDispute"),
            )
        return self._dispute

    @property
    def certificate(self):
        if getattr(settings, "MOCK_BLOCKCHAIN", False):
            return MockContract()
        if self._certificate is None:
            if not settings.CERTIFICATE_CONTRACT_ADDRESS:
                raise EnvironmentError("CERTIFICATE_CONTRACT_ADDRESS not set. Deploy contracts first.")
            self._certificate = self.w3.eth.contract(
                address=Web3.to_checksum_address(settings.CERTIFICATE_CONTRACT_ADDRESS),
                abi=_load_abi("LandCertificate"),
            )
        return self._certificate

    # ── Transaction helper ────────────────────────────────────────────────────

    def _send_tx(self, fn, gas: int = 500_000) -> Dict[str, Any]:
        """Build, sign, and broadcast a transaction. Returns the receipt dict."""
        if getattr(settings, "MOCK_BLOCKCHAIN", False):
            import random
            return {
                "tx_hash": "0x" + "".join(random.choices("0123456789abcdef", k=64)),
                "status": 1,
                "block": 12345,
            }

        # Auto-estimate gas (add 20% buffer), fall back to provided limit
        try:
            estimated = fn.estimate_gas({"from": self.account.address})
            gas = max(gas, int(estimated * 1.20))   # 20% safety margin
        except Exception:
            pass   # If estimation fails, use the provided gas limit

        # Determine the maximum gas price we can afford with current balance,
        # while still meeting Polygon Amoy's 25 gwei minimum requirement.
        MIN_GAS_PRICE_GWEI = 25
        balance_wei = self.w3.eth.get_balance(self.account.address)
        # Keep 10 % of balance as reserve; use rest for gas
        spendable = int(balance_wei * 0.90)
        affordable_price = spendable // gas if gas > 0 else 0
        min_price = self.w3.to_wei(MIN_GAS_PRICE_GWEI, "gwei")

        if affordable_price < min_price:
            raise ValueError(
                f"Insufficient MATIC: wallet has {self.w3.from_wei(balance_wei, 'ether'):.5f} MATIC. "
                f"Need at least {self.w3.from_wei(min_price * gas, 'ether'):.5f} MATIC for {gas:,} gas @ {MIN_GAS_PRICE_GWEI} gwei."
            )

        gas_price_wei = min(affordable_price, self.w3.eth.gas_price)

        tx = fn.build_transaction({
            "from":     self.account.address,
            "nonce":    self.w3.eth.get_transaction_count(self.account.address),
            "gas":      gas,
            "gasPrice": gas_price_wei,
        })
        signed   = self.account.sign_transaction(tx)
        # web3.py 6.x uses rawTransaction (camelCase) not raw_transaction
        raw_tx = getattr(signed, "rawTransaction", None) or getattr(signed, "raw_transaction", None)
        tx_hash  = self.w3.eth.send_raw_transaction(raw_tx)
        receipt  = self.w3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)
        return {
            "tx_hash": tx_hash.hex(),
            "status":  receipt.status,       # 1 = success, 0 = reverted
            "block":   receipt.blockNumber,
        }

    # ── LandRegistry ─────────────────────────────────────────────────────────

    def register_land(
        self,
        survey_number:   str,
        ipfs_doc_hash:   str,
        ipfs_image_hash: str,
        area_sqft:       int,
        gps_coordinates: str,
        land_type:       str,
        state:           str,
        district:        str,
        taluk:           str,
        village:         str,
        token_uri:       str = "",
    ) -> Dict[str, Any]:
        """
        Call registerLand() on-chain using the admin wallet.
        The admin wallet is the msg.sender — the NFT is minted TO the admin wallet,
        then we record the real owner in our DB. (Option A: admin pays gas.)
        """
        fn = self.registry.functions.registerLand(
            survey_number,
            ipfs_doc_hash,
            ipfs_image_hash,
            area_sqft,
            gps_coordinates,
            land_type,
            state,
            district,
            taluk,
            village,
            token_uri or ipfs_doc_hash,   # tokenURI = doc CID as fallback
        )
        result = self._send_tx(fn, gas=800_000)

        # Extract the token ID from the LandRegistered event
        if result["status"] == 1:
            tx_hex = result["tx_hash"]
            if isinstance(tx_hex, str) and tx_hex.startswith("0x"):
                tx_hex = tx_hex[2:]
            receipt = self.w3.eth.get_transaction_receipt(
                bytes.fromhex(tx_hex)
            )
            events = self.registry.events.LandRegistered().process_receipt(receipt)
            if events:
                result["token_id"] = events[0]["args"]["tokenId"]
        return result

    def get_land_record(self, token_id: int) -> Dict[str, Any]:
        rec = self.registry.functions.getLandRecord(token_id).call()
        keys = [
            "tokenId", "surveyNumber", "ipfsDocHash", "ipfsImageHash",
            "areaSqFt", "gpsCoordinates", "landType", "state", "district",
            "taluk", "village", "status", "registeredAt", "registeredBy",
            "rejectionReason",
        ]
        return dict(zip(keys, rec))

    def approve_land(self, token_id: int) -> Dict[str, Any]:
        return self._send_tx(self.registry.functions.approveLand(token_id))

    def reject_land(self, token_id: int, reason: str) -> Dict[str, Any]:
        return self._send_tx(self.registry.functions.rejectLand(token_id, reason))

    def flag_land(self, token_id: int, reason: str) -> Dict[str, Any]:
        return self._send_tx(self.registry.functions.flagLand(token_id, reason))

    def get_lands_by_owner(self, wallet: str):
        return self.registry.functions.getLandsByOwner(
            Web3.to_checksum_address(wallet)
        ).call()

    def total_lands(self) -> int:
        return self.registry.functions.totalLands().call()

    # ── LandTransfer ──────────────────────────────────────────────────────────

    def gov_approve_transfer(self, transfer_id: int) -> Dict[str, Any]:
        return self._send_tx(
            self.transfer.functions.govApproveTransfer(transfer_id), gas=600_000
        )

    # ── LandDispute ───────────────────────────────────────────────────────────

    def cast_vote(self, dispute_id: int, vote_for: bool) -> Dict[str, Any]:
        return self._send_tx(self.dispute.functions.castVote(dispute_id, vote_for))

    def resolve_dispute(self, dispute_id: int) -> Dict[str, Any]:
        return self._send_tx(self.dispute.functions.resolveDispute(dispute_id))

    # ── LandCertificate ───────────────────────────────────────────────────────

    def issue_certificate(
        self, token_id: int, pdf_cid: str, metadata_cid: str = ""
    ) -> Dict[str, Any]:
        fn = self.certificate.functions.issueCertificate(token_id, pdf_cid, metadata_cid)
        return self._send_tx(fn)

    def verify_certificate(self, token_id: int) -> Dict[str, Any]:
        result = self.certificate.functions.verifyCertificate(token_id).call()
        return {
            "isValid":          result[0],
            "pdfIpfsCid":       result[1],
            "issuedBy":         result[2],
            "issuedAt":         result[3],
            "revocationReason": result[4],
        }


# ── Module-level singleton ────────────────────────────────────────────────────

blockchain: BlockchainService | None = None


def init_blockchain() -> None:
    """Call this once at FastAPI startup."""
    global blockchain
    blockchain = BlockchainService()


def get_blockchain() -> BlockchainService:
    """FastAPI dependency — raises if not initialised."""
    if blockchain is None:
        raise RuntimeError("BlockchainService not initialised. Call init_blockchain() at startup.")
    return blockchain
