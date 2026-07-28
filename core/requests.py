#
# requests.py
#
# Notes:
#   Core business logic for LCON requests -- the only place status changes and Twilio sends actually happen.
#   Every function here follows the same shape on purpose: def do_something(params: dict) -> dict
#   `params` is a plain dict. It might come from Flask (request.get_json()) or be built directly by another Python program
#   The return value is always shaped:
#      {"success": True,  "data": <result>, "error": None}
#      {"success": False, "data": None,     "error": "human readable reason"}
#

import json
import re
import sqlite3

from config import Config
#from core import messaging, utils
from core import utils
from core.status import Status, can_transition
from core.templates import get_template, render_template
from db.database import get_connection


def _ok(data=None) -> dict:
    return {"success": True, "data": data, "error": None}

def _fail(error: str) -> dict:
    return {"success": False, "data": None, "error": error}

def _row_to_dict(row: sqlite3.Row) -> dict:
    d = dict(row)
    if d.get("template_vars"):
        d["template_vars"] = json.loads(d["template_vars"])
    return d


# =======================================================================
# get_time 
# =======================================================================
def get_time() -> dict:
    return _ok(utils.now())


# =======================================================================
# get_time 
# =======================================================================
def db_size() -> dict:

    with get_connection() as conn:
        cur = conn.execute("PRAGMA page_count;")
        if cur is None:
            return _fail("Can't get page_count from database")
        page_count = cur.fetchone()[0]

        cur = conn.execute("PRAGMA page_size;")
        if cur is None:
            return _fail("Can't get page_size from database")
        page_size = cur.fetchone()[0]
        
        size_bytes = page_count * page_size
        size_kb = size_bytes / 1024
        size_mb = size_kb / 1024

    return _ok({
        'size_bytes': size_bytes,
        'size_kb': round(size_kb, 2),
        'size_mb': round(size_mb, 2),})



# =======================================================================
# get_request 
# parms = {"id" : request_id}
# =======================================================================
def get_request(params: dict) -> dict:

    request_id = params.get("id")
    if request_id is None:
        return _fail("Missing required field: id")

    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM lcon_requests WHERE id = ?", (request_id,)
        ).fetchone()

    if row is None:
        return _fail(f"No request found with id={request_id}")

    return _ok(_row_to_dict(row))


# =======================================================================
# list_requests 
# opt parms = {"status" : [STATUS]
#          "phone_number": "+xxxxx"
#          "limit": number_default_100}
# =======================================================================
def list_requests(params: dict) -> dict:

    # Optional: status, phone_number, limit (default all)
    _DEFAULT_LIST_REQUESTS = -1
    clauses, values = [], []

    if params.get("status"):
        clauses.append("status = ?")
        values.append(params["status"])

    if params.get("phone_number"):
        clauses.append("phone_number = ?")
        values.append(params["phone_number"])

    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""

    try:
        limit = int(params.get("limit", _DEFAULT_LIST_REQUESTS))
    except (TypeError, ValueError):
        return _fail("limit must be an integer")

    with get_connection() as conn:
        rows = conn.execute(
            f"SELECT * FROM lcon_requests {where} ORDER BY id DESC LIMIT ?",
            (*values, limit),
        ).fetchall()

    return _ok([_row_to_dict(r) for r in rows])
 


# =======================================================================
# create_request 
# =======================================================================
def create_request(params: dict) -> dict:

    request_id = None

    # Check if all required parameters are available
    required = ("lcon_name", "phone_number", "address", "template_id")
    missing = [f for f in required if not params.get(f)]
    if missing:
        return _fail(f"Missing required field(s): {', '.join(missing)}")
    
    # Check that phone number is valid
    _E164_RE = re.compile(r"^\+[1-9]\d{6,14}$")
    if not _E164_RE.match(params["phone_number"]):
        return _fail("phone_number must be in E.164 format, e.g. +15551234567")
    
    # Validate that used template exists
    try:
        get_template(params["template_id"])
    except KeyError as exc:
        return _fail(str(exc))
    
    # Check that message_type is either sms or whatsapp, nothing else
    message_type = params.get("message_type", "whatsapp")
    if message_type not in ("sms", "whatsapp"):
        return _fail(f"message_type must be 'sms' or 'whatsapp', not '{message_type}'")

    # Check that rety values are correct
    try:
        max_attempts = int(params.get("max_attempts", Config.DEFAULT_MAX_ATTEMPTS))
        retry_interval_hours = int(params.get("retry_interval_hours", Config.DEFAULT_RETRY_INTERVAL_HOURS))
    except (TypeError, ValueError):
        return _fail("max_attempts and retry_interval_hours must be integers")
    if max_attempts < 1 or retry_interval_hours < 1:
        return _fail("max_attempts and retry_interval_hours must be positive")

    template_vars = params.get("template_vars") or {}

    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO lcon_requests
                (own_id, lcon_name, phone_number, address, template_id, template_vars,
                 message_type, status, max_attempts, retry_interval_hours)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                params["own_id"],
                params["lcon_name"],
                params["phone_number"],
                params["address"],
                params["template_id"],
                json.dumps(template_vars) if template_vars else None,
                message_type,
                Status.QUEUED.value,
                max_attempts,
                retry_interval_hours,
            ),
        )
        request_id = cur.lastrowid

    #if params.get("immediate"):
    #    result = _send_request(request_id)
    #    if not result["success"]:
    #        return result

    # depending if we want only the id or all data
    #return _ok({'request_id': request_id})
    return get_request({"id": request_id})


