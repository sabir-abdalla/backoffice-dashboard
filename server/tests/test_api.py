from collections import defaultdict

import pytest


def test_health_reports_database(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


def test_cors_allows_the_configured_client_origin(client):
    response = client.get("/health", headers={"Origin": "http://localhost:5173"})
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"

    preflight = client.options(
        "/payroll/preview",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert preflight.status_code == 200
    assert preflight.headers.get("access-control-allow-origin") == "http://localhost:5173"

    blocked = client.get("/health", headers={"Origin": "https://evil.example"})
    assert blocked.headers.get("access-control-allow-origin") is None


def test_departments_are_served_from_the_api(client):
    response = client.get("/departments")
    assert response.status_code == 200
    departments = response.json()
    assert len(departments) == 5
    for department in departments:
        assert {"id", "name_en", "name_ja"} == set(department)
        assert department["id"] > 0


def test_payroll_stacked_returns_totals(client, fiscal_year):
    response = client.get("/payroll/stacked", params={"fiscal_year": fiscal_year})
    assert response.status_code == 200
    rows = response.json()
    assert rows, "expected at least one department with payroll"
    for row in rows:
        assert row["department_id"] > 0
        assert row["name_en"] and row["name_ja"]
        assert row["base"] > 0
        assert row["social"] > 0


def test_payroll_stacked_filters_by_department(client, fiscal_year):
    departments = client.get("/departments").json()
    target = departments[0]["id"]
    rows = client.get(
        "/payroll/stacked",
        params={"fiscal_year": fiscal_year, "department_id": target},
    ).json()
    assert rows
    assert {row["department_id"] for row in rows} == {target}

    empty = client.get(
        "/payroll/stacked",
        params={"fiscal_year": fiscal_year, "department_id": 999_999},
    )
    assert empty.status_code == 200
    assert empty.json() == []


def test_headcount_covers_a_full_fiscal_year(client, fiscal_year):
    response = client.get(
        "/headcount-turnover", params={"fiscal_year": fiscal_year}
    )
    assert response.status_code == 200
    points = response.json()
    expected = [f"{fiscal_year}-{m:02d}" for m in range(4, 13)] + [
        f"{fiscal_year + 1}-{m:02d}" for m in range(1, 4)
    ]
    assert [point["month"] for point in points] == expected
    assert len(points) == 12
    assert all(point["headcount"] > 0 for point in points)


def test_nationality_distribution(client):
    slices = client.get("/nationality-distribution").json()
    assert slices
    total = sum(item["value"] for item in slices)
    assert total > 0
    assert all(item["value"] > 0 for item in slices)

    filtered = client.get(
        "/nationality-distribution", params={"department_id": 1}
    ).json()
    assert sum(item["value"] for item in filtered) <= total


def test_money_flow_is_balanced(client, fiscal_year):
    response = client.get("/money-flow", params={"fiscal_year": fiscal_year})
    assert response.status_code == 200
    graph = response.json()

    index = {node["key"]: position for position, node in enumerate(graph["nodes"])}
    assert {"client", "payroll", "expenses", "tax", "social", "net", "operating"} <= set(
        index
    )

    inflow = defaultdict(float)
    outflow = defaultdict(float)
    for link in graph["links"]:
        assert link["value"] > 0
        outflow[link["source"]] += link["value"]
        inflow[link["target"]] += link["value"]

    # Internal nodes must conserve money.
    for key in ("payroll", "expenses"):
        node = index[key]
        assert inflow[node] == pytest.approx(outflow[node], abs=0.01)

    # Money enters at client payments and leaves at the terminal nodes.
    client_node = index["client"]
    terminal_nodes = [index[key] for key in ("tax", "social", "net", "operating")]
    assert inflow[client_node] == 0
    assert all(outflow[node] == 0 for node in terminal_nodes)
    assert outflow[client_node] == pytest.approx(
        sum(inflow[node] for node in terminal_nodes), abs=0.01
    )


def test_expense_heatmap_stays_inside_the_fiscal_year(client, fiscal_year):
    cells = client.get(
        "/expense-heatmap", params={"fiscal_year": fiscal_year}
    ).json()
    assert cells
    dates = [cell["date"] for cell in cells]
    assert dates == sorted(dates)
    assert all(f"{fiscal_year}-04-01" <= day < f"{fiscal_year + 1}-04-01" for day in dates)
    assert all(cell["count"] > 0 for cell in cells)


def test_expense_report_groups_by_status(client, fiscal_year):
    rows = client.get("/expenses/report", params={"fiscal_year": fiscal_year}).json()
    assert rows
    assert {"pending", "approved", "rejected"} & {row["status"] for row in rows}
    assert all(row["total"] > 0 for row in rows)


def test_payroll_preview(client):
    response = client.post(
        "/payroll/preview",
        json={
            "base_salary": 400_000,
            "overtime": 20_000,
            "bonus": 0,
            "age": 35,
            "dependents": 1,
        },
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["gross"] == 420_000
    assert payload["net_pay"] == pytest.approx(
        payload["gross"]
        - payload["social_insurance_employee"]
        - payload["withholding_tax"],
        abs=0.01,
    )
    assert payload["social_insurance_employer"] > 0


@pytest.mark.parametrize(
    "body",
    [
        {"base_salary": -1},
        {"base_salary": 300_000, "age": 10},
        {"base_salary": 300_000, "dependents": 99},
        {"base_salary": 300_000, "overtime": -5000},
        {"base_salary": 300_000, "unknown_field": 1},
    ],
)
def test_payroll_preview_rejects_invalid_input(client, body):
    assert client.post("/payroll/preview", json=body).status_code == 422


def test_non_finite_amounts_are_rejected(client):
    # httpx refuses to serialise NaN, so send the raw JSON a browser could send.
    response = client.post(
        "/payroll/preview",
        content='{"base_salary": NaN}',
        headers={"content-type": "application/json"},
    )
    assert response.status_code == 422

    response = client.post(
        "/expenses/submit",
        content=(
            '{"employee_id": 1, "amount": Infinity, "category": "Travel",'
            ' "submitted_date": "2026-05-01"}'
        ),
        headers={"content-type": "application/json"},
    )
    assert response.status_code == 422


def test_pending_expenses_are_paginated(client):
    first = client.get("/expenses/pending", params={"limit": 5, "offset": 0})
    assert first.status_code == 200
    assert len(first.json()) == 5

    second = client.get("/expenses/pending", params={"limit": 5, "offset": 5})
    assert second.status_code == 200
    assert {row["id"] for row in first.json()}.isdisjoint(
        {row["id"] for row in second.json()}
    )

    assert client.get("/expenses/pending", params={"limit": 0}).status_code == 422
    assert client.get("/expenses/pending", params={"limit": 500}).status_code == 422


def test_expense_submit_validates_the_employee_and_the_amount(client):
    payload = {
        "employee_id": 999_999,
        "amount": 1_000,
        "category": "Travel",
        "description": "Unknown employee",
        "submitted_date": "2026-05-01",
    }
    assert client.post("/expenses/submit", json=payload).status_code == 404

    bad_amount = {**payload, "employee_id": 1, "amount": -100}
    assert client.post("/expenses/submit", json=bad_amount).status_code == 422

    future = {**payload, "employee_id": 1, "submitted_date": "2099-01-01"}
    assert client.post("/expenses/submit", json=future).status_code == 422

    created = client.post("/expenses/submit", json={**payload, "employee_id": 1})
    assert created.status_code == 201
    assert created.json()["status"] == "pending"


def test_expense_approval_and_404(client):
    pending = client.get("/expenses/pending", params={"limit": 1}).json()
    assert pending
    expense_id = pending[0]["id"]

    approved = client.patch(
        f"/expenses/{expense_id}/approve", params={"action": "approve"}
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"

    rejected = client.patch(
        f"/expenses/{expense_id}/approve", params={"action": "reject"}
    )
    assert rejected.json()["status"] == "rejected"

    assert (
        client.patch(f"/expenses/{expense_id}/approve", params={"action": "nope"}).status_code
        == 422
    )
    assert (
        client.patch("/expenses/999999/approve", params={"action": "approve"}).status_code
        == 404
    )
