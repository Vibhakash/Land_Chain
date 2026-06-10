# 🛠️ Step-by-Step Setup Instructions & Requirements

This document outlines the absolutely free, production-friendly tools required for the project and step-by-step instructions on how to get the necessary API keys and set up the environment.

## Phase 1: Backend Setup (FastAPI & Database)

### 1. MongoDB Atlas Setup (Cloud Database)
We are using MongoDB Atlas as it seamlessly transitions from local development to cloud production.
1. Go to [MongoDB Atlas](https://www.mongodb.com/cloud/atlas/register) and create a free account.
2. Build a Database: Select the **FREE Shared Tier (M0 Cluster)**. Choose AWS, Google Cloud, or Azure (doesn't matter which) and pick a region close to you.
3. Security Quickstart:
   - **Username & Password:** Create a database user (e.g., username `admin`, and auto-generate or create a secure password). *Save this password.*
   - **Network Access:** In the IP Access List, click "Add My Current IP Address" (or for easier access during dev, choose "Allow Access from Anywhere" `0.0.0.0/0`, though you can lock it down later).
4. Get Connection String: 
   - Click "Database" in the left sidebar, then click "Connect" on your cluster.
   - Choose "Drivers" (Python, select version).
   - Copy the connection string. It will look something like this:
     `mongodb+srv://admin:<password>@cluster0.xxxxx.mongodb.net/?retryWrites=true&w=majority`
   - Replace `<password>` with the password you created in step 3. Make sure to specify a database name before the `?`, like `...mongodb.net/land_registry?retryWrites...`

### 2. Email Notifications Setup (Brevo / Sendinblue or Gmail)
We need an SMTP server to send emails for free.
**Using Gmail (Quickest):**
1. Go to your Google Account -> Security.
2. Enable 2-Step Verification.
3. Go to "App Passwords" and generate a new password for "Mail". Keep this 16-character password safe.
4. Your SMTP Config: Host = `smtp.gmail.com`, Port = `465` or `587`, Username = your email, Password = App Password.

**Using Brevo (Better for Production):**
1. Sign up at [Brevo.com](https://www.brevo.com/) (Free tier allows 300 emails/day).
2. Go to your Account name top right -> SMTP & API.
3. Under the "SMTP" tab, copy the server, port, login, and generate an SMTP Key.

### 3. Initialize Python Environment
1. Open terminal in the `Blockchain_lang_registration` folder.
2. Install Python 3.10+ if you haven't already.
3. Create a virtual environment:
   ```bash
   python -m venv venv
   # Activate it on Windows:
   venv\Scripts\activate
   ```

---

## Phase 2: Blockchain & Storage Setup

### 1. Pinata (IPFS Storage)
1. Go to [Pinata.cloud](https://www.pinata.cloud/) and create a free account.
2. Go to the "API Keys" section.
3. Click "New Key", give it Admin privileges, and copy the **API Key** and **API Secret**. You will need these in the backend.

### 2. Polygon Amoy RPC Endpoint (Alchemy)
To interact with the Polygon blockchain for free:
1. Go to [Alchemy.com](https://www.alchemy.com/) and sign up.
2. Click "Apps" -> "Create new app".
3. Name it "Land Registry", select Chain = `Polygon`, Network = `Polygon Amoy`.
4. Click on your created App, then "API Key". Copy the **HTTPS URL**. It looks like: `https://polygon-amoy.g.alchemy.com/v2/YOUR_API_KEY`.

### 3. Get Test MATIC (For Free Gas)
1. Create a fresh account/wallet in MetaMask just for development. Go to account details and copy the **Private Key** (NEVER share this publicly).
2. Go to the [Polygon Amoy Faucet](https://faucet.polygon.technology/).
3. Paste your wallet address and request test MATIC. You need this to deploy contracts.

---

## Example Backend `.env` File
When we start building the backend, you will create a `.env` file inside the `backend/` folder that looks like this:

```env
# Database (MongoDB Atlas)
MONGODB_URL="mongodb+srv://admin:your_password@cluster0.xxxxx.mongodb.net/land_registry?retryWrites=true&w=majority"

# Security
SECRET_KEY="your-super-secret-jwt-key"  # Can be generated using `openssl rand -hex 32`
ACCESS_TOKEN_EXPIRE_MINUTES=1440

# Email (SMTP)
EMAIL_HOST="smtp.gmail.com"
EMAIL_PORT=587
EMAIL_USER="your-email@gmail.com"
EMAIL_PASSWORD="your-app-password"

# Pinata IPFS
PINATA_API_KEY="your-pinata-api-key"
PINATA_SECRET_API_KEY="your-pinata-secret-key"

# Blockchain
ALCHEMY_URL="https://polygon-amoy.g.alchemy.com/v2/your-key"
ADMIN_PRIVATE_KEY="your-metamask-private-key-for-admin-registrar"
REGISTER_CONTRACT_ADDRESS="Will fill this after deploying contract"
TRANSFER_CONTRACT_ADDRESS="Will fill this after deploying contract"
```

## Phase 3: Getting Smart Contract Addresses
Currently, your `backend\.env` has placeholders for `REGISTER_CONTRACT_ADDRESS` and `TRANSFER_CONTRACT_ADDRESS`.
Because the smart contract files and deployment configuration haven't been written yet, we can't deploy them right now. 
Once the smart contracts (`LandRegistry.sol` and `LandTransfer.sol`), configuration (`hardhat.config.js`), and deployment script (`deploy.js`) are created, follow these steps to obtain and fill in the missing addresses:

1. Open your terminal and navigate to the `contracts` directory:
   ```bash
   cd contracts
   ```
2. Install the necessary dependencies (if not done yet):
   ```bash
   npm install
   ```
3. Run the deployment script to the Polygon Amoy Testnet:
   ```bash
   npx hardhat run scripts/deploy.js --network amoy
   ```
4. The terminal output will show the deployed addresses. It will look something like this:
   ```text
   LandRegistry deployed to: 0x123abc...
   LandTransfer deployed to: 0x456def...
   ```
5. Copy these addresses.
6. Open your `backend\.env` file and replace the placeholders:
   ```env
   REGISTER_CONTRACT_ADDRESS="0x123abc..."
   TRANSFER_CONTRACT_ADDRESS="0x456def..."
   ```
