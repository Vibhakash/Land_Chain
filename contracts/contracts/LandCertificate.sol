// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import "@openzeppelin/contracts/access/AccessControl.sol";

/**
 * @title LandCertificate
 * @notice Issues and verifies on-chain digital certificates for approved land.
 *         Certificate PDF is stored on IPFS; its CID is anchored on-chain.
 *         A QR code in the PDF links back to this contract's verifyCertificate().
 */
contract LandCertificate is AccessControl {

    // ─────────────────────────────────────────────────────────────
    //  ROLES
    // ─────────────────────────────────────────────────────────────

    bytes32 public constant REGISTRAR_ROLE = keccak256("REGISTRAR_ROLE");

    // ─────────────────────────────────────────────────────────────
    //  STATE
    // ─────────────────────────────────────────────────────────────

    struct Certificate {
        uint256 tokenId;
        string  pdfIpfsCid;        // Pinata CID of the generated certificate PDF
        string  metadataIpfsCid;   // Optional: JSON metadata CID
        address issuedBy;          // Government official wallet
        uint256 issuedAt;
        bool    isValid;           // false after revocation
        string  revocationReason;
    }

    /// @dev tokenId → certificate
    mapping(uint256 => Certificate) private _certificates;

    // ─────────────────────────────────────────────────────────────
    //  EVENTS
    // ─────────────────────────────────────────────────────────────

    event CertificateIssued(
        uint256 indexed tokenId,
        address indexed issuedBy,
        string          pdfIpfsCid,
        uint256         timestamp
    );
    event CertificateRevoked(
        uint256 indexed tokenId,
        address indexed revokedBy,
        string          reason,
        uint256         timestamp
    );
    event CertificateReissued(
        uint256 indexed tokenId,
        address indexed issuedBy,
        string          newPdfIpfsCid,
        uint256         timestamp
    );

    // ─────────────────────────────────────────────────────────────
    //  CONSTRUCTOR
    // ─────────────────────────────────────────────────────────────

    constructor() {
        _grantRole(DEFAULT_ADMIN_ROLE, msg.sender);
        _grantRole(REGISTRAR_ROLE, msg.sender);
    }

    // ─────────────────────────────────────────────────────────────
    //  GOVERNMENT OFFICIAL (REGISTRAR) FUNCTIONS
    // ─────────────────────────────────────────────────────────────

    /**
     * @notice Issue a digital certificate for a land parcel.
     * @param tokenId         The ERC-721 token ID of the land.
     * @param pdfIpfsCid      Pinata IPFS CID of the certificate PDF.
     * @param metadataIpfsCid Optional additional metadata CID (pass "" if none).
     */
    function issueCertificate(
        uint256        tokenId,
        string calldata pdfIpfsCid,
        string calldata metadataIpfsCid
    ) external onlyRole(REGISTRAR_ROLE) {
        require(bytes(pdfIpfsCid).length > 0,             "LandCertificate: PDF CID empty");
        require(!_certificates[tokenId].isValid,           "LandCertificate: valid certificate exists; revoke first");

        _certificates[tokenId] = Certificate({
            tokenId           : tokenId,
            pdfIpfsCid        : pdfIpfsCid,
            metadataIpfsCid   : metadataIpfsCid,
            issuedBy          : msg.sender,
            issuedAt          : block.timestamp,
            isValid           : true,
            revocationReason  : ""
        });

        emit CertificateIssued(tokenId, msg.sender, pdfIpfsCid, block.timestamp);
    }

    /**
     * @notice Revoke an existing certificate (e.g., on ownership transfer or dispute).
     */
    function revokeCertificate(uint256 tokenId, string calldata reason)
        external
        onlyRole(REGISTRAR_ROLE)
    {
        require(_certificates[tokenId].issuedAt != 0, "LandCertificate: certificate not found");
        require(_certificates[tokenId].isValid,       "LandCertificate: already revoked");

        _certificates[tokenId].isValid = false;
        _certificates[tokenId].revocationReason = reason;

        emit CertificateRevoked(tokenId, msg.sender, reason, block.timestamp);
    }

    /**
     * @notice Reissue a certificate (e.g., after a successful transfer).
     *         Revokes the old one and issues a new one atomically.
     */
    function reissueCertificate(
        uint256        tokenId,
        string calldata newPdfIpfsCid,
        string calldata metadataIpfsCid
    ) external onlyRole(REGISTRAR_ROLE) {
        require(bytes(newPdfIpfsCid).length > 0, "LandCertificate: PDF CID empty");

        // Revoke old if it existed and was valid
        if (_certificates[tokenId].issuedAt != 0 && _certificates[tokenId].isValid) {
            _certificates[tokenId].isValid = false;
            emit CertificateRevoked(tokenId, msg.sender, "Reissued after transfer", block.timestamp);
        }

        _certificates[tokenId] = Certificate({
            tokenId          : tokenId,
            pdfIpfsCid       : newPdfIpfsCid,
            metadataIpfsCid  : metadataIpfsCid,
            issuedBy         : msg.sender,
            issuedAt         : block.timestamp,
            isValid          : true,
            revocationReason : ""
        });

        emit CertificateReissued(tokenId, msg.sender, newPdfIpfsCid, block.timestamp);
    }

    // ─────────────────────────────────────────────────────────────
    //  VIEW FUNCTIONS  (public — for QR code scan verification)
    // ─────────────────────────────────────────────────────────────

    /**
     * @notice Verify a certificate's authenticity on-chain.
     * @return isValid       Whether the certificate is currently valid.
     * @return pdfIpfsCid    IPFS CID of the certificate PDF.
     * @return issuedBy      Government official wallet that issued it.
     * @return issuedAt      Unix timestamp of issuance.
     * @return revocationReason If revoked, the reason; empty string if still valid.
     */
    function verifyCertificate(uint256 tokenId)
        external view
        returns (
            bool    isValid,
            string memory pdfIpfsCid,
            address issuedBy,
            uint256 issuedAt,
            string memory revocationReason
        )
    {
        Certificate storage cert = _certificates[tokenId];
        return (
            cert.isValid,
            cert.pdfIpfsCid,
            cert.issuedBy,
            cert.issuedAt,
            cert.revocationReason
        );
    }

    function getCertificate(uint256 tokenId)
        external view
        returns (Certificate memory)
    {
        require(_certificates[tokenId].issuedAt != 0, "LandCertificate: not found");
        return _certificates[tokenId];
    }

    function isCertificateValid(uint256 tokenId) external view returns (bool) {
        return _certificates[tokenId].isValid;
    }
}
