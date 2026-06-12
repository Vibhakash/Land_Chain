import { UserRole, Permission, RolePermissions } from "./types";

// ============================================================================
// Backend Configuration
// ============================================================================

export const BACKEND_URL =
  process.env.NEXT_PUBLIC_BACKEND_URL || "http://localhost:8000";
export const API_BASE_URL = `${BACKEND_URL}/api`;
export const DEMO_MODE =
  process.env.NEXT_PUBLIC_DEMO_MODE === "true" ? true : false;

// ============================================================================
// Role Descriptions
// ============================================================================

export const ROLE_DESCRIPTIONS: Record<UserRole, string> = {
  [UserRole.CITIZEN]:
    "Landowner, buyer, or seller managing land ownership and transfers",
  [UserRole.GOVERNMENT]: "Registry authority approving registrations and transfers",
  [UserRole.BANK]: "Lending institution managing collateralized loans",
  [UserRole.AUDITOR]: "Independent authority reviewing logs and voting on disputes",
  [UserRole.ADMIN]: "Superuser managing roles, users, and system configurations",
};

// ============================================================================
// Permissions Matrix
// ============================================================================

const PERMISSIONS: Record<UserRole, string[]> = {
  [UserRole.CITIZEN]: [
    "land:read:own",
    "land:create",
    "transfer:create",
    "transfer:read:own",
    "loan:apply",
    "loan:read:own",
    "certificate:read:own",
    "dispute:file",
    "wallet:link",
    "profile:read",
    "profile:update",
  ],
  [UserRole.GOVERNMENT]: [
    "land:read:all",
    "land:approve",
    "transfer:read:all",
    "transfer:approve",
    "transfer:sign",
    "user:read:all",
    "user:manage",
    "dispute:read:all",
    "dispute:oversight",
    "certificate:create",
    "audit:read",
  ],
  [UserRole.BANK]: [
    "loan:read:all",
    "loan:approve",
    "loan:manage",
    "land:read:all",
    "user:read:all",
    "certificate:read:all",
    "report:generate",
  ],
  [UserRole.AUDITOR]: [
    "dispute:read:all",
    "dispute:vote",
    "audit:read:all",
    "transaction:read:all",
    "compliance:report",
  ],
  [UserRole.ADMIN]: [
    // Admin has all permissions
    "*",
  ],
};

export function hasPermission(role: UserRole, permission: string): boolean {
  const rolePermissions = PERMISSIONS[role];
  if (!rolePermissions) return false;
  if (rolePermissions.includes("*")) return true;
  return rolePermissions.includes(permission);
}

export function canAccess(role: UserRole, resource: string): boolean {
  return hasPermission(role, `${resource}:read`);
}

// ============================================================================
// Route Access Control
// ============================================================================

export const ROLE_ROUTES: Record<UserRole, string[]> = {
  [UserRole.CITIZEN]: [
    "/dashboard/citizen",
    "/dashboard/citizen/land-ownership",
    "/dashboard/citizen/register-land",
    "/dashboard/citizen/my-transfers",
    "/dashboard/citizen/initiate-transfer",
    "/dashboard/citizen/my-loans",
    "/dashboard/citizen/apply-loan",
    "/dashboard/citizen/my-certificates",
    "/dashboard/citizen/my-disputes",
    "/dashboard/citizen/wallet-info",
  ],
  [UserRole.GOVERNMENT]: [
    "/dashboard/government",
    "/dashboard/government/pending-registrations",
    "/dashboard/government/pending-transfers",
    "/dashboard/government/all-deeds",
    "/dashboard/government/deed-verification",
    "/dashboard/government/dispute-oversight",
    "/dashboard/government/user-management",
    "/dashboard/government/reports",
  ],
  [UserRole.BANK]: [
    "/dashboard/bank",
    "/dashboard/bank/loan-applications",
    "/dashboard/bank/active-loans",
    "/dashboard/bank/collateral-management",
    "/dashboard/bank/repayment-tracking",
    "/dashboard/bank/loan-reports",
    "/dashboard/bank/customer-accounts",
  ],
  [UserRole.AUDITOR]: [
    "/dashboard/auditor",
    "/dashboard/auditor/dispute-voting",
    "/dashboard/auditor/all-disputes",
    "/dashboard/auditor/audit-logs",
    "/dashboard/auditor/transaction-logs",
    "/dashboard/auditor/system-verification",
    "/dashboard/auditor/compliance-reports",
  ],
  [UserRole.ADMIN]: [
    "/dashboard/admin",
    "/dashboard/admin/users",
    "/dashboard/admin/roles-management",
    "/dashboard/admin/system-health",
    "/dashboard/admin/audit-trails",
    "/dashboard/admin/api-keys",
    "/dashboard/admin/settings",
    "/dashboard/admin/analytics",
  ],
};

