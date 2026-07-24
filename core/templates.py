#
# templates.py
#
#  For now these live in the _TEMPLATES dict below. To move them to an external file later (so a non-developer 
# can edit wording without a deploy), rewrite get_template() to load from JSON/YAML instead -- nothing else in 
# the app needs to change, since every caller only ever goes through get_template() / render_template().

_TEMPLATES = {
    "install_confirmation": {
        "body": (
            "Hi {lcon_name}, this is Deutsche Telekom confirming a scheduled "
            "circuit installation at {address}. Please reply YES to confirm "
            "you'll be available, or NO to decline. Questions? Just "
            "reply and we'll have someone follow up."
        ),
        "whatsapp_content_sid": None,
        # Maps your named variables onto the template's {{1}}, {{2}}...
        # positional placeholders, in order.
        "whatsapp_variable_order": ["lcon_name", "address"],
    },
    "install_reminder": {
        "body": (
            "Reminder: your internet installation at {address} is "
            "coming up. Reply YES to confirm you'll be available."
        ),
        "whatsapp_content_sid": None,
        "whatsapp_variable_order": ["address"],
    },
}


def get_template(template_id: str) -> dict:
    template = _TEMPLATES.get(template_id)
    if template is None:
        raise KeyError(f"Unknown template_id: {template_id!r}")
    return template


def render_template(template_id: str, variables: dict) -> str:
    """Fills {placeholders} in the template body with `variables`."""
    template = get_template(template_id)
    try:
        return template["body"].format(**variables)
    except KeyError as exc:
        raise KeyError(f"Template {template_id!r} needs variable {exc}") from exc
