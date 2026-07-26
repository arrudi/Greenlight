#
# config.py
#
#   All configuration in one place. Values come from environment variables 
#

import os
from dotenv import load_dotenv

load_dotenv()


class Config:

    #
    # --- General ------------------------------------------------------
    PREFIX = os.environ.get("PREFIX", "GLI")
    ID_LENGTH = int(os.environ.get("ID_LENGTH", "8"))
    
    # --- Twilio ------------------------------------------------------
    TWILIO_ACCOUNT_SID = os.environ.get("TWILIO_ACCOUNT_SID")
    TWILIO_AUTH_TOKEN = os.environ.get("TWILIO_AUTH_TOKEN")
    TWILIO_SMS_FROM = os.environ.get("TWILIO_SMS_FROM")            # e.g. +15551234567
    TWILIO_WHATSAPP_FROM = os.environ.get("TWILIO_WHATSAPP_FROM")  # e.g. whatsapp:+15551234567

    # --- Database ------------------------------------------------------
    DATABASE_PATH = os.environ.get("DATABASE_PATH", "data/greenlight.db")

    # --- Defaults for new requests (can be overridden per request) ---
    DEFAULT_MAX_ATTEMPTS = int(os.environ.get("DEFAULT_MAX_ATTEMPTS", "3"))
    DEFAULT_RETRY_INTERVAL_HOURS = int(os.environ.get("DEFAULT_RETRY_INTERVAL_HOURS", "24"))

    # --- Worker ----------------------------------------------------------
    WORKER_POLL_INTERVAL_SECONDS = int(os.environ.get("WORKER_POLL_INTERVAL_SECONDS", "300"))

    # --- Reply parsing -----------------------------------------------------
    # Anything not in one of these two sets is treated as ambiguous and routed to CALLBACK for a person to handle. 
    # Add more tokens here for other languages/phrasings your LCONs actually use.
    YES_TOKENS = {"Y", "YES", "YEAH", "YEP", "CONFIRM", "CONFIRMED"}
    NO_TOKENS = {"N", "NO", "NOPE"}

    # --- WhatsApp -> SMS fallback --------------------------------------
    # Twilio error codes that mean "this number isn't reachable on WhatsApp" 
    #  63003 ("Channel could not find To address") is the one you'll see most often;
    #  63024 ("Invalid message recipient") is a related case.
    WHATSAPP_INVALID_RECIPIENT_CODES = {63003, 63024}
