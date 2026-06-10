// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import "@openzeppelin/contracts/access/AccessControl.sol";
import "@openzeppelin/contracts/security/ReentrancyGuard.sol";

/**
 * @title LandDispute
 * @notice Manages land disputes raised by owners.
 *         Government officials vote on disputes (DAO-style).
 *         A configurable quorum + majority determines the outcome.
 */
contract LandDispute is AccessControl, ReentrancyGuard {

    // ─────────────────────────────────────────────────────────────
    //  ROLES
    // ─────────────────────────────────────────────────────────────

    bytes32 public constant REGISTRAR_ROLE = keccak256("REGISTRAR_ROLE");

    // ─────────────────────────────────────────────────────────────
    //  STATE
    // ─────────────────────────────────────────────────────────────

    uint256 private _nextDisputeId;

    /// @dev Min registrar votes needed to resolve a dispute
    uint256 public quorumCount;

    enum DisputeStatus {
        OPEN,             // Raised, awaiting official review
        VOTING,           // At least one official has voted
        RESOLVED_FOR,     // Resolved in favour of the dispute raiser
        RESOLVED_AGAINST  // Resolved against the dispute raiser
    }

    struct Dispute {
        uint256       disputeId;
        uint256       tokenId;
        address       raisedBy;
        string        description;
        string        evidenceIpfsCid;   // Pinata CID of evidence documents
        DisputeStatus status;
        uint256       votesFor;          // Votes supporting the dispute
        uint256       votesAgainst;
        uint256       raisedAt;
        uint256       resolvedAt;
    }

    /// @dev disputeId → Dispute
    mapping(uint256 => Dispute) private _disputes;

    /// @dev disputeId → registrar address → has voted
    mapping(uint256 => mapping(address => bool)) private _hasVoted;

    /// @dev tokenId → list of dispute IDs raised for it
    mapping(uint256 => uint256[]) private _landDisputes;

    /// @dev raiser address → list of dispute IDs they raised
    mapping(address => uint256[]) private _userDisputes;

    // ─────────────────────────────────────────────────────────────
    //  EVENTS
    // ─────────────────────────────────────────────────────────────

    event DisputeRaised(
        uint256 indexed disputeId,
        uint256 indexed tokenId,
        address indexed raisedBy,
        string          evidenceCid,
        uint256         timestamp
    );
    event EvidenceSubmitted(
        uint256 indexed disputeId,
        address         submittedBy,
        string          newEvidenceCid,
        uint256         timestamp
    );
    event VoteCast(
        uint256 indexed disputeId,
        address indexed registrar,
        bool            voteFor,
        uint256         timestamp
    );
    event DisputeResolved(
        uint256 indexed disputeId,
        uint256 indexed tokenId,
        DisputeStatus   outcome,
        uint256         timestamp
    );
    event QuorumUpdated(uint256 oldQuorum, uint256 newQuorum);

    // ─────────────────────────────────────────────────────────────
    //  CONSTRUCTOR
    // ─────────────────────────────────────────────────────────────

    /**
     * @param _quorumCount Minimum number of registrar votes to resolve a dispute.
     *                     Set to 1 for testing; use 3+ in production.
     */
    constructor(uint256 _quorumCount) {
        require(_quorumCount > 0, "LandDispute: quorum must be >= 1");
        quorumCount = _quorumCount;
        _grantRole(DEFAULT_ADMIN_ROLE, msg.sender);
        _grantRole(REGISTRAR_ROLE, msg.sender);
    }

    // ─────────────────────────────────────────────────────────────
    //  LAND OWNER FUNCTIONS
    // ─────────────────────────────────────────────────────────────

    /**
     * @notice Raise a dispute against a land token.
     * @param tokenId        The land NFT in dispute.
     * @param description    Short description of the dispute reason.
     * @param evidenceCid    Pinata IPFS CID of supporting evidence documents.
     */
    function raiseDispute(
        uint256        tokenId,
        string calldata description,
        string calldata evidenceCid
    ) external nonReentrant returns (uint256) {
        require(bytes(description).length > 0,  "LandDispute: description empty");
        require(bytes(evidenceCid).length > 0,  "LandDispute: evidence CID empty");

        uint256 disputeId = ++_nextDisputeId;

        _disputes[disputeId] = Dispute({
            disputeId       : disputeId,
            tokenId         : tokenId,
            raisedBy        : msg.sender,
            description     : description,
            evidenceIpfsCid : evidenceCid,
            status          : DisputeStatus.OPEN,
            votesFor        : 0,
            votesAgainst    : 0,
            raisedAt        : block.timestamp,
            resolvedAt      : 0
        });

        _landDisputes[tokenId].push(disputeId);
        _userDisputes[msg.sender].push(disputeId);

        emit DisputeRaised(disputeId, tokenId, msg.sender, evidenceCid, block.timestamp);
        return disputeId;
    }

    /**
     * @notice Submit additional evidence for an open dispute.
     *         Only the dispute raiser can add evidence.
     */
    function submitAdditionalEvidence(
        uint256        disputeId,
        string calldata newEvidenceCid
    ) external {
        Dispute storage d = _disputes[disputeId];
        require(d.raisedAt != 0,            "LandDispute: dispute not found");
        require(d.raisedBy == msg.sender,    "LandDispute: only dispute raiser can submit evidence");
        require(
            d.status == DisputeStatus.OPEN || d.status == DisputeStatus.VOTING,
            "LandDispute: dispute already resolved"
        );
        require(bytes(newEvidenceCid).length > 0, "LandDispute: evidence CID empty");

        d.evidenceIpfsCid = newEvidenceCid;

        emit EvidenceSubmitted(disputeId, msg.sender, newEvidenceCid, block.timestamp);
    }

    // ─────────────────────────────────────────────────────────────
    //  GOVERNMENT OFFICIAL (REGISTRAR) FUNCTIONS
    // ─────────────────────────────────────────────────────────────

    /**
     * @notice Government official casts a vote on an open dispute.
     * @param disputeId The dispute to vote on.
     * @param voteFor   true = support the dispute raiser; false = oppose.
     */
    function castVote(uint256 disputeId, bool voteFor)
        external
        onlyRole(REGISTRAR_ROLE)
        nonReentrant
    {
        Dispute storage d = _disputes[disputeId];
        require(d.raisedAt != 0,                  "LandDispute: dispute not found");
        require(
            d.status == DisputeStatus.OPEN || d.status == DisputeStatus.VOTING,
            "LandDispute: dispute already resolved"
        );
        require(!_hasVoted[disputeId][msg.sender], "LandDispute: already voted");

        _hasVoted[disputeId][msg.sender] = true;

        if (voteFor) {
            d.votesFor++;
        } else {
            d.votesAgainst++;
        }

        if (d.status == DisputeStatus.OPEN) {
            d.status = DisputeStatus.VOTING;
        }

        emit VoteCast(disputeId, msg.sender, voteFor, block.timestamp);
    }

    /**
     * @notice Resolve a dispute once quorum has been reached.
     *         Can be called by any registrar after enough votes are cast.
     */
    function resolveDispute(uint256 disputeId)
        external
        onlyRole(REGISTRAR_ROLE)
        nonReentrant
    {
        Dispute storage d = _disputes[disputeId];
        require(d.raisedAt != 0, "LandDispute: dispute not found");
        require(
            d.status == DisputeStatus.OPEN || d.status == DisputeStatus.VOTING,
            "LandDispute: already resolved"
        );

        uint256 totalVotes = d.votesFor + d.votesAgainst;
        require(totalVotes >= quorumCount, "LandDispute: quorum not reached");

        d.resolvedAt = block.timestamp;

        if (d.votesFor > d.votesAgainst) {
            d.status = DisputeStatus.RESOLVED_FOR;
        } else {
            // Tie goes against the dispute raiser
            d.status = DisputeStatus.RESOLVED_AGAINST;
        }

        emit DisputeResolved(disputeId, d.tokenId, d.status, block.timestamp);
    }

    // ─────────────────────────────────────────────────────────────
    //  ADMIN FUNCTIONS
    // ─────────────────────────────────────────────────────────────

    function updateQuorum(uint256 newQuorum) external onlyRole(DEFAULT_ADMIN_ROLE) {
        require(newQuorum > 0, "LandDispute: quorum must be >= 1");
        emit QuorumUpdated(quorumCount, newQuorum);
        quorumCount = newQuorum;
    }

    // ─────────────────────────────────────────────────────────────
    //  VIEW FUNCTIONS
    // ─────────────────────────────────────────────────────────────

    function getDispute(uint256 disputeId)
        external view
        returns (Dispute memory)
    {
        require(_disputes[disputeId].raisedAt != 0, "LandDispute: not found");
        return _disputes[disputeId];
    }

    function getDisputesByLand(uint256 tokenId)
        external view
        returns (uint256[] memory)
    {
        return _landDisputes[tokenId];
    }

    function getDisputesByUser(address user)
        external view
        returns (uint256[] memory)
    {
        return _userDisputes[user];
    }

    function hasVoted(uint256 disputeId, address registrar)
        external view
        returns (bool)
    {
        return _hasVoted[disputeId][registrar];
    }

    function totalDisputes() external view returns (uint256) {
        return _nextDisputeId;
    }
}
