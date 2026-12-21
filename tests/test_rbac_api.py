import pytest

CLIENT, MANAGER, ADMIN = "sara@email.com", "karim@email.com", "admin@email.com"

# (method, path, who, expected). 403 = role refused; 422 = role accepted
# (the body is empty on purpose); 200 = allowed read.
MATRIX = [
    *[(m, f"/transactions/{p}", who, exp)
      for p in ("deposits", "withdrawals", "transfers")
      for m, who, exp in (("POST", CLIENT, 422), ("POST", MANAGER, 403), ("POST", ADMIN, 403))],
    ("GET", "/transactions/me", CLIENT, 200),
    ("GET", "/transactions/me", MANAGER, 403),
    ("GET", "/transactions/me", ADMIN, 403),
    ("POST", "/accounts", MANAGER, 422),
    ("POST", "/accounts", ADMIN, 403),
    ("POST", "/accounts", CLIENT, 403),
    ("POST", "/users", ADMIN, 422),
    ("POST", "/users", MANAGER, 403),
    ("POST", "/users", CLIENT, 403),
    ("GET", "/users", ADMIN, 200),
    ("GET", "/users", MANAGER, 403),
    ("PUT", "/assignments/clients/3", ADMIN, 422),
    ("PUT", "/assignments/clients/3", MANAGER, 403),
    ("PUT", "/assignments/clients/3", CLIENT, 403),
    ("GET", "/audit-logs", ADMIN, 200),
    ("GET", "/audit-logs", MANAGER, 403),
    ("GET", "/audit-logs", CLIENT, 403),
]


@pytest.mark.parametrize("method,path,who,expected", MATRIX)
def test_role_matrix(client, auth, method, path, who, expected):
    r = client.request(method, path, headers=auth(who), json={})
    assert r.status_code == expected, r.text