# =======================================================================
# cancel_request 
# required {"id": request_id}
# =======================================================================
def cancel_request(params: dict) -> dict:
    
    #Required: id. Only valid from QUEUED or PENDING.
    request_id = params.get("id")
    if request_id is None:
        return _fail("Missing required field: id")

    with get_connection() as conn:
        row = conn.execute(
            "SELECT status FROM lcon_requests WHERE id = ?", (request_id,)
        ).fetchone()
        if row is None:
            return _fail(f"No request found with id={request_id}")

        current = Status(row["status"])
        if not can_transition(current, Status.CANCELLED):
            return _fail(f"Cannot cancel a request in status {current.value}")

        conn.execute(
            "UPDATE lcon_requests SET status = ? WHERE id = ?",
            (Status.CANCELLED.value, request_id),
        )
    return get_request({"id": request_id})


# =======================================================================
# set_status 
# required {"id": request_id,
#           "status": new_status,
#           "forced": True <-OPTIONAL - HANDLE WITH CARE}
# =======================================================================
def set_status(params: dict) -> dict:

    request_id = params.get("id")
    if request_id is None:
        return _fail("Missing required field: id")
    
    new_status = params.get("status")
    if new_status is None:
        return _fail("New status is required")

    if new_status not in [s.value for s in Status]:
        return _fail(f"Invalid status: {new_status}")

    forced = params.get("forced")
    if forced is None:
        is_forced = False
    else:
        is_forced = True

    with get_connection() as conn:
        row = conn.execute(
            "SELECT status FROM lcon_requests WHERE id = ?", (request_id,)
        ).fetchone()
        if row is None:
            return _fail(f"No request found with id={request_id}")

        current = Status(row["status"])
        if not can_transition(current, new_status) and is_forced == False:
            return _fail(f"Cannot transition from {current.value} to {new_status}")

        conn.execute(
            "UPDATE lcon_requests SET status = ? WHERE id = ?",
            (new_status, request_id),
        )
    return get_request({"id": request_id})




