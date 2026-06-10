# 🏛️ LandChain: Comprehensive Project Guide & Architecture Report

This guide provides a detailed architectural overview, technical breakdown, glossary of terms, and workflow explanation for the **LandChain** decentralized land registration platform. It describes how the system was built, why the technology stack was chosen, how the features operate for different user roles, and why these features are essential to solving real-world land registry challenges.

---

## 🎯 1. The Core Problem Statement

Traditional land registries worldwide suffer from critical vulnerabilities:
- **Centralization & Fraud**: Databases can be tampered with by corrupt actors, leading to double-selling of land or forged title deeds.
- **Opacity & Slowness**: Buying or transferring land involves heavy paperwork, manual verification, escrow fees, and weeks of delays.
- **Data Fragmentation**: Financial records (mortgages/loans), legal disputes, and physical records (survey sheets, zoning laws) live in isolated silos.
- **Insecurity**: Physical deeds are prone to destruction, theft, or wear.

**LandChain** solves these challenges by combining the speed and flexibility of a modern document database (MongoDB) with the immutable, tamper-proof security of blockchain technology (Polygon/EVM) and decentralized file storage (IPFS).

---

## 🛠️ 2. The Technology Stack & Rationale

Our selected technology stack balances high performance, secure cryptography, decentralization, and ease of development:

| Technology | Role | Why We Chose It |
| :--- | :--- | :--- |
| **Python / FastAPI** | Web API Framework | Fast development, asynchronous by default, automatic interactive documentation (Swagger UI), and strict type validation. |
| **MongoDB Atlas** | Primary Database | Flexible document schema. Allows us to store highly detailed land records (40+ metadata fields) without rigid migration tables. |
| **Beanie ODM** | MongoDB Object-Document Mapper | Integrates MongoDB seamlessly with Pydantic, providing automated schema validation and asynchronous query building. |
| **Polygon Amoy Testnet** | Blockchain Network | An EVM-compatible Layer-2 scaling network. It offers high speeds and extremely low gas fees, while benefiting from Ethereum's robust security model. |
| **Web3.py (v6)** | Web3 client wrapper | Python's standard Web3 client, enabling secure transaction building, raw signing, and smart contract event decoding. |
| **Pinata IPFS** | Decentralized Document Storage | InterPlanetary File System (IPFS) guarantees that deeds, surveys, and ownership certificates are immutable and cannot be deleted or replaced. |
| **Bcrypt** | Password Hashing | Standard cryptographic hashing function that automatically incorporates salt to prevent rainbow table attacks. |
| **JWT (JSON Web Tokens)** | Session Management | Stateless authentication tokens that reduce database lookup overhead during authenticated API calls. |

---

## 📖 3. Core Terminology Glossary

To understand how LandChain functions, it is essential to define these technical concepts:

*   **Blockchain**: A distributed, shared ledger where data is stored in blocks linked together using cryptographic hashes. Once written, the blocks cannot be modified.
*   **Smart Contract**: Self-executing code stored on the blockchain that automatically enforces contract rules once predefined conditions are met (e.g., releasing escrow funds).
*   **EVM (Ethereum Virtual Machine)**: The execution environment for smart contracts on Ethereum-compatible blockchains (like Polygon).
*   **ERC-721 (NFT)**: A token standard for non-fungible (unique) assets. Each land parcel in LandChain is minted as a unique ERC-721 token representing its unique title.
*   **IPFS (InterPlanetary File System)**: A peer-to-peer network for storing and sharing data. Instead of pointing to a server location (like URL paths), files are accessed via their cryptographic content hash.
*   **CID (Content Identifier)**: The unique cryptographic hash of a file on IPFS. If even a single pixel or character changes in a file, its CID changes completely.
*   **Gas Fees**: The execution cost paid to network miners/validators to process transactions on a blockchain.
*   **Gwei**: A tiny fraction of a cryptocurrency token (1 Gwei = $10^{-9}$ Ether/MATIC) used to measure gas prices.
*   **Escrow**: A financial arrangement where a third party (here, a smart contract) holds funds or assets until all contract terms are fulfilled.
*   **Collateral**: An asset (the Land NFT) pledged by a borrower to secure a loan. If the borrower defaults, the lender can claim the asset.

