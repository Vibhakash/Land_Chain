import { User, UserRole, LandRecord, TransferRequest, LoanApplication, Dispute, Certificate, AuditLog } from "./types";

// ============================================================================
// Demo Users by Role
// ============================================================================

export const DEMO_CITIZENS: User[] = [
  {
    id: "citizen-1",
    email: "john.doe@landchain.com",
    name: "John Doe",
    role: UserRole.CITIZEN,
    walletAddress: "0x742d35Cc6634C0532925a3b844Bc9e7595f42000",
    status: "active",
    createdAt: "2025-01-01T10:00:00Z",
    updatedAt: "2025-01-01T10:00:00Z",
  },
  {
    id: "citizen-2",
    email: "jane.smith@landchain.com",
    name: "Jane Smith",
    role: UserRole.CITIZEN,
    walletAddress: "0x8ba1f109551bD432803012645Ac136ddd64DBA72",
    status: "active",
    createdAt: "2025-01-02T10:00:00Z",
    updatedAt: "2025-01-02T10:00:00Z",
  },
];

export const DEMO_GOVERNMENT: User = {
  id: "gov-1",
  email: "registrar@government.com",
  name: "Land Registry Authority",
  role: UserRole.GOVERNMENT,
  walletAddress: "0x9876543210123456789012345678901234567890",
  status: "active",
  createdAt: "2025-01-01T00:00:00Z",
  updatedAt: "2025-01-01T00:00:00Z",
};

export const DEMO_BANK: User = {
  id: "bank-1",
  email: "manager@bank.com",
  name: "First National Bank",
  role: UserRole.BANK,
  walletAddress: "0xAbCdEf1234567890aBcDef1234567890aBcDef12",
  status: "active",
  createdAt: "2025-01-01T00:00:00Z",
  updatedAt: "2025-01-01T00:00:00Z",
};

export const DEMO_AUDITOR: User = {
  id: "auditor-1",
  email: "auditor@independent.com",
  name: "Independent Auditor",
  role: UserRole.AUDITOR,
  walletAddress: "0x1111111111111111111111111111111111111111",
  status: "active",
  createdAt: "2025-01-01T00:00:00Z",
  updatedAt: "2025-01-01T00:00:00Z",
};

export const DEMO_ADMIN: User = {
  id: "admin-1",
  email: "admin@landchain.com",
  name: "System Administrator",
  role: UserRole.ADMIN,
  walletAddress: "0x2222222222222222222222222222222222222222",
  status: "active",
  createdAt: "2024-12-01T00:00:00Z",
  updatedAt: "2025-06-12T00:00:00Z",
};

// ============================================================================
// Demo Land Records
// ============================================================================

export const DEMO_LANDS: LandRecord[] = [
  {
    id: "land-1",
    ownerName: "John Doe",
    area: 1500,
    areaUnit: "sqft",
    location: "Downtown District, Zone A",
    surveyNumber: "SN-2025-001",
    mutationNumber: "MN-2025-001",
    titleDeedHash: "0xabc123def456",
    documentIPFSHash: "QmXxxx1111111111111111111111111111111111xx",
    status: "approved",
    createdBy: "citizen-1",
    createdAt: "2025-01-15T10:00:00Z",
    updatedAt: "2025-01-20T14:30:00Z",
    blockchainHash: "0xblock001",
  },
  {
    id: "land-2",
    ownerName: "Jane Smith",
    area: 5000,
    areaUnit: "sqft",
    location: "Suburban Area, Zone B",
    surveyNumber: "SN-2025-002",
    mutationNumber: "MN-2025-002",
    titleDeedHash: "0xdef456abc789",
    documentIPFSHash: "QmYyyy2222222222222222222222222222222222yy",
    status: "pending",
    createdBy: "citizen-2",
    createdAt: "2025-02-01T11:00:00Z",
    updatedAt: "2025-02-01T11:00:00Z",
  },
  {
    id: "land-3",
    ownerName: "John Doe",
    area: 2.5,
    areaUnit: "acres",
    location: "Rural Area, Zone C",
    surveyNumber: "SN-2025-003",
    titleDeedHash: "0x789abc123def",
    documentIPFSHash: "QmZzzz3333333333333333333333333333333333zz",
    status: "approved",
    createdBy: "citizen-1",
    createdAt: "2025-01-10T09:00:00Z",
    updatedAt: "2025-01-18T16:00:00Z",
    blockchainHash: "0xblock002",
  },
];

// ============================================================================
// Demo Transfers
// ============================================================================

export const DEMO_TRANSFERS: TransferRequest[] = [
  {
    id: "transfer-1",
    landId: "land-1",
    fromUserId: "citizen-1",
    toUserId: "citizen-2",
    status: "pending",
    escrowAmount: 250000,
    paymentStatus: "pending",
    createdAt: "2025-02-05T10:00:00Z",
    updatedAt: "2025-02-05T10:00:00Z",
  },
  {
    id: "transfer-2",
    landId: "land-3",
    fromUserId: "citizen-1",
    toUserId: "citizen-2",
    status: "approved",
    escrowAmount: 500000,
    paymentStatus: "pending",
    governmentSignature: "0xgov_sig_001",
    createdAt: "2025-02-01T14:00:00Z",
    updatedAt: "2025-02-03T10:30:00Z",
  },
];

