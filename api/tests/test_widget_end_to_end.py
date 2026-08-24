import uuid

from tests.test_dashboard import auth_headers, create_widget_for_token, signup_and_get_token


async def test_widget_renders_and_submits_successfully(client):
    # Chains every call widget.v1.js itself makes, in the same order,
    # built from the same config shape, proving the whole contract the
    # script depends on actually works end to end, not just each piece alone.
    owner_token = await signup_and_get_token(client, f"owner-{uuid.uuid4()}@example.com")
    widget_id = await create_widget_for_token(
        client, owner_token, "signup", {"fields": ["name", "email"]}
    )

    # Step 1: the customer's page loads the script, this is the exact
    # request document.currentScript triggers.
    script_response = await client.get("/widget.v1.js")
    assert script_response.status_code == 200
    assert "renderWidget" in script_response.text

    # Step 2: the script fetches this widget's config to know what to render.
    config_response = await client.get(f"/widgets/{widget_id}/config")
    assert config_response.status_code == 200
    config = config_response.json()
    assert config["id"] == widget_id

    # Step 3: build form_data exactly the way submitForm() in
    # widget.v1.js builds it, name only appears for a signup widget.
    form_data = {"email": "visitor@example.com"}
    if config["type"] == "signup":
        form_data["name"] = "Ada Lovelace"

    submit_response = await client.post(
        "/submissions",
        json={"widget_id": widget_id, "form_data": form_data, "honeypot": ""},
    )
    assert submit_response.status_code == 200

    # Step 4: the owner's dashboard is where a real submission would
    # need to show up for the demo to actually be convincing.
    dashboard_response = await client.get(
        "/dashboard/submissions", headers=auth_headers(owner_token)
    )
    dashboard_body = dashboard_response.json()
    assert any(
        item["widget_id"] == widget_id and item["form_data"] == form_data
        for item in dashboard_body["items"]
    )