'''


def cancel_lcon_request(params: dict) -> dict:
    """Required: id. Only valid from QUEUED or PENDING."""
    request_id = params.get("id")
    if request_id is None:
        return _fail("Missing required field: id")

    with get_connection() as conn:
        row = conn.execute(
            "SELECT status FROM lcon_requests WHERE id = ?", (request_id,)
        ).fetchone()
        if row is None:
            return _fail(f"No request found with id={request_id}")

        current = Status(row["status"])
        if not can_transition(current, Status.CANCELLED):
            return _fail(f"Cannot cancel a request in status {current.value}")

        conn.execute(
            "UPDATE lcon_requests SET status = ? WHERE id = ?",
            (Status.CANCELLED.value, request_id),
        )

    return get_lcon_request({"id": request_id})


def resolve_callback(params: dict) -> dict:
    """
    Required: id, resolution ("ACCEPTED"|"REJECTED"|"CANCELLED").
    Only valid while status == CALLBACK: this is the human-in-the-loop
    step -- once someone has actually called the LCON back, they
    record the outcome here.
    """
    request_id = params.get("id")
    resolution = params.get("resolution")
    if request_id is None or resolution is None:
        return _fail("Missing required field(s): id, resolution")

    try:
        target = Status(resolution)
    except ValueError:
        return _fail(f"Invalid resolution: {resolution}")

    if target not in (Status.ACCEPTED, Status.REJECTED, Status.CANCELLED):
        return _fail("resolution must be ACCEPTED, REJECTED or CANCELLED")

    with get_connection() as conn:
        row = conn.execute(
            "SELECT status FROM lcon_requests WHERE id = ?", (request_id,)
        ).fetchone()
        if row is None:
            return _fail(f"No request found with id={request_id}")

        current = Status(row["status"])
        if current != Status.CALLBACK:
            return _fail(
                f"Can only resolve a request that is in CALLBACK (current: {current.value})"
            )

        conn.execute(
            "UPDATE lcon_requests SET status = ?, response_date = ? WHERE id = ?",
            (target.value, utils.now(), request_id),
        )

    return get_lcon_request({"id": request_id})


def complete_lcon_request(params: dict) -> dict:
    """Required: id. Only valid from ACCEPTED -- see README for what
    COMPLETED is meant to represent in this app."""
    request_id = params.get("id")
    if request_id is None:
        return _fail("Missing required field: id")

    with get_connection() as conn:
        row = conn.execute(
            "SELECT status FROM lcon_requests WHERE id = ?", (request_id,)
        ).fetchone()
        if row is None:
            return _fail(f"No request found with id={request_id}")

        current = Status(row["status"])
        if not can_transition(current, Status.COMPLETED):
            return _fail(f"Cannot complete a request in status {current.value}")

        conn.execute(
            "UPDATE lcon_requests SET status = ? WHERE id = ?",
            (Status.COMPLETED.value, request_id),
        )

    return get_lcon_request({"id": request_id})


# =======================================================================
# Called by worker.py on a timer -- not typically called directly.
# =======================================================================
def _send_request(request_id: int) -> dict:
    """Renders the template, sends via Twilio, updates the row."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM lcon_requests WHERE id = ?", (request_id,)
        ).fetchone()
    if row is None:
        return _fail(f"No request found with id={request_id}")

    current = Status(row["status"])
    if current not in (Status.QUEUED, Status.PENDING):
        return _fail(f"Cannot send a request in status {current.value}")

    data = _row_to_dict(row)
    template_vars = {
        "lcon_name": data["lcon_name"],
        "address": data["address"],
        **(data.get("template_vars") or {}),
    }

    try:
        body = render_template(data["template_id"], template_vars)
        result = messaging.send_message(
            to_phone=data["phone_number"],
            message_type=data["message_type"],
            template_id=data["template_id"],
            body=body,
            variables=template_vars,
        )
    except Exception as exc:
        with get_connection() as conn:
            conn.execute(
                "UPDATE lcon_requests SET status = ?, error_message = ? WHERE id = ?",
                (Status.FAILED.value, str(exc), request_id),
            )
        return _fail(f"Failed to send via Twilio: {exc}")

    with get_connection() as conn:
        conn.execute(
            """UPDATE lcon_requests
               SET status = ?, attempt_count = attempt_count + 1,
                   twilio_message_sid = ?, channel_used = ?, last_attempt_time = ?
               WHERE id = ?""",
            (Status.PENDING.value, result["sid"], result["channel"], utils.now(), request_id),
        )

    return get_lcon_request({"id": request_id})


def process_queue() -> dict:
    """
    Sends every QUEUED request, retries PENDING requests that are due
    (based on retry_interval_hours) and haven't used up max_attempts,
    and fails PENDING requests that have. Called by worker.py.
    """
    sent, retried, failed = [], [], []

    with get_connection() as conn:
        queued_ids = [
            r["id"] for r in conn.execute(
                "SELECT id FROM lcon_requests WHERE status = ?", (Status.QUEUED.value,)
            ).fetchall()
        ]

    for request_id in queued_ids:
        result = _send_request(request_id)
        (sent if result["success"] else failed).append(request_id)

    with get_connection() as conn:
        due = conn.execute(
            """SELECT id FROM lcon_requests
               WHERE status = ?
                 AND attempt_count < max_attempts
                 AND last_attempt_time <= DATETIME('now', '-' || retry_interval_hours || ' hours')""",
            (Status.PENDING.value,),
        ).fetchall()
        exhausted = conn.execute(
            """SELECT id FROM lcon_requests
               WHERE status = ? AND attempt_count >= max_attempts""",
            (Status.PENDING.value,),
        ).fetchall()

    for row in due:
        result = _send_request(row["id"])
        (retried if result["success"] else failed).append(row["id"])

    if exhausted:
        with get_connection() as conn:
            for row in exhausted:
                conn.execute(
                    "UPDATE lcon_requests SET status = ?, error_message = ? WHERE id = ?",
                    (Status.FAILED.value, "Max attempts reached with no response.", row["id"]),
                )
        failed.extend(r["id"] for r in exhausted)

    return _ok({"sent": sent, "retried": retried, "failed": failed})


def process_inbound_responses() -> dict:
    """
    Pulls new inbound messages from Twilio and applies them to the
    matching PENDING request (matched by phone number). Called by
    worker.py. Deliberately only matches PENDING, not CALLBACK: once a
    request is in CALLBACK your spec says only a person resolving it
    via resolve_callback() should move it forward, not another parsed
    reply.
    """
    inbound = messaging.poll_inbound()
    updated = []

    for msg in inbound:
        with get_connection() as conn:
            row = conn.execute(
                """SELECT id FROM lcon_requests
                   WHERE phone_number = ? AND status = ?
                   ORDER BY last_attempt_time DESC LIMIT 1""",
                (msg["from"], Status.PENDING.value),
            ).fetchone()

        if row is None:
            # No open (PENDING) request for this number -- could be an
            # unrelated text, or a reply that arrived after the request
            # already moved on. Worth logging in production so nothing
            # goes missing silently.
            continue

        reply = msg["body"].strip().upper()
        if reply in Config.YES_TOKENS:
            new_status = Status.ACCEPTED
        elif reply in Config.NO_TOKENS:
            new_status = Status.REJECTED
        else:
            new_status = Status.CALLBACK  # anything ambiguous needs a human

        with get_connection() as conn:
            conn.execute(
                """UPDATE lcon_requests
                   SET status = ?, response_body = ?, response_date = ?, last_check_time = ?
                   WHERE id = ?""",
                (
                    new_status.value,
                    msg["body"],
                    msg["date_sent"] or utils.now(),
                    utils.now(),
                    row["id"],
                ),
            )
        updated.append(row["id"])

    return _ok({"processed": len(inbound), "updated_ids": updated})

'''