---

## 👥 4. User Roles & Personas

LandChain divides its features across four primary user roles:

### 1. Citizen (Landowner / Buyer / Seller)
*   **Why they need it**: To register land titles, transfer assets securely, get financing, and protect themselves from boundary disputes.
*   **Actions**:
    - Link MetaMask wallet address.
    - Submit land registration applications.
    - Upload deed PDFs and survey images.
    - Initiate escrow land transfers.
    - Apply for land-collateralized bank loans.
    - Raise boundary/title disputes.

### 2. Government Officer (Land Registrar)
*   **Why they need it**: To audit land records, verify deeds, check coordinates, prevent duplication, and regulate transfers.
*   **Actions**:
    - Review `PENDING` land registrations.
    - **Approve**, **Reject**, or **Flag** land records.
    - Review and approve pending escrow land transfers.

### 3. Auditor (Independent Surveyor / Legal Expert)
*   **Why they need it**: To conduct independent checks and vote on disputed land ownership.
*   **Actions**:
    - Cast votes in active land disputes.
    - Access system-wide reports and audit logs.
    - Verify digital ownership certificates.

### 4. System Administrator
*   **Why they need it**: To configure parameters, promote user roles, manage API connectivity, and monitor system health.
*   **Actions**:
    - Change user roles (e.g., promote a citizen to a government officer).
    - Access extended server health metrics and system performance metrics.
    - View global audit logs.

---

## 🏗️ 5. Step-by-Step System Workflow

The project was constructed in a layered approach, ensuring that core database models, schemas, services, API endpoints, and smart contracts are completely aligned.

```
┌────────────────────────────────────────────────────────┐
│              Layer 5: API Endpoints (11 Routers)       │
├────────────────────────────────────────────────────────┤
│              Layer 4: Blockchain & IPFS Services       │
├────────────────────────────────────────────────────────┤
│              Layer 3: Pydantic Validation Schemas      │
├────────────────────────────────────────────────────────┤
│              Layer 2: Beanie ODM & MongoDB Models      │
├────────────────────────────────────────────────────────┤
│              Layer 1: Security & JWT Foundation        │
└────────────────────────────────────────────────────────┘
```

### Layer 1: Foundation
We established the core security parameters. Direct `bcrypt` password hashing functions verify logins, and JWT helpers handle bearer token generation and expiration checks.

### Layer 2: Beanie ODM Models
We created database documents mapping out the entire system:
- **User Record**: Stores credentials, roles, active status, and linked wallet addresses.
- **Land Record**: Models over 40 fields covering physical properties (survey number, soil type, crop details, building levels, coordinates), ownership records, mortgage statuses, legal mutation statuses, and IPFS document attachments.
- **Dispute Record**: Houses dispute descriptions, linked evidence CIDs, on-chain dispute IDs, and resolution outcomes.
- **Transfer Record**: Manages escrow states, pricing in Wei, buyer/seller addresses, and cancellation flows.

### Layer 3: Schemas
We built Pydantic models for incoming payload validation (e.g., `LandRegisterRequest`) and outgoing serialized JSON formatting (`LandOut`). These models ensure database field names remain hidden and all outputs are clean and standardized.

### Layer 4: Blockchain & IPFS Services
- **Pinata IPFS**: Connects securely to the Pinata gateway to upload files (deed PDFs, images) and land metadata JSON.
- **Blockchain Bridge**: Initiates contact with the Polygon RPC node using Web3.py. To bypass network volatility and wallet depletion during testing, a `MOCK_BLOCKCHAIN` option intercepts transactions, estimates gas, and generates mock receipts instantly.

### Layer 5: API Endpoints
We built 11 functional routers for auth, users, land, transfers, documents, notifications, disputes, certificates, loans, admin stats, and csv reports.

---

## 🔄 6. Detailed Feature Workflows

### 1. Gasless Land Registration Workflow
In traditional Web3 apps, users must purchase crypto tokens to pay gas fees. LandChain uses a **Gasless Proxy** design where the government admin wallet pays the transaction fee on behalf of the citizen.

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

