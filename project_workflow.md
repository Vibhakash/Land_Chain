# 🏛️ LandChain Project Workflow & Feature Guide

This document explains the core workflows, data flows, and architectures for the main features of the **LandChain** platform.

---

## 🗺️ Architectural Overview

LandChain is a decentralized land registration and management system. It bridges a modern web backend (FastAPI, MongoDB) with the Polygon blockchain for secure ownership verification, digital certificate verification, escrow transfers, and land disputes.

```mermaid
graph TD
    Client[Web Frontend / Test Suite] <--> API[FastAPI Backend]
    API <--> DB[(MongoDB Atlas)]
    API <--> Pinata[Pinata IPFS Storage]
    API <--> Web3[Polygon Amoy Blockchain]
```

---

## 🔑 1. User Authentication & Authorization

Secures all API interactions, enforcing Role-Based Access Control (RBAC) across citizens, government officials, auditors, and administrators.

### Workflow:
1. **Registration (`/api/v1/auth/register`)**:
   - The user submits their `full_name`, `email`, and `password`.
   - The backend hashes the password directly using `bcrypt` (avoiding legacy/buggy wrappers).
   - A new User document is stored in MongoDB with the default role `citizen`.
2. **Login (`/api/v1/auth/login`)**:
   - The user provides their `email` and `password`.
   - The backend validates the password hash and generates a stateless **JWT Access Token** signed with the system's `SECRET_KEY`.
3. **Authorization Check (`/api/v1/auth/me`)**:
   - Protected routes extract the JWT from the `Authorization: Bearer <token>` header.
   - Roles like `government` or `admin` are validated using FastAPI dependencies (e.g., `require_role(UserRole.government)`).

---

## 💼 2. Wallet Linking

To transact on-chain or prove ownership, citizens pair their Web3 wallet address (e.g., MetaMask) with their LandChain account.

### Workflow:
1. The user authenticates their wallet via frontend wallet providers.
2. The public address is submitted via `PATCH /api/v1/users/{id}/wallet`.
3. The backend normalizes the address to lowercase and stores it in the user's DB record. All future transactions relating to this address associate the user with their on-chain assets.

---

## 📁 3. Decentralized IPFS Storage

Sensitive documents (deeds, tax receipts) and images (land survey photos) are uploaded to IPFS to guarantee file immutability.

### Workflow:
1. **Upload (`/api/v1/documents/upload-batch`)**:
   - The client uploads files.
   - The backend proxies the files to **Pinata IPFS**.
   - Pinata returns a unique Content Identifier (CID).
2. **Gateway Retrieval**:
   - CIDs are stored in the database.
   - Gateway URLs are generated dynamically (`https://gateway.pinata.cloud/ipfs/{cid}`) so clients can securely fetch the documents.

---

## 📝 4. Land Registration Flow

This is the core flow where new land parcels are entered into the registry. LandChain uses a hybrid **Gasless Admin Wallet proxy** design so citizens don't need MATIC to register land.

```mermaid
sequenceDiagram
    autonumber
    actor Citizen
    participant Backend as FastAPI Backend
    participant IPFS as Pinata IPFS
    participant Chain as Smart Contract
    participant DB as MongoDB

    Citizen->>Backend: Submit Land Form (Docs, Area, Coordinates)
    Backend->>IPFS: Upload Land Metadata JSON (includes CIDs)
    IPFS-->>Backend: Return Metadata CID
    Backend->>Chain: admin_wallet.registerLand(survey, docCID, metadata_uri, ...)
    Chain-->>Backend: Mint NFT to Admin, Emit Event (TokenID)
    Backend->>DB: Save LandRecord (Status = PENDING, TokenID)
    Backend->>Citizen: Confirmation notification / Email sent
```

---

## ⚖️ 5. Government Review & State Machine

Every registered land parcel starts as `PENDING`. Government officials review the submitted deeds and coordinates before approving or rejecting them.

```
                  ┌───────────────┐
                  │    PENDING    │
                  └───────┬───────┘
          ┌───────────────┼───────────────┐
          ▼               ▼               ▼
   ┌─────────────┐ ┌─────────────┐ ┌─────────────┐
   │  APPROVED   │ │  REJECTED   │ │   FLAGGED   │
   └─────────────┘ └─────────────┘ └─────────────┘
```

- **Approval**: The officer calls `/land/{token_id}/approve`. The backend triggers `approveLand(token_id)` on-chain. The state transitions to `APPROVED`, and a digital ownership certificate is minted.
- **Rejection**: The officer calls `/land/{token_id}/reject` with a reason. The backend calls `rejectLand(token_id, reason)` on-chain. The state updates to `REJECTED`.
- **Flagged**: For parcels under active dispute or verification, the state transitions to `FLAGGED`.

---

## 🤝 6. Escrow Land Transfer

Allows users to buy/sell land securely. The smart contract acts as an escrow agent to guarantee that ownership is only transferred once payment is confirmed and government approval is obtained.

### Workflow:
1. **Initiate (`/api/v1/transfer/initiate`)**:
   - The seller specifies the `token_id`, the buyer's `wallet`, and the `price_wei`.
   - The backend records the pending transfer.
2. **Payment & Approval**:
   - The buyer pays the price into the escrow contract.
   - The government authority verifies stamp duties and tax compliance, then signs off (`/transfer/{id}/gov-approve`).
3. **Execution**:
   - The smart contract transfers the Land NFT to the buyer and releases the MATIC funds to the seller.

---

## 🚨 7. Dispute Resolution

If someone claims ownership of a registered land parcel or detects boundary encroachments, they can raise an official dispute.

### Workflow:
1. **Raise Dispute (`/api/v1/disputes/raise`)**:
   - Any user can submit a dispute against a `token_id` along with an IPFS CID of boundary deeds/evidence.
   - The backend calls `raiseDispute()` on the `LandDispute.sol` smart contract.
2. **Voting**:
   - Government officers and auditors review the dispute and cast votes (`castVote()`) for or against the claimant.
3. **Resolution**:
   - Once the voting period/quorum is reached, an admin calls `/disputes/{id}/resolve` to tally the votes on-chain.
   - If the dispute is resolved **FOR** the claimant, the registry status is updated accordingly.

---

## 🏦 8. Land Collateralized Loans

Approved land parcels can be used as collateral to secure bank loans.

### Workflow:
1. **Application (`/api/v1/loans/apply`)**:
   - A citizen requests a loan by specifying their `token_id` (must be `APPROVED` and free of active disputes).
   - The Land NFT is locked in the loan contract.
2. **Disbursal**:
   - The bank reviews the application and approves it. Funds are disbursed to the user.
3. **Repayment**:
   - The citizen pays off the loan amount.
   - Once fully repaid, the loan contract releases the lock and returns full ownership controls of the Land NFT back to the citizen.

---

> [!TIP]
> **Mock Mode Availability**
> When testing or developing locally without a funded wallet or active internet, set `MOCK_BLOCKCHAIN=True` in the `.env` file. This intercepts all blockchain calls and simulates instant, successful transaction receipts!
