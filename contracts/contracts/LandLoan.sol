// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import "@openzeppelin/contracts/access/AccessControl.sol";
import "@openzeppelin/contracts/security/ReentrancyGuard.sol";
import "@openzeppelin/contracts/token/ERC721/IERC721.sol";

/**
 * @title LandLoan
 * @notice Manages mortgage loans against land NFTs.
 *         The NFT is held in escrow by this contract during the loan period.
 *         Banks apply approved loans; on full repayment the NFT is released.
 */
contract LandLoan is AccessControl, ReentrancyGuard {

    // ─────────────────────────────────────────────────────────────
    //  ROLES
    // ─────────────────────────────────────────────────────────────

    bytes32 public constant BANK_ROLE      = keccak256("BANK_ROLE");
    bytes32 public constant REGISTRAR_ROLE = keccak256("REGISTRAR_ROLE");

    // ─────────────────────────────────────────────────────────────
    //  STATE
    // ─────────────────────────────────────────────────────────────

    IERC721 public immutable landRegistry;

    uint256 private _nextLoanId;

    enum LoanStatus {
        APPLIED,    // Applicant submitted request
        APPROVED,   // Bank approved the loan
        DISBURSED,  // Funds disbursed; NFT locked in escrow
        REPAID,     // Loan fully repaid; NFT returned
        DEFAULTED,  // Borrower defaulted; NFT claimed by bank
        REJECTED    // Bank rejected the application
    }

    struct Loan {
        uint256   loanId;
        uint256   tokenId;          // Land NFT in collateral
        address   borrower;
        address   lender;           // Bank wallet
        uint256   principalWei;     // Loan principal in Wei
        uint256   interestBps;      // Annual interest in basis points (100bps = 1%)
        uint256   tenureMonths;
        LoanStatus status;
        uint256   appliedAt;
        uint256   approvedAt;
        uint256   disbursedAt;
        uint256   repaidAt;
        string    rejectionReason;
    }

    /// @dev loanId → Loan
    mapping(uint256 => Loan) private _loans;

    /// @dev tokenId → active loanId (0 if none)
    mapping(uint256 => uint256) public activeLoan;

    /// @dev borrower address → list of loan IDs
    mapping(address => uint256[]) private _borrowerLoans;

    // ─────────────────────────────────────────────────────────────
    //  EVENTS
    // ─────────────────────────────────────────────────────────────

    event LoanApplied(uint256 indexed loanId, uint256 indexed tokenId, address indexed borrower, uint256 principal);
    event LoanApproved(uint256 indexed loanId, address indexed lender);
    event LoanDisbursed(uint256 indexed loanId);
    event LoanRepaid(uint256 indexed loanId, uint256 timestamp);
    event LoanDefaulted(uint256 indexed loanId, address lender);
    event LoanRejected(uint256 indexed loanId, string reason);

    // ─────────────────────────────────────────────────────────────
    //  CONSTRUCTOR
    // ─────────────────────────────────────────────────────────────

    constructor(address _landRegistry) {
        require(_landRegistry != address(0), "LandLoan: zero address");
        landRegistry = IERC721(_landRegistry);
        _grantRole(DEFAULT_ADMIN_ROLE, msg.sender);
        _grantRole(BANK_ROLE, msg.sender);
        _grantRole(REGISTRAR_ROLE, msg.sender);
    }

    // ─────────────────────────────────────────────────────────────
    //  BORROWER FUNCTIONS
    // ─────────────────────────────────────────────────────────────

    /**
     * @notice Apply for a mortgage loan against a land NFT.
     * @param tokenId       The land NFT to use as collateral.
     * @param principalWei  Requested loan amount in Wei.
     * @param interestBps   Agreed annual interest rate in basis points.
     * @param tenureMonths  Loan repayment period in months.
     */
    function applyLoan(
        uint256 tokenId,
        uint256 principalWei,
        uint256 interestBps,
        uint256 tenureMonths
    ) external returns (uint256) {
        require(landRegistry.ownerOf(tokenId) == msg.sender, "LandLoan: not the NFT owner");
        require(activeLoan[tokenId] == 0, "LandLoan: land already has an active loan");
        require(principalWei > 0, "LandLoan: principal must be > 0");
        require(tenureMonths > 0, "LandLoan: tenure must be > 0");

        uint256 loanId = ++_nextLoanId;

        _loans[loanId] = Loan({
            loanId:          loanId,
            tokenId:         tokenId,
            borrower:        msg.sender,
            lender:          address(0),
            principalWei:    principalWei,
            interestBps:     interestBps,
            tenureMonths:    tenureMonths,
            status:          LoanStatus.APPLIED,
            appliedAt:       block.timestamp,
            approvedAt:      0,
            disbursedAt:     0,
            repaidAt:        0,
            rejectionReason: ""
        });

        _borrowerLoans[msg.sender].push(loanId);

        emit LoanApplied(loanId, tokenId, msg.sender, principalWei);
        return loanId;
    }

    // ─────────────────────────────────────────────────────────────
    //  BANK FUNCTIONS
    // ─────────────────────────────────────────────────────────────

    /**
     * @notice Bank approves a loan application.
     */
    function approveLoan(uint256 loanId) external onlyRole(BANK_ROLE) {
        Loan storage loan = _loans[loanId];
        require(loan.appliedAt != 0, "LandLoan: loan not found");
        require(loan.status == LoanStatus.APPLIED, "LandLoan: not in APPLIED status");

        loan.lender     = msg.sender;
        loan.status     = LoanStatus.APPROVED;
        loan.approvedAt = block.timestamp;

        emit LoanApproved(loanId, msg.sender);
    }

    /**
     * @notice Bank marks loan as disbursed and locks the NFT in this contract.
     *         The borrower must have approved this contract as operator first.
     */
    function disburseLoan(uint256 loanId) external onlyRole(BANK_ROLE) nonReentrant {
        Loan storage loan = _loans[loanId];
        require(loan.status == LoanStatus.APPROVED, "LandLoan: not in APPROVED status");

        // Transfer NFT from borrower to this contract (escrow)
        landRegistry.transferFrom(loan.borrower, address(this), loan.tokenId);

        loan.status      = LoanStatus.DISBURSED;
        loan.disbursedAt = block.timestamp;
        activeLoan[loan.tokenId] = loanId;

        emit LoanDisbursed(loanId);
    }

    /**
     * @notice Bank records full repayment and releases the NFT back to the borrower.
     */
    function markRepaid(uint256 loanId) external onlyRole(BANK_ROLE) nonReentrant {
        Loan storage loan = _loans[loanId];
        require(loan.status == LoanStatus.DISBURSED, "LandLoan: not in DISBURSED status");

        // Return NFT to borrower
        landRegistry.transferFrom(address(this), loan.borrower, loan.tokenId);

        loan.status   = LoanStatus.REPAID;
        loan.repaidAt = block.timestamp;
        activeLoan[loan.tokenId] = 0;

        emit LoanRepaid(loanId, block.timestamp);
    }

    /**
     * @notice Bank claims the NFT upon borrower default.
     */
    function claimDefault(uint256 loanId) external onlyRole(BANK_ROLE) nonReentrant {
        Loan storage loan = _loans[loanId];
        require(loan.status == LoanStatus.DISBURSED, "LandLoan: not in DISBURSED status");

        // Transfer NFT to bank wallet
        landRegistry.transferFrom(address(this), msg.sender, loan.tokenId);

        loan.status = LoanStatus.DEFAULTED;
        activeLoan[loan.tokenId] = 0;

        emit LoanDefaulted(loanId, msg.sender);
    }

    /**
     * @notice Reject a loan application.
     */
    function rejectLoan(uint256 loanId, string calldata reason) external onlyRole(BANK_ROLE) {
        Loan storage loan = _loans[loanId];
        require(loan.appliedAt != 0, "LandLoan: loan not found");
        require(loan.status == LoanStatus.APPLIED, "LandLoan: not in APPLIED status");

        loan.status          = LoanStatus.REJECTED;
        loan.rejectionReason = reason;

        emit LoanRejected(loanId, reason);
    }

    // ─────────────────────────────────────────────────────────────
    //  VIEW FUNCTIONS
    // ─────────────────────────────────────────────────────────────

    function getLoan(uint256 loanId) external view returns (Loan memory) {
        require(_loans[loanId].appliedAt != 0, "LandLoan: not found");
        return _loans[loanId];
    }

    function getLoansByBorrower(address borrower) external view returns (uint256[] memory) {
        return _borrowerLoans[borrower];
    }

    function totalLoans() external view returns (uint256) {
        return _nextLoanId;
    }
}
