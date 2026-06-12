// ============================================================================
// Role Definitions
// ============================================================================

export enum UserRole {
  CITIZEN = "citizen",
  GOVERNMENT = "government",
  BANK = "bank",
  AUDITOR = "auditor",
  ADMIN = "admin",
}

export type Role = keyof typeof UserRole;

// ============================================================================
// Auth Types
// ============================================================================

export interface User {
  id: string;
  email: string;
  name: string;
  role: UserRole;
  walletAddress: string | null;
  status: "active" | "inactive" | "suspended";
  createdAt: string;
  updatedAt: string;
}

export interface AuthContextType {
  user: User | null;
  token: string | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (data: RegisterData) => Promise<void>;
  logout: () => void;
  linkWallet: (address: string) => Promise<void>;
  switchRole: (role: UserRole) => Promise<void>;
}

export interface RegisterData {
  email: string;
  password: string;
  name: string;
  role: UserRole;
  walletAddress?: string;
}

export interface LoginResponse {
  user: User;
  token: string;
  refreshToken?: string;
}

// ============================================================================
// Land Registration Types
// ============================================================================

export interface LandRecord {
  id: string;
  ownerName: string;
  area: number;
  areaUnit: "sqft" | "sqm" | "acres" | "hectares";
  location: string;
  surveyNumber: string;
  mutationNumber?: string;
  titleDeedHash: string;
  documentIPFSHash: string;
  status: "pending" | "approved" | "rejected";
  createdBy: string;
  createdAt: string;
  updatedAt: string;
  blockchainHash?: string;
}

export interface LandRegistrationRequest {
  ownerName: string;
  area: number;
  areaUnit: "sqft" | "sqm" | "acres" | "hectares";
  location: string;
  surveyNumber: string;
  mutationNumber?: string;
  documents: File[];
}

// ============================================================================
// Transfer Types
// ============================================================================

export interface TransferRequest {
  id: string;
  landId: string;
  fromUserId: string;
  toUserId: string;
  status: "pending" | "approved" | "rejected" | "completed";
  escrowAmount: number;
  paymentStatus: "pending" | "completed";
  governmentSignature?: string;
  createdAt: string;
  updatedAt: string;
}

export interface InitiateTransferData {
  landId: string;
  buyerEmail: string;
  escrowAmount: number;
}

// ============================================================================
// Loan Types
// ============================================================================

export interface LoanApplication {
  id: string;
  borrowerId: string;
  landId: string;
  loanAmount: number;
  interestRate: number;
  durationMonths: number;
  status: "pending" | "approved" | "rejected" | "active" | "completed";
  collateralHash: string;
  bankId?: string;
  createdAt: string;
  updatedAt: string;
}

export interface ApplyLoanData {
  landId: string;
  loanAmount: number;
  interestRate: number;
  durationMonths: number;
}

export interface LoanApprovalData {
  applicationId: string;
  approved: boolean;
  rejectionReason?: string;
}

// ============================================================================
// Dispute Types
// ============================================================================

export interface Dispute {
  id: string;
  title: string;
  description: string;
  relatedLandId?: string;
  relatedTransferId?: string;
  filedBy: string;
  status: "open" | "voting" | "resolved" | "closed";
  resolution?: string;
  votes?: DisputeVote[];
  createdAt: string;
  updatedAt: string;
}

export interface DisputeVote {
  id: string;
  disputeId: string;
  auditorId: string;
  vote: "support" | "against" | "neutral";
  reason?: string;
  createdAt: string;
}

export interface FileDisputeData {
  title: string;
  description: string;
  relatedLandId?: string;
  relatedTransferId?: string;
  evidence: File[];
}

// ============================================================================
// Certificate Types
// ============================================================================

export interface Certificate {
  id: string;
  landId: string;
  certificateType:
    | "ownership"
    | "transfer"
    | "loan_collateral"
    | "approval"
    | "resolution";
  issuerRole: UserRole;
  issuerName: string;
  issueDate: string;
  expiryDate?: string;
  documentHash: string;
  digitallySigned: boolean;
  signatureHash?: string;
}

// ============================================================================
// API Response Types
// ============================================================================

export interface APIResponse<T> {
  success: boolean;
  data?: T;
  error?: string;
  message?: string;
}

export interface PaginatedResponse<T> {
  success: boolean;
  data: T[];
  total: number;
  page: number;
  pageSize: number;
  totalPages: number;
}

// ============================================================================
// Permission Types
// ============================================================================

export interface Permission {
  id: string;
  name: string;
  description: string;
  resource: string;
  action: string;
}

export interface RolePermissions {
  role: UserRole;
  permissions: Permission[];
}

// ============================================================================
// Audit Log Types
// ============================================================================

export interface AuditLog {
  id: string;
  userId: string;
  userRole: UserRole;
  action: string;
  resource: string;
  resourceId: string;
  details?: Record<string, any>;
  ipAddress: string;
  timestamp: string;
}

// ============================================================================
// Wallet Types
// ============================================================================

export interface WalletConnectData {
  address: string;
  chainId: number;
  isConnected: boolean;
}

export interface SignatureVerification {
  address: string;
  message: string;
  signature: string;
}