// ============================================================================
// Feature Tabs by Role
// ============================================================================

export const ROLE_TABS: Record<UserRole, { label: string; href: string }[]> = {
  [UserRole.CITIZEN]: [
    { label: "Dashboard", href: "/dashboard/citizen" },
    { label: "My Land", href: "/dashboard/citizen/land-ownership" },
    { label: "Register Land", href: "/dashboard/citizen/register-land" },
    { label: "Transfers", href: "/dashboard/citizen/my-transfers" },
    { label: "Apply Loan", href: "/dashboard/citizen/apply-loan" },
    { label: "Certificates", href: "/dashboard/citizen/my-certificates" },
    { label: "Disputes", href: "/dashboard/citizen/my-disputes" },
    { label: "Wallet", href: "/dashboard/citizen/wallet-info" },
  ],
  [UserRole.GOVERNMENT]: [
    { label: "Dashboard", href: "/dashboard/government" },
    { label: "Registrations", href: "/dashboard/government/pending-registrations" },
    { label: "Transfers", href: "/dashboard/government/pending-transfers" },
    { label: "All Deeds", href: "/dashboard/government/all-deeds" },
    { label: "Disputes", href: "/dashboard/government/dispute-oversight" },
    { label: "Users", href: "/dashboard/government/user-management" },
    { label: "Reports", href: "/dashboard/government/reports" },
  ],
  [UserRole.BANK]: [
    { label: "Dashboard", href: "/dashboard/bank" },
    { label: "Applications", href: "/dashboard/bank/loan-applications" },
    { label: "Active Loans", href: "/dashboard/bank/active-loans" },
    { label: "Collateral", href: "/dashboard/bank/collateral-management" },
    { label: "Repayments", href: "/dashboard/bank/repayment-tracking" },
    { label: "Customers", href: "/dashboard/bank/customer-accounts" },
    { label: "Reports", href: "/dashboard/bank/loan-reports" },
  ],
  [UserRole.AUDITOR]: [
    { label: "Dashboard", href: "/dashboard/auditor" },
    { label: "Voting", href: "/dashboard/auditor/dispute-voting" },
    { label: "Disputes", href: "/dashboard/auditor/all-disputes" },
    { label: "Audit Logs", href: "/dashboard/auditor/audit-logs" },
    { label: "Transactions", href: "/dashboard/auditor/transaction-logs" },
    { label: "Compliance", href: "/dashboard/auditor/compliance-reports" },
  ],
  [UserRole.ADMIN]: [
    { label: "Dashboard", href: "/dashboard/admin" },
    { label: "Users", href: "/dashboard/admin/users" },
    { label: "Roles", href: "/dashboard/admin/roles-management" },
    { label: "System Health", href: "/dashboard/admin/system-health" },
    { label: "Audit", href: "/dashboard/admin/audit-trails" },
    { label: "API Keys", href: "/dashboard/admin/api-keys" },
    { label: "Settings", href: "/dashboard/admin/settings" },
    { label: "Analytics", href: "/dashboard/admin/analytics" },
  ],
};

