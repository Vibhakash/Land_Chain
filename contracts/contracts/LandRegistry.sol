// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import "@openzeppelin/contracts/token/ERC721/extensions/ERC721URIStorage.sol";
import "@openzeppelin/contracts/access/AccessControl.sol";
import "@openzeppelin/contracts/security/Pausable.sol";
import "@openzeppelin/contracts/security/ReentrancyGuard.sol";

/**
 * @title LandRegistry
 * @notice Core contract: registers land as ERC-721 NFTs, manages approval workflow.
 *         Roles: DEFAULT_ADMIN_ROLE (deployer), REGISTRAR_ROLE (government officials).
 *         LAND_OWNERs are any wallet that calls registerLand().
 */
contract LandRegistry is ERC721URIStorage, AccessControl, Pausable, ReentrancyGuard {

    // ─────────────────────────────────────────────────────────────
    //  ROLES
    // ─────────────────────────────────────────────────────────────

    bytes32 public constant REGISTRAR_ROLE = keccak256("REGISTRAR_ROLE");

    // ─────────────────────────────────────────────────────────────
    //  STATE
    // ─────────────────────────────────────────────────────────────

    uint256 private _nextTokenId;

    enum LandStatus { PENDING, APPROVED, REJECTED, FLAGGED }

    struct LandRecord {
        uint256 tokenId;
        string  surveyNumber;
        string  ipfsDocHash;      // Pinata CID for legal documents
        string  ipfsImageHash;    // Pinata CID for land images
        uint256 areaSqFt;
        string  gpsCoordinates;   // JSON polygon string: [[lat,lng],[lat,lng],...]
        string  landType;         // Agricultural | Residential | Commercial | Industrial
        string  state;
        string  district;
        string  taluk;
        string  village;
        LandStatus status;
        uint256 registeredAt;
        address registeredBy;
        string  rejectionReason;  // Populated on REJECTED or FLAGGED
    }

    struct OwnershipRecord {
        address previousOwner;
        address newOwner;
        uint256 timestamp;
        string  recordType;       // "REGISTRATION" or "TRANSFER"
    }

    /// @dev tokenId → full land record
    mapping(uint256 => LandRecord) private _lands;

    /// @dev wallet → list of tokenIds they own (registration + received)
    mapping(address => uint256[]) private _ownerLands;

    /// @dev tokenId → full ownership history array
    mapping(uint256 => OwnershipRecord[]) private _ownershipHistory;

    /// @dev prevent duplicate survey numbers
    mapping(string => bool) private _surveyExists;

    // ─────────────────────────────────────────────────────────────
    //  EVENTS
    // ─────────────────────────────────────────────────────────────

    event LandRegistered(
        uint256 indexed tokenId,
        address indexed owner,
        string  surveyNumber,
        uint256 timestamp
    );
    event LandApproved(
        uint256 indexed tokenId,
        address indexed registrar,
        uint256 timestamp
    );
    event LandRejected(
        uint256 indexed tokenId,
        address indexed registrar,
        string  reason,
        uint256 timestamp
    );
    event LandFlagged(
        uint256 indexed tokenId,
        address indexed registrar,
        string  reason,
        uint256 timestamp
    );
    event OwnershipRecorded(
        uint256 indexed tokenId,
        address indexed from,
        address indexed to,
        uint256 timestamp
    );

    // ─────────────────────────────────────────────────────────────
    //  CONSTRUCTOR
    // ─────────────────────────────────────────────────────────────

    constructor() ERC721("LandChain", "LAND") {
        _grantRole(DEFAULT_ADMIN_ROLE, msg.sender);
        _grantRole(REGISTRAR_ROLE, msg.sender); // deployer wallet = initial registrar
    }

    // ─────────────────────────────────────────────────────────────
    //  LAND OWNER FUNCTIONS
    // ─────────────────────────────────────────────────────────────

    /**
     * @notice Register a new land parcel as an ERC-721 NFT (status: PENDING).
     * @dev Anyone can call this — they become the land owner upon minting.
     * @return tokenId The newly minted NFT token ID.
     */
    function registerLand(
        string calldata surveyNumber,
        string calldata ipfsDocHash,
        string calldata ipfsImageHash,
        uint256         areaSqFt,
        string calldata gpsCoordinates,
        string calldata landType,
        string calldata state_,
        string calldata district,
        string calldata taluk,
        string calldata village,
        string calldata tokenURI_
    ) external whenNotPaused nonReentrant returns (uint256) {
        require(bytes(surveyNumber).length > 0, "LandRegistry: survey number empty");
        require(bytes(ipfsDocHash).length > 0,  "LandRegistry: doc hash empty");
        require(areaSqFt > 0,                   "LandRegistry: area must be > 0");
        require(!_surveyExists[surveyNumber],    "LandRegistry: survey number already registered");

        uint256 tokenId = ++_nextTokenId;

        _safeMint(msg.sender, tokenId);
        _setTokenURI(tokenId, tokenURI_);

        _lands[tokenId] = LandRecord({
            tokenId       : tokenId,
            surveyNumber  : surveyNumber,
            ipfsDocHash   : ipfsDocHash,
            ipfsImageHash : ipfsImageHash,
            areaSqFt      : areaSqFt,
            gpsCoordinates: gpsCoordinates,
            landType      : landType,
            state         : state_,
            district      : district,
            taluk         : taluk,
            village       : village,
            status        : LandStatus.PENDING,
            registeredAt  : block.timestamp,
            registeredBy  : msg.sender,
            rejectionReason: ""
        });

        _ownerLands[msg.sender].push(tokenId);
        _surveyExists[surveyNumber] = true;

        _ownershipHistory[tokenId].push(OwnershipRecord({
            previousOwner: address(0),
            newOwner     : msg.sender,
            timestamp    : block.timestamp,
            recordType   : "REGISTRATION"
        }));

        emit LandRegistered(tokenId, msg.sender, surveyNumber, block.timestamp);
        return tokenId;
    }

    // ─────────────────────────────────────────────────────────────
    //  GOVERNMENT OFFICIAL (REGISTRAR) FUNCTIONS
    // ─────────────────────────────────────────────────────────────

    /**
     * @notice Approve a pending land registration.
     */
    function approveLand(uint256 tokenId)
        external
        onlyRole(REGISTRAR_ROLE)
    {
        require(_landExists(tokenId),                            "LandRegistry: token does not exist");
        require(_lands[tokenId].status == LandStatus.PENDING,   "LandRegistry: land not PENDING");

        _lands[tokenId].status = LandStatus.APPROVED;
        emit LandApproved(tokenId, msg.sender, block.timestamp);
    }

    /**
     * @notice Reject a pending land registration with a reason.
     */
    function rejectLand(uint256 tokenId, string calldata reason)
        external
        onlyRole(REGISTRAR_ROLE)
    {
        require(_landExists(tokenId),                          "LandRegistry: token does not exist");
        require(_lands[tokenId].status == LandStatus.PENDING, "LandRegistry: land not PENDING");

        _lands[tokenId].status = LandStatus.REJECTED;
        _lands[tokenId].rejectionReason = reason;
        emit LandRejected(tokenId, msg.sender, reason, block.timestamp);
    }

    /**
     * @notice Flag a suspicious land registration (can be called on any status).
     */
    function flagLand(uint256 tokenId, string calldata reason)
        external
        onlyRole(REGISTRAR_ROLE)
    {
        require(_landExists(tokenId), "LandRegistry: token does not exist");

        _lands[tokenId].status = LandStatus.FLAGGED;
        _lands[tokenId].rejectionReason = reason;
        emit LandFlagged(tokenId, msg.sender, reason, block.timestamp);
    }

    /**
     * @notice Called by LandTransfer contract after a successful escrow approval.
     *         Updates ownership history and internal owner-land index.
     * @dev Only callable by accounts with REGISTRAR_ROLE (LandTransfer contract
     *      is granted this role during deployment).
     */
    function recordOwnershipTransfer(
        uint256 tokenId,
        address from,
        address to
    ) external onlyRole(REGISTRAR_ROLE) {
        require(_landExists(tokenId), "LandRegistry: token does not exist");

        // Remove tokenId from previous owner's list
        uint256[] storage fromList = _ownerLands[from];
        for (uint256 i = 0; i < fromList.length; i++) {
            if (fromList[i] == tokenId) {
                fromList[i] = fromList[fromList.length - 1];
                fromList.pop();
                break;
            }
        }

        _ownerLands[to].push(tokenId);

        _ownershipHistory[tokenId].push(OwnershipRecord({
            previousOwner: from,
            newOwner     : to,
            timestamp    : block.timestamp,
            recordType   : "TRANSFER"
        }));

        emit OwnershipRecorded(tokenId, from, to, block.timestamp);
    }

    // ─────────────────────────────────────────────────────────────
    //  ADMIN FUNCTIONS
    // ─────────────────────────────────────────────────────────────

    function pause()   external onlyRole(DEFAULT_ADMIN_ROLE) { _pause(); }
    function unpause() external onlyRole(DEFAULT_ADMIN_ROLE) { _unpause(); }

    // ─────────────────────────────────────────────────────────────
    //  VIEW FUNCTIONS  (public — accessible by all roles + frontend)
    // ─────────────────────────────────────────────────────────────

    function getLandRecord(uint256 tokenId)
        external view
        returns (LandRecord memory)
    {
        require(_landExists(tokenId), "LandRegistry: token does not exist");
        return _lands[tokenId];
    }

    function getLandsByOwner(address owner)
        external view
        returns (uint256[] memory)
    {
        return _ownerLands[owner];
    }

    function getLandHistory(uint256 tokenId)
        external view
        returns (OwnershipRecord[] memory)
    {
        require(_landExists(tokenId), "LandRegistry: token does not exist");
        return _ownershipHistory[tokenId];
    }

    function getLandStatus(uint256 tokenId)
        external view
        returns (LandStatus)
    {
        require(_landExists(tokenId), "LandRegistry: token does not exist");
        return _lands[tokenId].status;
    }

    function totalLands() external view returns (uint256) {
        return _nextTokenId;
    }

    function isSurveyRegistered(string calldata surveyNumber)
        external view
        returns (bool)
    {
        return _surveyExists[surveyNumber];
    }

    // ─────────────────────────────────────────────────────────────
    //  INTERNAL HELPERS
    // ─────────────────────────────────────────────────────────────

    function _landExists(uint256 tokenId) internal view returns (bool) {
        return _exists(tokenId);
    }

    // OZ v5: resolve supportsInterface conflict between ERC721URIStorage + AccessControl
    function supportsInterface(bytes4 interfaceId)
        public view override(ERC721URIStorage, AccessControl)
        returns (bool)
    {
        return super.supportsInterface(interfaceId);
    }
}
