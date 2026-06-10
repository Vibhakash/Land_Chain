// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import "@openzeppelin/contracts/access/AccessControl.sol";
import "@openzeppelin/contracts/security/ReentrancyGuard.sol";
import "@openzeppelin/contracts/token/ERC721/IERC721.sol";

/**
 * @title LandTransfer
 * @notice Handles free escrow-based ownership transfers of land NFTs.
 *         Flow: Owner initiates → Buyer confirms & locks MATIC → Gov approves
 *               → NFT transferred + funds released atomically.
 *         Fees: ZERO. No royalties, no platform fee — test MATIC only.
 */
contract LandTransfer is AccessControl, ReentrancyGuard {

    // ─────────────────────────────────────────────────────────────
    //  ROLES
    // ─────────────────────────────────────────────────────────────

    bytes32 public constant REGISTRAR_ROLE = keccak256("REGISTRAR_ROLE");

    // ─────────────────────────────────────────────────────────────
    //  STATE
    // ─────────────────────────────────────────────────────────────

    IERC721 public immutable landRegistry;   // LandRegistry contract address

    uint256 private _nextTransferId;

    enum TransferStatus {
        INITIATED,        // Owner created transfer offer
        BUYER_CONFIRMED,  // Buyer locked MATIC in escrow
        GOV_APPROVED,     // Government approved — triggers settlement
        COMPLETED,        // NFT transferred + funds released
        CANCELLED         // Cancelled by owner or buyer (MATIC refunded)
    }

    struct Transfer {
        uint256        transferId;
        uint256        tokenId;
        address        seller;
        address        buyer;
        uint256        price;          // In wei; can be 0 for gifted transfers
        TransferStatus status;
        uint256        createdAt;
        uint256        updatedAt;
    }

    /// @dev transferId → Transfer
    mapping(uint256 => Transfer) private _transfers;

    /// @dev tokenId → active transferId (0 if none)
    mapping(uint256 => uint256) private _activeTransfer;

    /// @dev seller address → list of their transfer IDs
    mapping(address => uint256[]) private _sellerTransfers;

    /// @dev buyer address → list of their transfer IDs
    mapping(address => uint256[]) private _buyerTransfers;

    // ─────────────────────────────────────────────────────────────
    //  EVENTS
    // ─────────────────────────────────────────────────────────────

    event TransferInitiated(
        uint256 indexed transferId,
        uint256 indexed tokenId,
        address indexed seller,
        address         buyer,
        uint256         price,
        uint256         timestamp
    );
    event EscrowLocked(
        uint256 indexed transferId,
        address indexed buyer,
        uint256         amount,
        uint256         timestamp
    );
    event TransferApproved(
        uint256 indexed transferId,
        address indexed registrar,
        uint256         timestamp
    );
    event TransferCompleted(
        uint256 indexed transferId,
        uint256 indexed tokenId,
        address indexed buyer,
        address         seller,
        uint256         timestamp
    );
    event TransferCancelled(
        uint256 indexed transferId,
        address         cancelledBy,
        uint256         timestamp
    );

    // ─────────────────────────────────────────────────────────────
    //  CONSTRUCTOR
    // ─────────────────────────────────────────────────────────────

    constructor(address landRegistryAddress) {
        require(landRegistryAddress != address(0), "LandTransfer: zero address");
        landRegistry = IERC721(landRegistryAddress);
        _grantRole(DEFAULT_ADMIN_ROLE, msg.sender);
        _grantRole(REGISTRAR_ROLE, msg.sender);
    }

    // ─────────────────────────────────────────────────────────────
    //  LAND OWNER FUNCTIONS
    // ─────────────────────────────────────────────────────────────

    /**
     * @notice Owner initiates a transfer to a specific buyer at a given price.
     * @dev    Owner must have called landRegistry.approve(address(this), tokenId) first.
     * @param  tokenId   The land NFT to transfer.
     * @param  buyer     The intended buyer's wallet address.
     * @param  price     Price in wei (0 is valid for gifted transfers).
     */
    function initiateTransfer(
        uint256 tokenId,
        address buyer,
        uint256 price
    ) external nonReentrant returns (uint256) {
        require(landRegistry.ownerOf(tokenId) == msg.sender, "LandTransfer: not the NFT owner");
        require(buyer != address(0),                         "LandTransfer: invalid buyer address");
        require(buyer != msg.sender,                         "LandTransfer: buyer cannot be seller");
        require(_activeTransfer[tokenId] == 0,               "LandTransfer: transfer already active for this land");

        // Verify this contract is approved to move the NFT
        require(
            landRegistry.getApproved(tokenId) == address(this) ||
            landRegistry.isApprovedForAll(msg.sender, address(this)),
            "LandTransfer: contract not approved to transfer NFT"
        );

        uint256 transferId = ++_nextTransferId;

        _transfers[transferId] = Transfer({
            transferId: transferId,
            tokenId   : tokenId,
            seller    : msg.sender,
            buyer     : buyer,
            price     : price,
            status    : TransferStatus.INITIATED,
            createdAt : block.timestamp,
            updatedAt : block.timestamp
        });

        _activeTransfer[tokenId] = transferId;
        _sellerTransfers[msg.sender].push(transferId);
        _buyerTransfers[buyer].push(transferId);

        emit TransferInitiated(transferId, tokenId, msg.sender, buyer, price, block.timestamp);
        return transferId;
    }

    /**
     * @notice Buyer confirms the transfer and locks MATIC in escrow.
     * @dev    Must send exactly the agreed price as msg.value.
     *         If price is 0, no MATIC needs to be sent.
     */
    function buyerConfirmAndLock(uint256 transferId)
        external
        payable
        nonReentrant
    {
        Transfer storage t = _transfers[transferId];
        require(t.buyer == msg.sender,                        "LandTransfer: caller is not the buyer");
        require(t.status == TransferStatus.INITIATED,         "LandTransfer: invalid transfer status");
        require(msg.value == t.price,                         "LandTransfer: incorrect MATIC amount sent");

        t.status    = TransferStatus.BUYER_CONFIRMED;
        t.updatedAt = block.timestamp;

        emit EscrowLocked(transferId, msg.sender, msg.value, block.timestamp);
    }

    /**
     * @notice Owner or buyer can cancel a transfer before government approval.
     *         MATIC is refunded to buyer if escrow was locked.
     */
    function cancelTransfer(uint256 transferId) external nonReentrant {
        Transfer storage t = _transfers[transferId];
        require(
            msg.sender == t.seller || msg.sender == t.buyer,
            "LandTransfer: not a party to this transfer"
        );
        require(
            t.status == TransferStatus.INITIATED ||
            t.status == TransferStatus.BUYER_CONFIRMED,
            "LandTransfer: cannot cancel at this stage"
        );

        TransferStatus previousStatus = t.status;
        t.status    = TransferStatus.CANCELLED;
        t.updatedAt = block.timestamp;
        _activeTransfer[t.tokenId] = 0;

        // Refund buyer if escrow was locked
        if (previousStatus == TransferStatus.BUYER_CONFIRMED && t.price > 0) {
            (bool sent, ) = payable(t.buyer).call{value: t.price}("");
            require(sent, "LandTransfer: refund failed");
        }

        emit TransferCancelled(transferId, msg.sender, block.timestamp);
    }

    // ─────────────────────────────────────────────────────────────
    //  GOVERNMENT OFFICIAL (REGISTRAR) FUNCTIONS
    // ─────────────────────────────────────────────────────────────

    /**
     * @notice Government official approves a transfer.
     *         Atomically:  1) transfers NFT seller→buyer
     *                      2) releases escrowed MATIC to seller
     *                      3) clears the active transfer lock
     */
    function govApproveTransfer(uint256 transferId)
        external
        onlyRole(REGISTRAR_ROLE)
        nonReentrant
    {
        Transfer storage t = _transfers[transferId];
        require(t.status == TransferStatus.BUYER_CONFIRMED, "LandTransfer: awaiting buyer confirmation");

        t.status    = TransferStatus.COMPLETED;
        t.updatedAt = block.timestamp;
        _activeTransfer[t.tokenId] = 0;

        // 1. Transfer the NFT from seller to buyer
        landRegistry.safeTransferFrom(t.seller, t.buyer, t.tokenId);

        // 2. Release MATIC to seller (free if price == 0)
        if (t.price > 0) {
            (bool sent, ) = payable(t.seller).call{value: t.price}("");
            require(sent, "LandTransfer: payment to seller failed");
        }

        emit TransferApproved(transferId, msg.sender, block.timestamp);
        emit TransferCompleted(transferId, t.tokenId, t.buyer, t.seller, block.timestamp);
    }

    // ─────────────────────────────────────────────────────────────
    //  VIEW FUNCTIONS
    // ─────────────────────────────────────────────────────────────

    function getTransfer(uint256 transferId)
        external view
        returns (Transfer memory)
    {
        require(_transfers[transferId].createdAt != 0, "LandTransfer: transfer not found");
        return _transfers[transferId];
    }

    function getActiveTransferForLand(uint256 tokenId)
        external view
        returns (uint256 transferId)
    {
        return _activeTransfer[tokenId];
    }

    function getTransfersBySeller(address seller)
        external view
        returns (uint256[] memory)
    {
        return _sellerTransfers[seller];
    }

    function getTransfersByBuyer(address buyer)
        external view
        returns (uint256[] memory)
    {
        return _buyerTransfers[buyer];
    }

    function totalTransfers() external view returns (uint256) {
        return _nextTransferId;
    }

    // ─────────────────────────────────────────────────────────────
    //  RECEIVE — contract must accept MATIC for escrow
    // ─────────────────────────────────────────────────────────────

    receive() external payable {}
}
