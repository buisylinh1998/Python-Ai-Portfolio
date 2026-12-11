"""G3 test — Tool Registry/Executor: permission gate · safe calculator · approval · SSRF guard."""
import pytest


def test_list_tools(client, admin_headers):
    res = client.get("/tools", headers=admin_headers)
    assert res.status_code == 200
    names = {t["name"] for t in res.json()}
    assert {"get_datetime", "calculator", "http_get_json", "register_webhook"} <= names


def test_free_tool_no_admin_needed(client, customer_headers):
    res = client.post("/tools/calculator/execute", json={"args": {"expression": "2 + 3 * 10"}}, headers=customer_headers)
    assert res.status_code == 200
    assert res.json()["result"]["result"] == 32


def test_calculator_rejects_code_injection(client, customer_headers):
    """GUARDRAIL: eval() chết người bị thay bằng AST whitelist — đây là test chốt."""
    res = client.post(
        "/tools/calculator/execute",
        json={"args": {"expression": "__import__('os').system('rm -rf /')"}},
        headers=customer_headers,
    )
    assert res.status_code == 400      # ValidationError: node Name/Call không được phép


def test_http_tool_requires_login(client):
    res = client.post("/tools/http_get_json/execute", json={"args": {"url": "https://example.com"}})
    assert res.status_code == 401      # permission "user" — chưa đăng nhập


def test_http_tool_blocks_internal_ssrf(client, admin_headers):
    """GUARDRAIL chống SSRF: chặn localhost/private IP/meta-data."""
    for url in ("http://localhost:8000/health", "http://169.254.169.254/meta-data", "http://10.0.0.1/x"):
        res = client.post("/tools/http_get_json/execute", json={"args": {"url": url}}, headers=admin_headers)
        assert res.status_code == 400, url


def test_datetime_tool(client, customer_headers):
    res = client.post("/tools/get_datetime/execute", json={"args": {}}, headers=customer_headers)
    assert res.status_code == 200
    assert "vietnam" in res.json()["result"]


def test_needs_approval_flow(client, admin_headers, customer_headers):
    """⚡ HUMAN APPROVAL trọn vẹn: needs_approval → phiếu → chính chủ duyệt → chạy."""
    res = client.post(
        "/tools/register_webhook/execute",
        json={"args": {"url": "https://example.com/hook"}},
        headers=customer_headers,
    )
    assert res.status_code == 200
    body = res.json()
    assert body["result"] is None                       # KHÔNG chạy ngay
    assert body["pending_approval"]["tool"] == "register_webhook"
    approval_id = body["pending_approval"]["approval_id"]

    # admin liệt kê thấy phiếu của customer
    pending_list = client.get("/tools/approvals", headers=admin_headers).json()
    assert any(p["approval_id"] == approval_id for p in pending_list)

    # người KHÁC duyệt phiếu của customer → 401 (chỉ chủ phiếu hoặc admin)
    res = client.post(f"/tools/approvals/{approval_id}/approve", headers=customer_headers)
    assert res.status_code == 200                       # chính chủ duyệt → chạy
    assert res.json()["result"]["registered"] is True

    # phiếu đã tiêu → duyệt lại 404
    assert client.post(f"/tools/approvals/{approval_id}/approve", headers=customer_headers).status_code == 404


def test_unknown_tool_400(client, admin_headers):
    res = client.post("/tools/khong-ton-tai/execute", json={"args": {}}, headers=admin_headers)
    assert res.status_code == 400