1. **Upload JSON**: The backend uploads the land attributes and document CIDs as a single JSON file to Pinata IPFS.
2. **On-Chain Register**: The backend invokes `registerLand()` on-chain using the `ADMIN_PRIVATE_KEY` configured in the backend environment.
3. **NFT Mint**: The contract mints a unique Land NFT, emits a `LandRegistered` event, and return transaction details.
4. **Local DB Sync**: The backend decodes the transaction receipt to fetch the unique `tokenId` and writes it, along with the IPFS Metadata CID, to the local MongoDB database.

---

### 2. Escrow Land Transfer Workflow
Secures peer-to-peer sales by preventing double-selling. Ownership only transfers when money is deposited and government oversight approves.

```mermaid
sequenceDiagram
    autonumber
    actor Seller
    actor Buyer
    participant Backend as FastAPI Backend
    participant Escrow as Escrow Smart Contract

    Seller->>Backend: Initiate Transfer (TokenID, Buyer, Price)
    Backend->>Escrow: Create Escrow Record (transferId)
    Buyer->>Escrow: Deposit Price in Wei
    Note over Escrow: Funds Locked in Escrow
    Note over Backend: Government Officer approves transfer
    Backend->>Escrow: Release Escrow (gov_approve)
    Escrow-->>Buyer: Transfer Land NFT
    Escrow-->>Seller: Disburse Ether / MATIC
```

1. **Initiate**: The seller calls `POST /api/v1/transfer/initiate`. The transfer status is marked as `PENDING`.
2. **Escrow Lock**: The buyer deposits the required MATIC into the escrow contract. The funds are held securely on-chain.
3. **Oversight Approval**: A government officer calls `/gov-approve` after reviewing tax and legal compliance.
4. **On-Chain Release**: The smart contract transfers the Land NFT directly to the buyer's address, releases the funds to the seller, and updates the local database state to `COMPLETED`.

---

### 3. Land Dispute Voting & Resolution
If ownership is contested, the platform relies on decentralization to achieve a fair outcome.

1. **Raise**: A dispute is raised via the backend. The backend admin wallet invokes `raiseDispute(tokenId, description, evidenceCID)` on the dispute smart contract. The parcel status changes to `FLAGGED` to prevent any transfers during active litigation.
2. **Voting**: Government officials and auditors cast votes on-chain for the seller or the claimant.
3. **Resolution**: Once the quorum is reached, an official invokes `/resolve`. The dispute smart contract tallies the votes and resolves the case. The local database updates the land status to reflect the resolved state.

---

### 4. Land-Collateralized Loans
Citizens can unlock liquidity from their real estate assets without paperwork.

1. **Lock Collateral**: A citizen applies for a bank loan. If approved, the Land NFT is transferred into the loan smart contract escrow.
2. **Disbursal**: The bank releases the loan amount to the citizen.
3. **Unlock**: The citizen pays installments. Once the loan balance hits zero, the loan smart contract automatically triggers an NFT transfer back to the citizen's wallet address. If the citizen defaults, the bank can execute foreclosure and claim ownership of the NFT.

---

### 5. Notification Delivery System (Email & SMS)
To keep users informed of critical status changes on-chain and in the database, LandChain is integrated with a dual-channel notification system sending alerts through **Email** and **SMS (Twilio)**.

#### 📣 Key Triggers
1. **Land Registration**: Sent when a citizen registers land. Status is set to `PENDING`.
2. **Review Updates**: Sent when a government registrar marks a parcel as `APPROVED` or `REJECTED`.
3. **Escrow Transfers**: Sent upon transfer initiation, buyer deposit locking, government release approval, or cancellation.
4. **Dispute Updates**: Sent when a dispute raised on a parcel is resolved on-chain.

#### 🔧 Technology Stack & Configuration
- **Email Delivery (aiosmtplib)**: Non-blocking SMTP library sending clean HTML emails (e.g., using Gmail SMTP server).
- **SMS Delivery (Twilio REST API)**: Bypasses the heavy Twilio SDK dependency by sending direct asynchronous HTTP POST requests to the Twilio REST endpoint using `httpx`.

