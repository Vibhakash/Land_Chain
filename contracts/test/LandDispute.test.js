const { expect } = require("chai");
const { ethers } = require("hardhat");

describe("LandDispute", function () {
  let landDispute;
  let deployer, registrar1, registrar2, registrar3, landOwner, stranger;

  const REGISTRAR_ROLE = ethers.keccak256(ethers.toUtf8Bytes("REGISTRAR_ROLE"));
  const TOKEN_ID = 42n;
  const EVIDENCE_CID = "QmEvidenceCID1234567890abcdefgh";

  beforeEach(async function () {
    [deployer, registrar1, registrar2, registrar3, landOwner, stranger] = await ethers.getSigners();

    const LandDispute = await ethers.getContractFactory("LandDispute");
    // quorum = 2 for most tests
    landDispute = await LandDispute.deploy(2);
    await landDispute.waitForDeployment();

    await landDispute.grantRole(REGISTRAR_ROLE, registrar1.address);
    await landDispute.grantRole(REGISTRAR_ROLE, registrar2.address);
    await landDispute.grantRole(REGISTRAR_ROLE, registrar3.address);
  });

  // ─────────────────────────────────────────────────────────────
  //  RAISE DISPUTE
  // ─────────────────────────────────────────────────────────────

  describe("raiseDispute()", function () {
    it("any address can raise a dispute with evidence", async function () {
      const tx = await landDispute.connect(landOwner).raiseDispute(
        TOKEN_ID, "Boundary encroachment", EVIDENCE_CID
      );
      await expect(tx).to.emit(landDispute, "DisputeRaised");

      const dispute = await landDispute.getDispute(1);
      expect(dispute.disputeId).to.equal(1n);
      expect(dispute.tokenId).to.equal(TOKEN_ID);
      expect(dispute.raisedBy).to.equal(landOwner.address);
      expect(dispute.evidenceIpfsCid).to.equal(EVIDENCE_CID);
      expect(dispute.status).to.equal(0); // OPEN
    });

    it("cannot raise with empty description", async function () {
      await expect(
        landDispute.connect(landOwner).raiseDispute(TOKEN_ID, "", EVIDENCE_CID)
      ).to.be.revertedWith("LandDispute: description empty");
    });

    it("cannot raise with empty evidence CID", async function () {
      await expect(
        landDispute.connect(landOwner).raiseDispute(TOKEN_ID, "Some dispute", "")
      ).to.be.revertedWith("LandDispute: evidence CID empty");
    });

    it("tracks disputes by land and by user", async function () {
      await landDispute.connect(landOwner).raiseDispute(TOKEN_ID, "Dispute 1", "QmCID1");
      await landDispute.connect(landOwner).raiseDispute(TOKEN_ID, "Dispute 2", "QmCID2");

      const landDisputeIds = await landDispute.getDisputesByLand(TOKEN_ID);
      expect(landDisputeIds.length).to.equal(2);

      const userDisputeIds = await landDispute.getDisputesByUser(landOwner.address);
      expect(userDisputeIds.length).to.equal(2);
    });
  });

  // ─────────────────────────────────────────────────────────────
  //  SUBMIT EVIDENCE
  // ─────────────────────────────────────────────────────────────

  describe("submitAdditionalEvidence()", function () {
    beforeEach(async function () {
      await landDispute.connect(landOwner).raiseDispute(TOKEN_ID, "Boundary issue", EVIDENCE_CID);
    });

    it("dispute raiser can update evidence", async function () {
      const newCid = "QmNewEvidence9876543210";
      await expect(
        landDispute.connect(landOwner).submitAdditionalEvidence(1, newCid)
      ).to.emit(landDispute, "EvidenceSubmitted");

      const dispute = await landDispute.getDispute(1);
      expect(dispute.evidenceIpfsCid).to.equal(newCid);
    });

    it("non-raiser cannot submit evidence", async function () {
      await expect(
        landDispute.connect(stranger).submitAdditionalEvidence(1, "QmFakeEvidence")
      ).to.be.revertedWith("LandDispute: only dispute raiser can submit evidence");
    });
  });

  // ─────────────────────────────────────────────────────────────
  //  VOTING
  // ─────────────────────────────────────────────────────────────

  describe("castVote()", function () {
    beforeEach(async function () {
      await landDispute.connect(landOwner).raiseDispute(TOKEN_ID, "Double registration", EVIDENCE_CID);
    });

    it("registrar can vote FOR a dispute", async function () {
      await expect(landDispute.connect(registrar1).castVote(1, true))
        .to.emit(landDispute, "VoteCast");

      const dispute = await landDispute.getDispute(1);
      expect(dispute.votesFor).to.equal(1n);
      expect(dispute.status).to.equal(1); // VOTING
    });

    it("registrar can vote AGAINST a dispute", async function () {
      await landDispute.connect(registrar1).castVote(1, false);

      const dispute = await landDispute.getDispute(1);
      expect(dispute.votesAgainst).to.equal(1n);
    });

    it("registrar cannot vote twice on the same dispute", async function () {
      await landDispute.connect(registrar1).castVote(1, true);

      await expect(
        landDispute.connect(registrar1).castVote(1, false)
      ).to.be.revertedWith("LandDispute: already voted");
    });

    it("non-registrar cannot vote", async function () {
      await expect(
        landDispute.connect(stranger).castVote(1, true)
      ).to.be.revertedWithCustomError(landDispute, "AccessControlUnauthorizedAccount");
    });

    it("tracks hasVoted correctly", async function () {
      expect(await landDispute.hasVoted(1, registrar1.address)).to.be.false;
      await landDispute.connect(registrar1).castVote(1, true);
      expect(await landDispute.hasVoted(1, registrar1.address)).to.be.true;
    });
  });

  // ─────────────────────────────────────────────────────────────
  //  RESOLVE DISPUTE
  // ─────────────────────────────────────────────────────────────

  describe("resolveDispute()", function () {
    beforeEach(async function () {
      await landDispute.connect(landOwner).raiseDispute(TOKEN_ID, "Ownership fraud", EVIDENCE_CID);
    });

    it("resolves FOR when majority votes for", async function () {
      await landDispute.connect(registrar1).castVote(1, true);
      await landDispute.connect(registrar2).castVote(1, true);

      await expect(landDispute.connect(registrar3).resolveDispute(1))
        .to.emit(landDispute, "DisputeResolved");

      const dispute = await landDispute.getDispute(1);
      expect(dispute.status).to.equal(2); // RESOLVED_FOR
    });

    it("resolves AGAINST when majority votes against", async function () {
      await landDispute.connect(registrar1).castVote(1, false);
      await landDispute.connect(registrar2).castVote(1, false);
      await landDispute.connect(registrar3).castVote(1, true);

      await landDispute.connect(registrar1).resolveDispute(1);

      const dispute = await landDispute.getDispute(1);
      expect(dispute.status).to.equal(3); // RESOLVED_AGAINST
    });

    it("tie resolves AGAINST (tie goes to opposition)", async function () {
      await landDispute.connect(registrar1).castVote(1, true);
      await landDispute.connect(registrar2).castVote(1, false);

      await landDispute.connect(registrar3).resolveDispute(1);

      const dispute = await landDispute.getDispute(1);
      expect(dispute.status).to.equal(3); // RESOLVED_AGAINST (tie → against)
    });

    it("cannot resolve before quorum is reached", async function () {
      // quorum = 2, only 1 vote cast
      await landDispute.connect(registrar1).castVote(1, true);

      await expect(
        landDispute.connect(registrar2).resolveDispute(1)
      ).to.be.revertedWith("LandDispute: quorum not reached");
    });

    it("cannot resolve an already-resolved dispute", async function () {
      await landDispute.connect(registrar1).castVote(1, true);
      await landDispute.connect(registrar2).castVote(1, true);
      await landDispute.connect(registrar3).resolveDispute(1);

      await expect(
        landDispute.connect(registrar1).resolveDispute(1)
      ).to.be.revertedWith("LandDispute: already resolved");
    });

    it("only registrar can resolve", async function () {
      await landDispute.connect(registrar1).castVote(1, true);
      await landDispute.connect(registrar2).castVote(1, true);

      await expect(
        landDispute.connect(stranger).resolveDispute(1)
      ).to.be.revertedWithCustomError(landDispute, "AccessControlUnauthorizedAccount");
    });
  });

  // ─────────────────────────────────────────────────────────────
  //  QUORUM UPDATE
  // ─────────────────────────────────────────────────────────────

  describe("updateQuorum()", function () {
    it("admin can update quorum", async function () {
      await expect(landDispute.connect(deployer).updateQuorum(3))
        .to.emit(landDispute, "QuorumUpdated").withArgs(2, 3);

      expect(await landDispute.quorumCount()).to.equal(3n);
    });

    it("non-admin cannot update quorum", async function () {
      await expect(
        landDispute.connect(registrar1).updateQuorum(1)
      ).to.be.reverted;
    });
  });

  // ─────────────────────────────────────────────────────────────
  //  QUORUM = 1 (testnet default)
  // ─────────────────────────────────────────────────────────────

  describe("quorum = 1 (testnet)", function () {
    let singleQuorumDispute;

    beforeEach(async function () {
      const LandDispute = await ethers.getContractFactory("LandDispute");
      singleQuorumDispute = await LandDispute.deploy(1);
      await singleQuorumDispute.waitForDeployment();
      await singleQuorumDispute.grantRole(REGISTRAR_ROLE, registrar1.address);

      await singleQuorumDispute.connect(landOwner).raiseDispute(
        TOKEN_ID, "Quick dispute", EVIDENCE_CID
      );
    });

    it("single vote is enough to resolve with quorum = 1", async function () {
      await singleQuorumDispute.connect(registrar1).castVote(1, true);
      await singleQuorumDispute.connect(registrar1).resolveDispute(1);

      const dispute = await singleQuorumDispute.getDispute(1);
      expect(dispute.status).to.equal(2); // RESOLVED_FOR
    });
  });
});