// ============================================================================
// API Endpoints
// ============================================================================

export const API_ENDPOINTS = {
  // Auth
  AUTH: {
    LOGIN: "/auth/login",
    REGISTER: "/auth/register",
    LOGOUT: "/auth/logout",
    REFRESH: "/auth/refresh",
    VERIFY_SIGNATURE: "/auth/verify-signature",
  },
  // Land
  LAND: {
    GET_ALL: "/land",
    GET_MY_LAND: "/land/my-land",
    GET_BY_ID: (id: string) => `/land/${id}`,
    CREATE: "/land/register",
    BULK_CREATE: "/land/bulk-register",
    UPDATE: (id: string) => `/land/${id}`,
    APPROVE: (id: string) => `/land/${id}/approve`,
    REJECT: (id: string) => `/land/${id}/reject`,
  },
  // Transfer
  TRANSFER: {
    GET_ALL: "/transfer",
    GET_MY_TRANSFERS: "/transfer/my-transfers",
    GET_BY_ID: (id: string) => `/transfer/${id}`,
    INITIATE: "/transfer/initiate",
    APPROVE: (id: string) => `/transfer/${id}/approve`,
    SIGN: (id: string) => `/transfer/${id}/sign`,
    COMPLETE: (id: string) => `/transfer/${id}/complete`,
  },
  // Loan
  LOAN: {
    GET_ALL: "/loan",
    GET_MY_LOANS: "/loan/my-loans",
    GET_BY_ID: (id: string) => `/loan/${id}`,
    APPLY: "/loan/apply",
    APPROVE: (id: string) => `/loan/${id}/approve`,
    REJECT: (id: string) => `/loan/${id}/reject`,
  },
  // Dispute
  DISPUTE: {
    GET_ALL: "/dispute",
    GET_BY_ID: (id: string) => `/dispute/${id}`,
    FILE: "/dispute/file",
    VOTE: (id: string) => `/dispute/${id}/vote`,
  },
  // Certificate
  CERTIFICATE: {
    GET_ALL: "/certificate",
    GET_BY_ID: (id: string) => `/certificate/${id}`,
    GET_BY_LAND: (landId: string) => `/certificate/land/${landId}`,
  },
  // User
  USER: {
    GET_PROFILE: "/user/profile",
    UPDATE_PROFILE: "/user/profile",
    LINK_WALLET: "/user/link-wallet",
    GET_ALL: "/user",
    GET_BY_ID: (id: string) => `/user/${id}`,
    UPDATE: (id: string) => `/user/${id}`,
  },
  // Admin
  ADMIN: {
    GET_STATS: "/admin/stats",
    GET_USERS: "/admin/users",
    UPDATE_USER: (id: string) => `/admin/users/${id}`,
    AUDIT_LOGS: "/admin/audit-logs",
  },
};

// ============================================================================
// Local Storage Keys
// ============================================================================

export const STORAGE_KEYS = {
  AUTH_TOKEN: "landchain_auth_token",
  REFRESH_TOKEN: "landchain_refresh_token",
  USER: "landchain_user",
  WALLET_ADDRESS: "landchain_wallet_address",
  DEMO_MODE: "landchain_demo_mode",
  THEME: "landchain_theme",
};

// ============================================================================
// Form Validation
// ============================================================================

export const VALIDATION = {
  EMAIL_REGEX: /^[^\s@]+@[^\s@]+\.[^\s@]+$/,
  PASSWORD_MIN_LENGTH: 8,
  WALLET_ADDRESS_LENGTH: 42,
  ETHEREUM_ADDRESS_REGEX: /^0x[a-fA-F0-9]{40}$/,
};

// ============================================================================
// UI Constants
// ============================================================================

export const DEBOUNCE_DELAY = 300;
export const TOAST_DURATION = 3000;
export const PAGINATION_LIMIT = 10;