#### 🔑 Configuration Requirements (.env / System Configuration)
To enable notifications, the system administrator must supply the following environment variables:
```env
# Email Configuration
EMAIL_HOST="smtp.gmail.com"
EMAIL_PORT="587"
EMAIL_USER="your-email@gmail.com"
EMAIL_PASSWORD="your-smtp-app-password"

# Twilio SMS Configuration
TWILIO_ACCOUNT_SID="ACXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX"
TWILIO_AUTH_TOKEN="your-twilio-auth-token"
TWILIO_PHONE_NUMBER="+15551234567"
```

#### 📝 User Profile Requirements (Details a User Must Provide)
For the system to deliver alerts successfully, users must configure the following profile details:
1. **Email Address (`email`)**: Must be a valid, active email address conforming to standard email validation (e.g., `user@example.com`).
2. **Phone Number (`phone_number`)**: Must be provided in **E.164 international format** (e.g., `+919876543210` or `+14155552671`), including the leading `+` and country code. If phone number is omitted, the system falls back gracefully to email-only notifications.

---

## 🔒 6. Role-Based Access Control (RBAC) Interface & Input Matrix

This matrix details the API interfaces, authorized roles, and the precise inputs (parameters, headers, and body details) that must be provided for each action.

### 🔑 Authentication & Users

| Interface | Authorized Roles | Required Headers | Path Parameters | Request Body / Query Params (Details) |
| :--- | :--- | :--- | :--- | :--- |
| **POST** `/api/v1/auth/register` | Public (Anyone) | *None* | *None* | **Body (JSON)**:<br>- `full_name` (str, 2-100 chars)<br>- `email` (valid EmailStr)<br>- `password` (str, min 8 chars)<br>- `phone_number` (optional E.164 str, e.g. `+919876543210`) |
| **POST** `/api/v1/auth/login` | Public (Anyone) | *None* | *None* | **Body (JSON)**:<br>- `email` (valid EmailStr)<br>- `password` (str) |
| **GET** `/api/v1/auth/me` | Any Authenticated | `Authorization: Bearer <JWT>` | *None* | *None* |
| **GET** `/api/v1/users/` | `admin` | `Authorization: Bearer <JWT>` | *None* | *None* |
| **PATCH** `/api/v1/users/{user_id}/role` | `admin` | `Authorization: Bearer <JWT>` | `user_id` (str) | **Body (JSON)**:<br>- `role` (str enum: `citizen`, `government`, `bank`, `auditor`, `admin`) |
| **PATCH** `/api/v1/users/{user_id}/wallet` | User Owner / `admin` | `Authorization: Bearer <JWT>` | `user_id` (str) | **Query Parameter**:<br>- `wallet_address` (str, 42-char hex starting with `0x`) |

### 📝 Land Registration & Review

