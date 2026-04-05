from datetime import timedelta

from app.utils import utc_now


USER_ID = "00000000-0000-0000-0000-000000000002"


def test_e2e_create_room_flexible_schedule_and_booking(client):
    admin_login = client.post("/dummyLogin", json={"role": "admin"})
    admin_token = admin_login.json()["token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    create_room_response = client.post(
        "/rooms/create",
        json={
            "name": "Blue room",
            "description": "Main room",
            "capacity": 8,
        },
        headers=admin_headers,
    )

    assert create_room_response.status_code == 201
    room_id = create_room_response.json()["room"]["id"]

    target_date = (utc_now() + timedelta(days=1)).date()

    create_schedule_response = client.post(
        f"/rooms/{room_id}/schedule/create",
        json={
            "roomId": room_id,
            "days": [
                {
                    "dayOfWeek": target_date.isoweekday(),
                    "intervals": [
                        {"startTime": "09:00:00", "endTime": "12:00:00"},
                        {"startTime": "14:00:00", "endTime": "15:30:00"},
                    ],
                }
            ],
        },
        headers=admin_headers,
    )

    assert create_schedule_response.status_code == 201
    schedule = create_schedule_response.json()["schedule"]
    assert schedule["days"][0]["dayOfWeek"] == target_date.isoweekday()
    assert len(schedule["days"][0]["intervals"]) == 2

    user_login = client.post("/dummyLogin", json={"role": "user"})
    user_token = user_login.json()["token"]
    user_headers = {"Authorization": f"Bearer {user_token}"}

    slots_response = client.get(
        f"/rooms/{room_id}/slots/list",
        params={"date": target_date.isoformat()},
        headers=user_headers,
    )

    assert slots_response.status_code == 200
    slots = slots_response.json()["slots"]
    assert len(slots) == 9

    create_booking_response = client.post(
        "/bookings/create",
        json={
            "slotId": slots[0]["id"],
            "createConferenceLink": True,
        },
        headers=user_headers,
    )

    assert create_booking_response.status_code == 201
    booking = create_booking_response.json()["booking"]
    assert booking["status"] == "active"
    assert booking["userId"] == USER_ID
    assert booking["conferenceLink"].startswith("https://conference.local/")


def test_e2e_cancel_booking_idempotent(client):
    admin_login = client.post("/dummyLogin", json={"role": "admin"})
    admin_token = admin_login.json()["token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    create_room_response = client.post(
        "/rooms/create",
        json={"name": "Green room"},
        headers=admin_headers,
    )
    room_id = create_room_response.json()["room"]["id"]

    target_date = (utc_now() + timedelta(days=1)).date()

    client.post(
        f"/rooms/{room_id}/schedule/create",
        json={
            "roomId": room_id,
            "days": [
                {
                    "dayOfWeek": target_date.isoweekday(),
                    "intervals": [{"startTime": "09:00:00", "endTime": "10:00:00"}],
                }
            ],
        },
        headers=admin_headers,
    )

    user_login = client.post("/dummyLogin", json={"role": "user"})
    user_token = user_login.json()["token"]
    user_headers = {"Authorization": f"Bearer {user_token}"}

    slots_response = client.get(
        f"/rooms/{room_id}/slots/list",
        params={"date": target_date.isoformat()},
        headers=user_headers,
    )
    slot_id = slots_response.json()["slots"][0]["id"]

    create_booking_response = client.post(
        "/bookings/create",
        json={"slotId": slot_id},
        headers=user_headers,
    )
    booking_id = create_booking_response.json()["booking"]["id"]

    cancel_response = client.post(
        f"/bookings/{booking_id}/cancel",
        headers=user_headers,
    )

    assert cancel_response.status_code == 200
    assert cancel_response.json()["booking"]["status"] == "cancelled"

    repeated_cancel_response = client.post(
        f"/bookings/{booking_id}/cancel",
        headers=user_headers,
    )

    assert repeated_cancel_response.status_code == 200
    assert repeated_cancel_response.json()["booking"]["status"] == "cancelled"
