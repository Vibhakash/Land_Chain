const { expect } = require("chai");
const { ethers } = require("hardhat");

describe("LandTransfer", function () {
  let landRegistry, landTransfer;
  let deployer, registrar, owner, buyer, stranger;

  const REGISTRAR_ROLE = ethers.keccak256(ethers.toUtf8Bytes("REGISTRAR_ROLE"));
  const LAND_PRICE = ethers.parseEther("0.1"); // 0.1 test MATIC

  async function registerAndApproveLand(ownerSigner, surveyNum = "SN-001") {
    await landRegistry.connect(ownerSigner).registerLand(
      surveyNum, "QmDoc", "QmImg", 1500, "[]", "Residential",
      "Karnataka", "Bangalore", "North", "Hebbal", "ipfs://meta"
    );
    const tokenId = await landRegistry.totalLands();
    await landRegistry.connect(registrar).approveLand(tokenId);
    return tokenId;
  }

  beforeEach(async function () {
    [deployer, registrar, owner, buyer, stranger] = await ethers.getSigners();

    // Deploy LandRegistry
    const LandRegistry = await ethers.getContractFactory("LandRegistry");
    landRegistry = await LandRegistry.deploy();
    await landRegistry.waitForDeployment();

    // Deploy LandTransfer
    const LandTransfer = await ethers.getContractFactory("LandTransfer");
    landTransfer = await LandTransfer.deploy(await landRegistry.getAddress());
    await landTransfer.waitForDeployment();

    // Grant roles
    await landRegistry.grantRole(REGISTRAR_ROLE, registrar.address);
    await landRegistry.grantRole(REGISTRAR_ROLE, await landTransfer.getAddress());
    await landTransfer.grantRole(REGISTRAR_ROLE, registrar.address);
  });

  // ─────────────────────────────────────────────────────────────
  //  INITIATE TRANSFER
  // ─────────────────────────────────────────────────────────────

  describe("initiateTransfer()", function () {
    it("owner can initiate a transfer after approving the contract", async function () {
      const tokenId = await registerAndApproveLand(owner);

      // Owner approves LandTransfer to move the NFT
      await landRegistry.connect(owner).approve(await landTransfer.getAddress(), tokenId);

      const tx = await landTransfer.connect(owner).initiateTransfer(tokenId, buyer.address, LAND_PRICE);
      await expect(tx).to.emit(landTransfer, "TransferInitiated");

      const transfer = await landTransfer.getTransfer(1);
      expect(transfer.seller).to.equal(owner.address);
      expect(transfer.buyer).to.equal(buyer.address);
      expect(transfer.price).to.equal(LAND_PRICE);
      expect(transfer.status).to.equal(0); // INITIATED
    });

    it("non-owner cannot initiate transfer", async function () {
      const tokenId = await registerAndApproveLand(owner);
      await landRegistry.connect(owner).approve(await landTransfer.getAddress(), tokenId);

      await expect(
        landTransfer.connect(stranger).initiateTransfer(tokenId, buyer.address, LAND_PRICE)
      ).to.be.revertedWith("LandTransfer: not the NFT owner");
    });

    it("cannot initiate if contract not approved for NFT", async function () {
      const tokenId = await registerAndApproveLand(owner);
      // No approval granted

      await expect(
        landTransfer.connect(owner).initiateTransfer(tokenId, buyer.address, LAND_PRICE)
      ).to.be.revertedWith("LandTransfer: contract not approved to transfer NFT");
    });

    it("cannot initiate if active transfer already exists", async function () {
      const tokenId = await registerAndApproveLand(owner);
      await landRegistry.connect(owner).approve(await landTransfer.getAddress(), tokenId);
      await landTransfer.connect(owner).initiateTransfer(tokenId, buyer.address, LAND_PRICE);

      await expect(
        landTransfer.connect(owner).initiateTransfer(tokenId, buyer.address, LAND_PRICE)
      ).to.be.revertedWith("LandTransfer: transfer already active for this land");
    });
  });

  // ─────────────────────────────────────────────────────────────
  //  BUYER CONFIRMS + ESCROW
  // ─────────────────────────────────────────────────────────────

  describe("buyerConfirmAndLock()", function () {
    beforeEach(async function () {
      const tokenId = await registerAndApproveLand(owner);
      await landRegistry.connect(owner).approve(await landTransfer.getAddress(), tokenId);
      await landTransfer.connect(owner).initiateTransfer(tokenId, buyer.address, LAND_PRICE);
    });

    it("buyer can lock exact MATIC as escrow", async function () {
      await expect(
        landTransfer.connect(buyer).buyerConfirmAndLock(1, { value: LAND_PRICE })
      ).to.emit(landTransfer, "EscrowLocked");

      const transfer = await landTransfer.getTransfer(1);
      expect(transfer.status).to.equal(1); // BUYER_CONFIRMED
    });

    it("buyer cannot send wrong MATIC amount", async function () {
      await expect(
        landTransfer.connect(buyer).buyerConfirmAndLock(1, { value: ethers.parseEther("0.05") })
      ).to.be.revertedWith("LandTransfer: incorrect MATIC amount sent");
    });

    it("non-buyer cannot confirm", async function () {
      await expect(
        landTransfer.connect(stranger).buyerConfirmAndLock(1, { value: LAND_PRICE })
      ).to.be.revertedWith("LandTransfer: caller is not the buyer");
    });
  });

  // ─────────────────────────────────────────────────────────────
  //  FREE TRANSFER (0 MATIC)
  // ─────────────────────────────────────────────────────────────

  describe("Free (0 MATIC) transfer", function () {
    it("buyer can confirm a gifted (0 price) transfer without sending MATIC", async function () {
      const tokenId = await registerAndApproveLand(owner, "SN-FREE");
      await landRegistry.connect(owner).approve(await landTransfer.getAddress(), tokenId);
      await landTransfer.connect(owner).initiateTransfer(tokenId, buyer.address, 0);

      await expect(
        landTransfer.connect(buyer).buyerConfirmAndLock(1, { value: 0 })
      ).to.emit(landTransfer, "EscrowLocked");
    });
  });

  // ─────────────────────────────────────────────────────────────
  //  GOV APPROVAL → TRANSFER COMPLETION
  // ─────────────────────────────────────────────────────────────

  describe("govApproveTransfer()", function () {
    let tokenId;

    beforeEach(async function () {
      tokenId = await registerAndApproveLand(owner);
      await landRegistry.connect(owner).approve(await landTransfer.getAddress(), tokenId);
      await landTransfer.connect(owner).initiateTransfer(tokenId, buyer.address, LAND_PRICE);
      await landTransfer.connect(buyer).buyerConfirmAndLock(1, { value: LAND_PRICE });
    });

    it("registrar can approve and NFT + funds are swapped atomically", async function () {
      const sellerBalanceBefore = await ethers.provider.getBalance(owner.address);

      await expect(landTransfer.connect(registrar).govApproveTransfer(1))
        .to.emit(landTransfer, "TransferCompleted");

      // NFT now owned by buyer
      expect(await landRegistry.ownerOf(tokenId)).to.equal(buyer.address);

      // Seller received MATIC
      const sellerBalanceAfter = await ethers.provider.getBalance(owner.address);
      expect(sellerBalanceAfter).to.be.greaterThan(sellerBalanceBefore);

      const transfer = await landTransfer.getTransfer(1);
      expect(transfer.status).to.equal(3); // COMPLETED
    });

    it("non-registrar cannot approve transfer", async function () {
      await expect(
        landTransfer.connect(stranger).govApproveTransfer(1)
      ).to.be.revertedWithCustomError(landTransfer, "AccessControlUnauthorizedAccount");
    });
  });

  // ─────────────────────────────────────────────────────────────
  //  CANCELLATION
  // ─────────────────────────────────────────────────────────────

  describe("cancelTransfer()", function () {
    it("owner can cancel before buyer confirms (no refund needed)", async function () {
      const tokenId = await registerAndApproveLand(owner, "SN-CANCEL");
      await landRegistry.connect(owner).approve(await landTransfer.getAddress(), tokenId);
      await landTransfer.connect(owner).initiateTransfer(tokenId, buyer.address, LAND_PRICE);

      await expect(landTransfer.connect(owner).cancelTransfer(1))
        .to.emit(landTransfer, "TransferCancelled");

      const transfer = await landTransfer.getTransfer(1);
      expect(transfer.status).to.equal(4); // CANCELLED
    });

    it("buyer gets MATIC refunded on cancellation after locking escrow", async function () {
      const tokenId = await registerAndApproveLand(owner, "SN-REFUND");
      await landRegistry.connect(owner).approve(await landTransfer.getAddress(), tokenId);
      await landTransfer.connect(owner).initiateTransfer(tokenId, buyer.address, LAND_PRICE);
      await landTransfer.connect(buyer).buyerConfirmAndLock(1, { value: LAND_PRICE });

      const buyerBalanceBefore = await ethers.provider.getBalance(buyer.address);

      const cancelTx  = await landTransfer.connect(owner).cancelTransfer(1);
      const receipt   = await cancelTx.wait();
      const gasUsed   = receipt.gasUsed * cancelTx.gasPrice;

      const buyerBalanceAfter = await ethers.provider.getBalance(buyer.address);
      // Buyer's balance should be approximately restored (minus small gas from their earlier lock tx)
      expect(buyerBalanceAfter + gasUsed).to.be.approximately(
        buyerBalanceBefore + LAND_PRICE,
        ethers.parseEther("0.01") // tolerance
      );
    });

    it("stranger cannot cancel", async function () {
      const tokenId = await registerAndApproveLand(owner, "SN-STR");
      await landRegistry.connect(owner).approve(await landTransfer.getAddress(), tokenId);
      await landTransfer.connect(owner).initiateTransfer(tokenId, buyer.address, LAND_PRICE);

      await expect(
        landTransfer.connect(stranger).cancelTransfer(1)
      ).to.be.revertedWith("LandTransfer: not a party to this transfer");
    });
  });
});