| Interface | Authorized Roles | Required Headers | Path Parameters | Request Body / Query Params (Details) |
| :--- | :--- | :--- | :--- | :--- |
| **POST** `/api/v1/land/register` | `citizen`, `admin` | `Authorization: Bearer <JWT>` | *None* | **Body (JSON)**:<br>- `survey_number` (str, unique)<br>- `total_area` (float)<br>- `measurement_unit` (str: `sqft`, `sqm`, `acres`, etc.)<br>- `document_cids` (list of str CIDs)<br>- `image_cids` (list of str CIDs)<br>- `owner_wallet` (str, hex address)<br>- `owner_full_name` (str)<br>- `owner_national_id` (str)<br>- `owner_contact` (str)<br>- `owner_email` (str)<br>- `gps_coordinates` (str, JSON format)<br>- `full_address` (str)<br>- `pincode` (str)<br>- `ownership_type` (str: `Sole`, `Joint`) |
| **GET** `/api/v1/land/` | Public (Anyone) | *None* | *None* | **Query Params (Optional)**:<br>- `status` (str enum: `PENDING`, `APPROVED`, `REJECTED`, `FLAGGED`) |
| **GET** `/api/v1/land/{token_id}` | Public (Anyone) | *None* | `token_id` (int) | *None* |
| **GET** `/api/v1/land/my` | Any Authenticated | `Authorization: Bearer <JWT>` | *None* | *None* (Fetches lands matching token holder's linked wallet) |
| **POST** `/api/v1/land/{token_id}/approve` | `government`, `admin` | `Authorization: Bearer <JWT>` | `token_id` (int) | *None* (Mints certificate & updates blockchain registry) |
| **POST** `/api/v1/land/{token_id}/reject` | `government`, `admin` | `Authorization: Bearer <JWT>` | `token_id` (int) | **Body (JSON)**:<br>- `reason` (str, rejection justification) |
| **POST** `/api/v1/land/{token_id}/flag` | `government`, `admin` | `Authorization: Bearer <JWT>` | `token_id` (int) | **Body (JSON)**:<br>- `reason` (str, flag justification) |

### 🤝 Escrow Transfers & Disputes

| Interface | Authorized Roles | Required Headers | Path Parameters | Request Body / Query Params (Details) |
| :--- | :--- | :--- | :--- | :--- |
| **POST** `/api/v1/transfer/initiate` | Seller `citizen` | `Authorization: Bearer <JWT>` | *None* | **Body (JSON)**:<br>- `token_id` (int, NFT token ID)<br>- `to_wallet` (str, buyer address)<br>- `price_wei` (str, price in wei) |
| **PATCH** `/api/v1/transfer/{id}/set-on-chain-id` | Buyer `citizen` | `Authorization: Bearer <JWT>` | `id` (DB ID) | **Query Parameter**:<br>- `on_chain_transfer_id` (int, returned from MetaMask transaction) |
| **POST** `/api/v1/transfer/{id}/gov-approve` | `government`, `admin` | `Authorization: Bearer <JWT>` | `id` (DB ID) | *None* (Approves escrow release on-chain) |
| **POST** `/api/v1/transfer/{id}/cancel` | Seller / `admin` | `Authorization: Bearer <JWT>` | `id` (DB ID) | *None* |
| **POST** `/api/v1/disputes/raise` | Any Authenticated | `Authorization: Bearer <JWT>` | *None* | **Body (JSON)**:<br>- `token_id` (int)<br>- `description` (str)<br>- `evidence_ipfs_cid` (str)<br>- `raised_by_wallet` (str) |
| **POST** `/api/v1/disputes/{id}/vote` | `government`, `auditor`, `admin` | `Authorization: Bearer <JWT>` | `id` (DB ID) | **Body (JSON)**:<br>- `vote_for` (bool, true=support dispute, false=oppose) |
| **POST** `/api/v1/disputes/{id}/resolve` | `government`, `admin` | `Authorization: Bearer <JWT>` | `id` (DB ID) | *None* (Triggers on-chain vote counting & resolves dispute) |

### 🏦 Loans, Reports & Documents

| Interface | Authorized Roles | Required Headers | Path Parameters | Request Body / Query Params (Details) |
| :--- | :--- | :--- | :--- | :--- |
| **POST** `/api/v1/loans/apply` | Owner `citizen` | `Authorization: Bearer <JWT>` | *None* | **Body (JSON)**:<br>- `token_id` (int)<br>- `bank_name` (str)<br>- `loan_amount` (float)<br>- `interest_rate` (float)<br>- `tenure_months` (int)<br>- `purpose` (str) |
| **POST** `/api/v1/loans/{id}/approve` | `bank`, `admin` | `Authorization: Bearer <JWT>` | `id` (DB ID) | *None* |
| **POST** `/api/v1/documents/upload` | Any Authenticated | `Authorization: Bearer <JWT>` | *None* | **Form-Data (File)**:<br>- `file` (binary payload) |
| **POST** `/api/v1/documents/upload-batch` | Any Authenticated | `Authorization: Bearer <JWT>` | *None* | **Form-Data (Files)**:<br>- `files` (list of binary payloads, max 20) |
| **GET** `/api/v1/reports/lands.csv` | `admin`, `auditor` | `Authorization: Bearer <JWT>` | *None* | *None* (Returns CSV binary export of land registry) |
| **GET** `/api/v1/reports/summary` | `admin`, `auditor`, `government` | `Authorization: Bearer <JWT>` | *None* | *None* |


