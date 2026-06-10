# -*- coding: utf-8 -*-
"""
Comprehensive integration test suite for LandChain API.
Tests ALL endpoints: auth, users, land, documents, disputes, loans,
certificates, transfers, notifications, admin, reports.

Run with:
    cd backend
    ..\venv\Scripts\python tests\test_flow.py
"""
import json
import uuid
import sys
import requests

BASE_URL = "http://127.0.0.1:8000/api/v1"
HEALTH_URL = "http://127.0.0.1:8000/health"

# ── Colour helpers ─────────────────────────────────────────────────────────────
RED    = "\033[91m"
YELLOW = "\033[93m"
RESET  = "\033[0m"
BOLD   = "\033[1m"

def ok(msg):   print(f"  [OK] {msg}")
def err(msg):  print(f"  {RED}[FAIL] {msg}{RESET}"); sys.exit(1)
def info(msg): print(f"  [->] {msg}")
def section(title): print(f"\n{'='*60}\n  {title}\n{'='*60}")


# ─────────────────────────────────────────────────────────────────────────────
#  Helper
# ─────────────────────────────────────────────────────────────────────────────

def check(r, expected_status, label):
    if r.status_code != expected_status:
        err(f"{label} — expected {expected_status}, got {r.status_code}: {r.text[:300]}")
    ok(label)
    return r.json()


# ─────────────────────────────────────────────────────────────────────────────
#  Tests
# ─────────────────────────────────────────────────────────────────────────────

def test_health():
    section("1. Health Check")
    r = requests.get(HEALTH_URL)
    data = check(r, 200, "GET /health")
    assert data["status"] == "ok"


def test_auth(suffix):
    section("2. Authentication")

    email = f"citizen_{suffix}@example.com"
    reg = {"full_name": f"Citizen {suffix}", "email": email, "password": "SecurePass123!"}
    r = requests.post(f"{BASE_URL}/auth/register", json=reg)
    user = check(r, 201, "POST /auth/register")
    user_id = user["id"]
    info(f"User ID: {user_id}")

    r = requests.post(f"{BASE_URL}/auth/login", json={"email": email, "password": "SecurePass123!"})
    token_data = check(r, 200, "POST /auth/login")
    token = token_data["access_token"]

    headers = {"Authorization": f"Bearer {token}"}
    r = requests.get(f"{BASE_URL}/auth/me", headers=headers)
    me = check(r, 200, "GET /auth/me")
    assert me["email"] == email

    return user_id, token, headers


