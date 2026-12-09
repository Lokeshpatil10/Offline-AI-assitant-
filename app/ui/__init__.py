"""Streamlit UI layer.

Kept thin: pages read/write only through the services in app/ui/services.py.
No business logic lives here (see AGENTS.md: authorization/logic in service
layer, not the UI).
"""