// ============================================================================
// Demo Loans
// ============================================================================

export const DEMO_LOANS: LoanApplication[] = [
  {
    id: "loan-1",
    borrowerId: "citizen-1",
    landId: "land-1",
    loanAmount: 100000,
    interestRate: 8.5,
    durationMonths: 60,
    status: "active",
    collateralHash: "0xcoll_001",
    bankId: "bank-1",
    createdAt: "2025-01-20T10:00:00Z",
    updatedAt: "2025-02-01T09:00:00Z",
  },
  {
    id: "loan-2",
    borrowerId: "citizen-2",
    landId: "land-2",
    loanAmount: 200000,
    interestRate: 7.8,
    durationMonths: 84,
    status: "pending",
    collateralHash: "0xcoll_002",
    createdAt: "2025-02-10T11:00:00Z",
    updatedAt: "2025-02-10T11:00:00Z",
  },
];

// ============================================================================
// Demo Disputes
// ============================================================================

export const DEMO_DISPUTES: Dispute[] = [
  {
    id: "dispute-1",
    title: "Boundary Dispute - Land 1",
    description: "Boundary conflict with neighboring property",
    relatedLandId: "land-1",
    filedBy: "citizen-2",
    status: "voting",
    votes: [
      {
        id: "vote-1",
        disputeId: "dispute-1",
        auditorId: "auditor-1",
        vote: "support",
        reason: "Evidence clearly supports claimant",
        createdAt: "2025-02-08T10:00:00Z",
      },
    ],
    createdAt: "2025-02-06T09:00:00Z",
    updatedAt: "2025-02-08T10:30:00Z",
  },
  {
    id: "dispute-2",
    title: "Ownership Verification Issue",
    description: "Title deed authenticity needs verification",
    relatedLandId: "land-2",
    filedBy: "citizen-1",
    status: "open",
    createdAt: "2025-02-10T15:00:00Z",
    updatedAt: "2025-02-10T15:00:00Z",
  },
];

// ============================================================================
// Demo Certificates
// ============================================================================

export const DEMO_CERTIFICATES: Certificate[] = [
  {
    id: "cert-1",
    landId: "land-1",
    certificateType: "ownership",
    issuerRole: UserRole.GOVERNMENT,
    issuerName: "Land Registry Authority",
    issueDate: "2025-01-20T14:30:00Z",
    documentHash: "0xcert_001",
    digitallySigned: true,
    signatureHash: "0xsig_cert_001",
  },
  {
    id: "cert-2",
    landId: "land-1",
    certificateType: "loan_collateral",
    issuerRole: UserRole.BANK,
    issuerName: "First National Bank",
    issueDate: "2025-02-01T09:00:00Z",
    documentHash: "0xcert_002",
    digitallySigned: true,
    signatureHash: "0xsig_cert_002",
  },
];

// ============================================================================
// Demo Audit Logs
// ============================================================================

export const DEMO_AUDIT_LOGS: AuditLog[] = [
  {
    id: "log-1",
    userId: "citizen-1",
    userRole: UserRole.CITIZEN,
    action: "registered",
    resource: "land",
    resourceId: "land-1",
    details: { area: 1500, location: "Downtown District, Zone A" },
    ipAddress: "192.168.1.100",
    timestamp: "2025-01-15T10:00:00Z",
  },
  {
    id: "log-2",
    userId: "gov-1",
    userRole: UserRole.GOVERNMENT,
    action: "approved",
    resource: "land",
    resourceId: "land-1",
    details: { approvalReason: "All documents verified" },
    ipAddress: "192.168.1.101",
    timestamp: "2025-01-20T14:30:00Z",
  },
  {
    id: "log-3",
    userId: "bank-1",
    userRole: UserRole.BANK,
    action: "approved",
    resource: "loan",
    resourceId: "loan-1",
    details: { loanAmount: 100000, interestRate: 8.5 },
    ipAddress: "192.168.1.102",
    timestamp: "2025-02-01T09:00:00Z",
  },
];

// ============================================================================
// Demo Statistics
// ============================================================================

export const DEMO_STATS = {
  totalLands: DEMO_LANDS.length,
  approvedLands: DEMO_LANDS.filter((l) => l.status === "approved").length,
  pendingLands: DEMO_LANDS.filter((l) => l.status === "pending").length,
  totalTransfers: DEMO_TRANSFERS.length,
  completedTransfers: DEMO_TRANSFERS.filter((t) => t.status === "completed")
    .length,
  totalLoans: DEMO_LOANS.length,
  activeLoans: DEMO_LOANS.filter((l) => l.status === "active").length,
  totalDisputes: DEMO_DISPUTES.length,
  openDisputes: DEMO_DISPUTES.filter((d) => d.status === "open").length,
  totalUsers: 5,
  activeUsers: 4,
};
