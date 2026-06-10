const { ethers } = require("hardhat");
const fs = require("fs");
const path = require("path");

/**
 * Master deployment script for LandChain contracts — with RESUME support.
 *
 * If a previous deployment partially succeeded, re-run this script and it will
 * skip already-deployed contracts (read from deployed-addresses.json) and
 * continue from where it left off.
 *
 * Deployment order:
 *   1. LandRegistry   (standalone, ERC-721 + AccessControl)
 *   2. LandTransfer   (needs LandRegistry address)
 *   3. LandDispute    (standalone, AccessControl)
 *   4. LandCertificate (standalone, AccessControl)
 */

const addressesPath = path.join(__dirname, "..", "deployed-addresses.json");

/** Load previously deployed addresses (if any) */
function loadPreviousDeployment() {
  if (fs.existsSync(addressesPath)) {
    try {
      return JSON.parse(fs.readFileSync(addressesPath, "utf8"));
    } catch (_) {}
  }
  return {};
}

/** Save / merge addresses to deployed-addresses.json */
function saveAddresses(data) {
  fs.writeFileSync(addressesPath, JSON.stringify(data, null, 2));
}

/** Verify an address is a live contract on the current network */
async function isDeployed(address) {
  if (!address || address.length < 42) return false;
  try {
    const code = await ethers.provider.getCode(address);
    return code && code !== "0x";
  } catch (_) {
    return false;
  }
}

// ─────────────────────────────────────────────────────────────────────────────

