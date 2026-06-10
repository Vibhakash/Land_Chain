const { expect } = require("chai");
const { ethers } = require("hardhat");

describe("LandRegistry", function () {
  let landRegistry;
  let deployer, registrar, owner, owner2, buyer;

  const REGISTRAR_ROLE = ethers.keccak256(ethers.toUtf8Bytes("REGISTRAR_ROLE"));

  // Sample land data
  const sampleLand = {
    surveyNumber  : "KA-BLR-001-2024",
    ipfsDocHash   : "QmDocHash1234567890abcdefgh",
    ipfsImageHash : "QmImgHash1234567890abcdefgh",
    areaSqFt      : 2400,
    gpsCoordinates: '[[12.9716,77.5946],[12.9720,77.5950]]',
    landType      : "Residential",
    state         : "Karnataka",
    district      : "Bangalore Urban",
    taluk         : "Bangalore North",
    village       : "Hebbal",
    tokenURI      : "ipfs://QmMetadata1234567890",
  };

  beforeEach(async function () {
    [deployer, registrar, owner, owner2, buyer] = await ethers.getSigners();

    const LandRegistry = await ethers.getContractFactory("LandRegistry");
    landRegistry = await LandRegistry.deploy();
    await landRegistry.waitForDeployment();

    // Grant REGISTRAR_ROLE to the registrar signer
    await landRegistry.grantRole(REGISTRAR_ROLE, registrar.address);
  });

  // ─────────────────────────────────────────────────────────────
  //  REGISTRATION
  // ─────────────────────────────────────────────────────────────

  describe("registerLand()", function () {
    it("should mint an NFT and set status to PENDING", async function () {
      const tx = await landRegistry.connect(owner).registerLand(
        sampleLand.surveyNumber, sampleLand.ipfsDocHash, sampleLand.ipfsImageHash,
        sampleLand.areaSqFt, sampleLand.gpsCoordinates, sampleLand.landType,
        sampleLand.state, sampleLand.district, sampleLand.taluk,
        sampleLand.village, sampleLand.tokenURI
      );

      await expect(tx).to.emit(landRegistry, "LandRegistered");

      const record = await landRegistry.getLandRecord(1);
      expect(record.status).to.equal(0); // PENDING = 0
      expect(record.surveyNumber).to.equal(sampleLand.surveyNumber);
      expect(record.registeredBy).to.equal(owner.address);
      expect(await landRegistry.ownerOf(1)).to.equal(owner.address);
    });

    it("should reject duplicate survey numbers", async function () {
      await landRegistry.connect(owner).registerLand(
        sampleLand.surveyNumber, sampleLand.ipfsDocHash, sampleLand.ipfsImageHash,
        sampleLand.areaSqFt, sampleLand.gpsCoordinates, sampleLand.landType,
        sampleLand.state, sampleLand.district, sampleLand.taluk,
        sampleLand.village, sampleLand.tokenURI
      );

      await expect(
        landRegistry.connect(owner2).registerLand(
          sampleLand.surveyNumber, "QmOtherDoc", "QmOtherImg",
          1000, "[]", "Agricultural", "Karnataka", "Mysuru", "Mysuru", "Mysuru", "ipfs://meta2"
        )
      ).to.be.revertedWith("LandRegistry: survey number already registered");
    });

    it("should reject zero area", async function () {
      await expect(
        landRegistry.connect(owner).registerLand(
          "KA-BLR-002-2024", sampleLand.ipfsDocHash, sampleLand.ipfsImageHash,
          0, sampleLand.gpsCoordinates, sampleLand.landType,
          sampleLand.state, sampleLand.district, sampleLand.taluk,
          sampleLand.village, sampleLand.tokenURI
        )
      ).to.be.revertedWith("LandRegistry: area must be > 0");
    });

    it("should track owner's land list", async function () {
      await landRegistry.connect(owner).registerLand(
        "SN-001", sampleLand.ipfsDocHash, sampleLand.ipfsImageHash, 1000,
        "[]", "Residential", "Karnataka", "Bangalore", "North", "Hebbal", "ipfs://meta1"
      );
      await landRegistry.connect(owner).registerLand(
        "SN-002", sampleLand.ipfsDocHash, sampleLand.ipfsImageHash, 2000,
        "[]", "Commercial", "Karnataka", "Bangalore", "South", "Koramangala", "ipfs://meta2"
      );

      const ownerLands = await landRegistry.getLandsByOwner(owner.address);
      expect(ownerLands.length).to.equal(2);
      expect(ownerLands[0]).to.equal(1n);
      expect(ownerLands[1]).to.equal(2n);
    });
  });

  // ─────────────────────────────────────────────────────────────
  //  APPROVAL
  // ─────────────────────────────────────────────────────────────

  describe("approveLand()", function () {
    beforeEach(async function () {
      await landRegistry.connect(owner).registerLand(
        sampleLand.surveyNumber, sampleLand.ipfsDocHash, sampleLand.ipfsImageHash,
        sampleLand.areaSqFt, sampleLand.gpsCoordinates, sampleLand.landType,
        sampleLand.state, sampleLand.district, sampleLand.taluk,
        sampleLand.village, sampleLand.tokenURI
      );
    });

    it("registrar can approve a PENDING land", async function () {
      await expect(landRegistry.connect(registrar).approveLand(1))
        .to.emit(landRegistry, "LandApproved")
        .withArgs(1n, registrar.address, await getTimestamp());

      const record = await landRegistry.getLandRecord(1);
      expect(record.status).to.equal(1); // APPROVED = 1
    });

    it("non-registrar cannot approve", async function () {
      await expect(
        landRegistry.connect(buyer).approveLand(1)
      ).to.be.revertedWithCustomError(landRegistry, "AccessControlUnauthorizedAccount");
    });

    it("cannot approve already-approved land", async function () {
      await landRegistry.connect(registrar).approveLand(1);
      await expect(
        landRegistry.connect(registrar).approveLand(1)
      ).to.be.revertedWith("LandRegistry: land not PENDING");
    });
  });

  // ─────────────────────────────────────────────────────────────
  //  REJECTION
  // ─────────────────────────────────────────────────────────────

  describe("rejectLand()", function () {
    beforeEach(async function () {
      await landRegistry.connect(owner).registerLand(
        sampleLand.surveyNumber, sampleLand.ipfsDocHash, sampleLand.ipfsImageHash,
        sampleLand.areaSqFt, sampleLand.gpsCoordinates, sampleLand.landType,
        sampleLand.state, sampleLand.district, sampleLand.taluk,
        sampleLand.village, sampleLand.tokenURI
      );
    });

    it("registrar can reject with a reason", async function () {
      await expect(landRegistry.connect(registrar).rejectLand(1, "Forged documents"))
        .to.emit(landRegistry, "LandRejected");

      const record = await landRegistry.getLandRecord(1);
      expect(record.status).to.equal(2); // REJECTED = 2
      expect(record.rejectionReason).to.equal("Forged documents");
    });
  });

  // ─────────────────────────────────────────────────────────────
  //  FLAGGING
  // ─────────────────────────────────────────────────────────────

  describe("flagLand()", function () {
    beforeEach(async function () {
      await landRegistry.connect(owner).registerLand(
        sampleLand.surveyNumber, sampleLand.ipfsDocHash, sampleLand.ipfsImageHash,
        sampleLand.areaSqFt, sampleLand.gpsCoordinates, sampleLand.landType,
        sampleLand.state, sampleLand.district, sampleLand.taluk,
        sampleLand.village, sampleLand.tokenURI
      );
      await landRegistry.connect(registrar).approveLand(1);
    });

    it("registrar can flag an approved land", async function () {
      await expect(landRegistry.connect(registrar).flagLand(1, "Suspicious activity"))
        .to.emit(landRegistry, "LandFlagged");

      const record = await landRegistry.getLandRecord(1);
      expect(record.status).to.equal(3); // FLAGGED = 3
    });
  });

  // ─────────────────────────────────────────────────────────────
  //  OWNERSHIP HISTORY
  // ─────────────────────────────────────────────────────────────

  describe("getLandHistory()", function () {
    it("should record registration as first history entry", async function () {
      await landRegistry.connect(owner).registerLand(
        sampleLand.surveyNumber, sampleLand.ipfsDocHash, sampleLand.ipfsImageHash,
        sampleLand.areaSqFt, sampleLand.gpsCoordinates, sampleLand.landType,
        sampleLand.state, sampleLand.district, sampleLand.taluk,
        sampleLand.village, sampleLand.tokenURI
      );

      const history = await landRegistry.getLandHistory(1);
      expect(history.length).to.equal(1);
      expect(history[0].previousOwner).to.equal(ethers.ZeroAddress);
      expect(history[0].newOwner).to.equal(owner.address);
      expect(history[0].recordType).to.equal("REGISTRATION");
    });
  });

  // ─────────────────────────────────────────────────────────────
  //  ACCESS CONTROL
  // ─────────────────────────────────────────────────────────────

  describe("Access Control", function () {
    it("deployer has DEFAULT_ADMIN_ROLE", async function () {
      const DEFAULT_ADMIN_ROLE = ethers.ZeroHash;
      expect(await landRegistry.hasRole(DEFAULT_ADMIN_ROLE, deployer.address)).to.be.true;
    });

    it("deployer can grant REGISTRAR_ROLE to new address", async function () {
      await landRegistry.grantRole(REGISTRAR_ROLE, owner2.address);
      expect(await landRegistry.hasRole(REGISTRAR_ROLE, owner2.address)).to.be.true;
    });

    it("non-admin cannot grant roles", async function () {
      await expect(
        landRegistry.connect(buyer).grantRole(REGISTRAR_ROLE, buyer.address)
      ).to.be.reverted;
    });
  });

  // ─────────────────────────────────────────────────────────────
  //  TOTAL LANDS
  // ─────────────────────────────────────────────────────────────

  describe("totalLands()", function () {
    it("tracks total number of registered lands", async function () {
      expect(await landRegistry.totalLands()).to.equal(0n);

      await landRegistry.connect(owner).registerLand(
        "SN-A", "docA", "imgA", 1000, "[]", "Residential", "KA", "BLR", "North", "Hebbal", "ipfs://a"
      );
      expect(await landRegistry.totalLands()).to.equal(1n);

      await landRegistry.connect(owner2).registerLand(
        "SN-B", "docB", "imgB", 2000, "[]", "Commercial", "KA", "MYS", "South", "Lal Bagh", "ipfs://b"
      );
      expect(await landRegistry.totalLands()).to.equal(2n);
    });
  });

  // helper
  async function getTimestamp() {
    const block = await ethers.provider.getBlock("latest");
    return block.timestamp;
  }
});