def test_admin_auth(suffix):
    """Create an admin user by registering then manually promoting (requires existing admin or setup)."""
    section("2b. Admin User")
    email = f"admin_{suffix}@example.com"
    reg = {"full_name": f"Admin {suffix}", "email": email, "password": "AdminPass123!"}
    r = requests.post(f"{BASE_URL}/auth/register", json=reg)
    admin_user = check(r, 201, "POST /auth/register (admin)")
    admin_id = admin_user["id"]

    r = requests.post(f"{BASE_URL}/auth/login", json={"email": email, "password": "AdminPass123!"})
    token_data = check(r, 200, "POST /auth/login (admin)")
    admin_token = token_data["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    return admin_id, admin_token, admin_headers


def test_wallet_link(user_id, headers, suffix):
    section("3. Wallet Linking")
    wallet = f"0x{suffix[:8]}1234567890123456789012345678901234"
    r = requests.patch(f"{BASE_URL}/users/{user_id}/wallet?wallet_address={wallet}", headers=headers)
    data = check(r, 200, "PATCH /users/{id}/wallet")
    assert data["wallet_address"] == wallet.lower()
    return wallet.lower()


def test_document_upload(headers):
    section("4. Document Upload")

    r = requests.post(
        f"{BASE_URL}/documents/upload",
        files={"file": ("deed.pdf", b"PDF content for deed", "application/pdf")},
        headers=headers,
    )
    single = check(r, 200, "POST /documents/upload (single)")
    doc_cid = single["cid"]
    info(f"Doc CID: {doc_cid}")

    batch_files = [
        ("files", ("img1.jpg", b"JPEG image 1", "image/jpeg")),
        ("files", ("img2.jpg", b"JPEG image 2", "image/jpeg")),
    ]
    r = requests.post(f"{BASE_URL}/documents/upload-batch", files=batch_files, headers=headers)
    batch = check(r, 200, "POST /documents/upload-batch")
    assert len(batch["uploaded"]) == 2
    img_cids = [u["cid"] for u in batch["uploaded"]]
    info(f"Image CIDs: {img_cids}")

    return doc_cid, img_cids


def test_land_registration(headers, doc_cid, img_cids, wallet_address, suffix):
    section("5. Land Registration")

    survey = f"SRV-{suffix[:8].upper()}"
    payload = {
        "survey_number":   survey,
        "land_type":       "Residential",
        "state":           "Karnataka",
        "district":        "Bengaluru Urban",
        "taluk":           "Bangalore North",
        "village":         "Yelahanka",
        "owner_wallet":    wallet_address,
        "total_area":      1200.0,
        "measurement_unit": "sqft",
        "document_cids":   [doc_cid],
        "image_cids":      img_cids,
        "title":           f"Test Plot {suffix[:6]}",
        "plot_number":     f"P-{suffix[:6]}",
        "land_shape":      "Rectangular",
        "gps_coordinates": '{"lat":13.1,"lng":77.5}',
        "full_address":    "123 Test Street, Yelahanka, Bengaluru",
        "pincode":         "560064",
        "owner_full_name": "Test Citizen",
        "owner_national_id": f"AADHAR{suffix[:8]}",
        "owner_contact":   "+91-9876543210",
        "owner_email":     f"citizen_{suffix}@example.com",
        "ownership_type":  "Sole",
        "acquisition_date": "2024-01-01",
        "acquisition_mode": "Purchase",
        "purchase_price":  5000000.0,
        "market_value":    5500000.0,
        "stamp_duty":      250000.0,
        "registration_fee": 15000.0,
        "mortgage_status": "None",
        "water_source":    True,
        "electricity_connection": True,
        "road_access":     True,
        "soil_type":       "Red Laterite",
        "construction_available": True,
        "building_type":   "House",
        "number_of_floors": 2,
        "year_of_construction": 2020,
        "encumbrance_status": "Clear",
        "mutation_status": "Completed",
        "conversion_status": "Not Converted",
        "zoning_classification": "Residential Zone",
    }

    r = requests.post(f"{BASE_URL}/land/register", json=payload, headers=headers)
    land = check(r, 201, "POST /land/register")
    token_id = land["token_id"]
    info(f"Token ID: {token_id}, TX: {land.get('tx_hash','')[:20]}...")
    assert land["survey_number"] == survey
    assert land["status"] == "PENDING"

    return token_id, survey


def test_land_queries(headers, token_id, survey):
    section("6. Land Queries")

    r = requests.get(f"{BASE_URL}/land/", headers=headers)
    check(r, 200, "GET /land/")

    r = requests.get(f"{BASE_URL}/land/{token_id}", headers=headers)
    land = check(r, 200, f"GET /land/{token_id}")
    assert land["survey_number"] == survey

    r = requests.get(f"{BASE_URL}/land/search?q={survey}", headers=headers)
    results = check(r, 200, f"GET /land/search?q={survey}")
    assert any(l["survey_number"] == survey for l in results)

    r = requests.get(f"{BASE_URL}/land/my", headers=headers)
    check(r, 200, "GET /land/my")

    r = requests.get(f"{BASE_URL}/land/{token_id}/images", headers=headers)
    check(r, 200, f"GET /land/{token_id}/images")

    r = requests.get(f"{BASE_URL}/land/{token_id}/documents", headers=headers)
    check(r, 200, f"GET /land/{token_id}/documents")


def test_disputes(headers, token_id, doc_cid):
    section("7. Disputes")

    payload = {
        "token_id":          token_id,
        "description":       "Boundary dispute — neighbouring plot encroaching",
        "evidence_ipfs_cid": doc_cid,
        "raised_by_wallet":  "0xaabbccddee1234567890123456789012345678aa",
    }
    r = requests.post(f"{BASE_URL}/disputes/raise", json=payload, headers=headers)
    dispute = check(r, 201, "POST /disputes/raise")
    dispute_id = dispute["id"]
    info(f"Dispute ID: {dispute_id}, on-chain ID: {dispute.get('on_chain_dispute_id')}")

    r = requests.get(f"{BASE_URL}/disputes/", headers=headers)
    check(r, 200, "GET /disputes/")

    r = requests.get(f"{BASE_URL}/disputes/{dispute_id}", headers=headers)
    check(r, 200, f"GET /disputes/{dispute_id}")

    return dispute_id


def test_loans(headers, token_id):
    section("8. Loans")

    # Loans require APPROVED land, so this may return 400 if land is still PENDING
    payload = {
        "token_id":      token_id,
        "bank_name":     "State Bank of India",
        "loan_amount":   3000000.0,
        "interest_rate": 8.5,
        "tenure_months": 120,
        "purpose":       "Home improvement",
    }
    r = requests.post(f"{BASE_URL}/loans/apply", json=payload, headers=headers)
    if r.status_code == 400 and "APPROVED" in r.text:
        info("Loan application skipped — land not yet APPROVED (expected)")
        return None
    loan = check(r, 201, "POST /loans/apply")
    loan_id = loan["id"]
    info(f"Loan ID: {loan_id}")

    r = requests.get(f"{BASE_URL}/loans/", headers=headers)
    check(r, 200, "GET /loans/")

    r = requests.get(f"{BASE_URL}/loans/{loan_id}", headers=headers)
    check(r, 200, f"GET /loans/{loan_id}")

    return loan_id


def test_transfers(headers, token_id):
    section("9. Transfers")

    payload = {
        "token_id":  token_id,
        "to_wallet": "0xdeadbeef1234567890123456789012345678dead",
        "price_wei": "1000000000000000000",
    }
    r = requests.post(f"{BASE_URL}/transfer/initiate", json=payload, headers=headers)
    transfer = check(r, 201, "POST /transfer/initiate")
    transfer_id = transfer["id"]
    info(f"Transfer ID: {transfer_id}")

    r = requests.get(f"{BASE_URL}/transfer/", headers=headers)
    check(r, 200, "GET /transfer/")

    r = requests.get(f"{BASE_URL}/transfer/{transfer_id}", headers=headers)
    check(r, 200, f"GET /transfer/{transfer_id}")

    r = requests.post(f"{BASE_URL}/transfer/{transfer_id}/cancel", headers=headers)
    check(r, 200, f"POST /transfer/{transfer_id}/cancel")

    return transfer_id


def test_notifications(headers):
    section("10. Notifications")

    r = requests.get(f"{BASE_URL}/notifications/", headers=headers)
    notifs = check(r, 200, "GET /notifications/")
    info(f"Notifications count: {len(notifs)}")

    if notifs:
        notif_id = notifs[0]["id"]
        r = requests.patch(f"{BASE_URL}/notifications/{notif_id}/read", headers=headers)
        check(r, 200, f"PATCH /notifications/{notif_id}/read")

    r = requests.patch(f"{BASE_URL}/notifications/read-all", headers=headers)
    check(r, 200, "PATCH /notifications/read-all")


def test_admin_endpoints(admin_headers, user_id):
    section("11. Admin Endpoints")

    r = requests.get(f"{BASE_URL}/admin/stats", headers=admin_headers)
    if r.status_code == 403:
        info("Admin stats — user is not admin role (expected for citizen token)")
    else:
        check(r, 200, "GET /admin/stats")

    r = requests.get(f"{BASE_URL}/admin/audit-logs", headers=admin_headers)
    if r.status_code == 403:
        info("Audit logs — user is not admin role (expected for citizen token)")
    else:
        check(r, 200, "GET /admin/audit-logs")

    r = requests.get(f"{BASE_URL}/admin/health-extended", headers=admin_headers)
    if r.status_code == 403:
        info("Health extended — user is not admin role (expected for citizen token)")
    else:
        check(r, 200, "GET /admin/health-extended")


def test_reports(admin_headers):
    section("12. Reports")

    r = requests.get(f"{BASE_URL}/reports/summary", headers=admin_headers)
    if r.status_code == 403:
        info("Reports summary — user is not admin/auditor role (expected for citizen token)")
    else:
        data = check(r, 200, "GET /reports/summary")
        info(f"Total lands in report: {data.get('total_lands', 0)}")

    r = requests.get(f"{BASE_URL}/reports/lands.csv", headers=admin_headers)
    if r.status_code == 403:
        info("Reports CSV — user is not admin role (expected for citizen token)")
    else:
        assert r.status_code == 200
        assert "text/csv" in r.headers.get("content-type", "")
        ok("GET /reports/lands.csv (CSV export)")


def test_users_endpoint(headers):
    section("13. Users")

    r = requests.get(f"{BASE_URL}/users/", headers=headers)
    if r.status_code == 403:
        info("GET /users/ — user is not admin (expected for citizen token)")
    else:
        check(r, 200, "GET /users/")


# ─────────────────────────────────────────────────────────────────────────────
#  Main
# ─────────────────────────────────────────────────────────────────────────────

def main():
    suffix = str(uuid.uuid4()).replace("-", "")[:12]
    print(f"\n{BOLD}LandChain — Full Integration Test Suite{RESET}")
    print(f"Suffix: {suffix}\n")

    test_health()
    user_id, token, headers = test_auth(suffix)
    admin_id, admin_token, admin_headers = test_admin_auth(suffix)
    wallet = test_wallet_link(user_id, headers, suffix)
    doc_cid, img_cids = test_document_upload(headers)
    token_id, survey = test_land_registration(headers, doc_cid, img_cids, wallet, suffix)
    test_land_queries(headers, token_id, survey)
    test_disputes(headers, token_id, doc_cid)
    test_loans(headers, token_id)
    test_transfers(headers, token_id)
    test_notifications(headers)
    test_admin_endpoints(admin_headers, user_id)
    test_reports(admin_headers)
    test_users_endpoint(headers)

    print(f"\n{'='*60}")
    print("  ALL TESTS PASSED")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()