async function main() {
  const [deployer] = await ethers.getSigners();
  const network    = await ethers.provider.getNetwork();

  console.log("\n╔══════════════════════════════════════════════╗");
  console.log("║       LandChain — Contract Deployment        ║");
  console.log("╚══════════════════════════════════════════════╝\n");
  console.log(`Deployer wallet : ${deployer.address}`);
  console.log(`Network         : ${network.name}  (chainId ${network.chainId})`);

  const balance = await ethers.provider.getBalance(deployer.address);
  console.log(`Balance         : ${ethers.formatEther(balance)} MATIC\n`);

  if (balance < ethers.parseEther("0.05")) {
    console.warn("⚠️  LOW BALANCE — you need at least 0.05 MATIC per contract.");
    console.warn("   Get free test MATIC: https://faucet.polygon.technology/\n");
  }

  // Load any previously deployed addresses
  const prev = loadPreviousDeployment();
  const deployed = {
    network  : network.name,
    chainId  : Number(network.chainId),
    deployer : deployer.address,
    updatedAt: new Date().toISOString(),
    ...prev,
  };

  // ──────────────────────────────────────────────────────
  //  1. LandRegistry
  // ──────────────────────────────────────────────────────
  let registryAddress = prev.LandRegistry;
  if (await isDeployed(registryAddress)) {
    console.log(`1️⃣  LandRegistry — already deployed ✅ (${registryAddress})`);
  } else {
    console.log("1️⃣  Deploying LandRegistry...");
    const Factory = await ethers.getContractFactory("LandRegistry");
    const contract = await Factory.deploy();
    await contract.waitForDeployment();
    registryAddress = await contract.getAddress();
    console.log(`   ✅ LandRegistry deployed at: ${registryAddress}`);
    deployed.LandRegistry = registryAddress;
    saveAddresses(deployed);
  }

  // ──────────────────────────────────────────────────────
  //  2. LandTransfer
  // ──────────────────────────────────────────────────────
  let transferAddress = prev.LandTransfer;
  if (await isDeployed(transferAddress)) {
    console.log(`2️⃣  LandTransfer  — already deployed ✅ (${transferAddress})`);
  } else {
    console.log("2️⃣  Deploying LandTransfer...");
    const Factory = await ethers.getContractFactory("LandTransfer");
    const contract = await Factory.deploy(registryAddress);
    await contract.waitForDeployment();
    transferAddress = await contract.getAddress();
    console.log(`   ✅ LandTransfer deployed at: ${transferAddress}`);
    deployed.LandTransfer = transferAddress;
    saveAddresses(deployed);
  }

  // ──────────────────────────────────────────────────────
  //  3. LandDispute
  // ──────────────────────────────────────────────────────
  let disputeAddress = prev.LandDispute;
  if (await isDeployed(disputeAddress)) {
    console.log(`3️⃣  LandDispute   — already deployed ✅ (${disputeAddress})`);
  } else {
    console.log("3️⃣  Deploying LandDispute (quorum = 1)...");
    const Factory = await ethers.getContractFactory("LandDispute");
    const contract = await Factory.deploy(1);
    await contract.waitForDeployment();
    disputeAddress = await contract.getAddress();
    console.log(`   ✅ LandDispute deployed at: ${disputeAddress}`);
    deployed.LandDispute = disputeAddress;
    saveAddresses(deployed);
  }

  // ──────────────────────────────────────────────────────
  //  4. LandCertificate
  // ──────────────────────────────────────────────────────
  let certificateAddress = prev.LandCertificate;
  if (await isDeployed(certificateAddress)) {
    console.log(`4️⃣  LandCertificate — already deployed ✅ (${certificateAddress})`);
  } else {
    console.log("4️⃣  Deploying LandCertificate...");
    const Factory = await ethers.getContractFactory("LandCertificate");
    const contract = await Factory.deploy();
    await contract.waitForDeployment();
    certificateAddress = await contract.getAddress();
    console.log(`   ✅ LandCertificate deployed at: ${certificateAddress}`);
    deployed.LandCertificate = certificateAddress;
    saveAddresses(deployed);
  }

  // ──────────────────────────────────────────────────────
  //  Role Grant: REGISTRAR_ROLE on LandRegistry → LandTransfer
  // ──────────────────────────────────────────────────────
  if (!prev.roleGranted) {
    console.log("\n🔐 Granting REGISTRAR_ROLE on LandRegistry to LandTransfer...");
    const REGISTRAR_ROLE = ethers.keccak256(ethers.toUtf8Bytes("REGISTRAR_ROLE"));
    const registryContract = await ethers.getContractAt("LandRegistry", registryAddress);

    // Check if role was already granted (idempotent)
    const alreadyGranted = await registryContract.hasRole(REGISTRAR_ROLE, transferAddress);
    if (alreadyGranted) {
      console.log("   ✅ REGISTRAR_ROLE already granted — skipping.");
    } else {
      const tx = await registryContract.grantRole(REGISTRAR_ROLE, transferAddress);
      await tx.wait();
      console.log(`   ✅ REGISTRAR_ROLE granted to LandTransfer`);
    }
    deployed.roleGranted = true;
    saveAddresses(deployed);
  } else {
    console.log("\n🔐 Role grant — already done ✅");
  }

  // ──────────────────────────────────────────────────────
  //  Final save
  // ──────────────────────────────────────────────────────
  deployed.deployedAt = new Date().toISOString();
  saveAddresses(deployed);
  console.log(`\n📄 Addresses saved → ${addressesPath}`);

  // ──────────────────────────────────────────────────────
  //  Copy ABIs
  // ──────────────────────────────────────────────────────
  const allContracts = [
    { name: "LandRegistry",    artifact: "LandRegistry" },
    { name: "LandTransfer",    artifact: "LandTransfer" },
    { name: "LandDispute",     artifact: "LandDispute" },
    { name: "LandCertificate", artifact: "LandCertificate" },
  ];

  // → frontend
  const frontendAbisDir = path.join(__dirname, "..", "..", "frontend", "src", "abis");
  if (fs.existsSync(frontendAbisDir)) {
    for (const c of allContracts) {
      _copyAbi(c, frontendAbisDir, "frontend");
    }
  } else {
    console.log("\n⚠️  Frontend ABIs dir not found — skipping.");
  }

  // → backend (always; creates dir if missing)
  const backendAbisDir = path.join(__dirname, "..", "..", "backend", "app", "services", "abis");
  fs.mkdirSync(backendAbisDir, { recursive: true });
  for (const c of allContracts) {
    _copyAbi(c, backendAbisDir, "backend");
  }

  // ──────────────────────────────────────────────────────
  //  Auto-patch backend/.env
  // ──────────────────────────────────────────────────────
  const backendEnvPath = path.join(__dirname, "..", "..", "backend", ".env");
  if (fs.existsSync(backendEnvPath)) {
    let env = fs.readFileSync(backendEnvPath, "utf8");

    const patches = {
      REGISTER_CONTRACT_ADDRESS:    registryAddress,
      TRANSFER_CONTRACT_ADDRESS:    transferAddress,
      DISPUTE_CONTRACT_ADDRESS:     disputeAddress,
      CERTIFICATE_CONTRACT_ADDRESS: certificateAddress,
    };

    for (const [key, val] of Object.entries(patches)) {
      const re = new RegExp(`^(${key}=).*$`, "m");
      if (re.test(env)) {
        env = env.replace(re, `$1"${val}"`);
      } else {
        env += `\n${key}="${val}"`;
      }
    }

    fs.writeFileSync(backendEnvPath, env);
    console.log("\n✅ backend/.env patched with real contract addresses!");
  }

  // ──────────────────────────────────────────────────────
  //  Summary
  // ──────────────────────────────────────────────────────
  console.log("\n╔══════════════════════════════════════════════╗");
  console.log("║         Deployed Contract Addresses          ║");
  console.log("╚══════════════════════════════════════════════╝");
  console.log(`   LandRegistry   : ${registryAddress}`);
  console.log(`   LandTransfer   : ${transferAddress}`);
  console.log(`   LandDispute    : ${disputeAddress}`);
  console.log(`   LandCertificate: ${certificateAddress}`);
  console.log("\n📝 backend/.env — ensure these are set:");
  console.log(`   REGISTER_CONTRACT_ADDRESS="${registryAddress}"`);
  console.log(`   TRANSFER_CONTRACT_ADDRESS="${transferAddress}"`);
  console.log(`   DISPUTE_CONTRACT_ADDRESS="${disputeAddress}"`);
  console.log(`   CERTIFICATE_CONTRACT_ADDRESS="${certificateAddress}"`);
  console.log("\n📝 frontend/.env.local:");
  console.log(`   NEXT_PUBLIC_REGISTRY_ADDRESS="${registryAddress}"`);
  console.log(`   NEXT_PUBLIC_TRANSFER_ADDRESS="${transferAddress}"`);
  console.log(`   NEXT_PUBLIC_DISPUTE_ADDRESS="${disputeAddress}"`);
  console.log(`   NEXT_PUBLIC_CERTIFICATE_ADDRESS="${certificateAddress}"`);
  console.log(`   NEXT_PUBLIC_CHAIN_ID="${Number(network.chainId)}"`);
  console.log("\n✅ Deployment complete!\n");
}

// ─────────────────────────────────────────────────────────────────────────────

function _copyAbi(c, destDir, label) {
  const artifactPath = path.join(
    __dirname, "..", "artifacts", "contracts",
    `${c.name}.sol`, `${c.artifact}.json`
  );
  if (fs.existsSync(artifactPath)) {
    const artifact = JSON.parse(fs.readFileSync(artifactPath, "utf8"));
    const dest     = path.join(destDir, `${c.artifact}.json`);
    fs.writeFileSync(dest, JSON.stringify(artifact.abi, null, 2));
    console.log(`   📋 ABI → ${label}: ${c.artifact}.json`);
  }
}

// ─────────────────────────────────────────────────────────────────────────────

main()
  .then(() => process.exit(0))
  .catch((err) => {
    console.error("\n❌ Deployment failed:", err.message || err);
    console.error("\n💡 If you ran out of MATIC, top up your wallet then re-run:");
    console.error("   npx hardhat run scripts/deploy.js --network amoy");
    console.error("   (already-deployed contracts will be skipped automatically)\n");
    process.exit(1);
  });
