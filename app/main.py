from __future__ import annotations

import streamlit as st

from app.core.config import APP_NAME, APP_VERSION
from app.core.logging_config import setup_logging
from app.ui.ask import render_ask
from app.ui.dashboard import render_dashboard
from app.ui.documents import render_documents
from app.ui.login import current_user, is_authenticated, render_login, set_current_user
from app.ui.services import get_services

ADMIN_PAGE = "Admin"
COMMON_PAGES = {
    "Dashboard": render_dashboard,
    "Documents": render_documents,
    "Ask": render_ask,
}


def _render_admin(services) -> None:
    from app.ui.admin import render_admin

    render_admin(services)


def main() -> None:
    st.set_page_config(
        page_title=APP_NAME,
        page_icon=":books:",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    services = get_services()
    try:
        setup_logging(services.settings)
    except Exception:
        pass

    # First-run bootstrap of the admin account.
    bootstrap = services.auth.bootstrap_admin(
        username=services.settings.admin_username,
        password=services.settings.admin_password,
    )
    if bootstrap["generated_password"]:
        st.info(
            "No admin password was configured in `.env`, so a temporary one "
            f"was generated: `{bootstrap['password']}`. "
            "Set ADMIN_PASSWORD in `.env` for repeatable credentials."
        )

    st.title(APP_NAME)
    st.caption(f"Version {APP_VERSION}")

    if not is_authenticated():
        render_login(services)
        st.stop()

    user = current_user()
    is_admin = (user.role == "admin")

    st.sidebar.divider()
    st.sidebar.markdown(f"Signed in as **{user.username}** "
                        f"({user.role})")
    if st.sidebar.button("Sign out", use_container_width=True):
        services.auth.record(user, "logout", user.username)
        set_current_user(None)
        st.rerun()
    st.sidebar.caption("Everything runs locally; your documents never leave "
                       "this machine.")

    page_names = list(COMMON_PAGES)
    if is_admin:
        page_names.append(ADMIN_PAGE)

    selected = st.sidebar.radio("Navigate", page_names, key="nav_page")

    if selected == ADMIN_PAGE:
        _render_admin(services)
    else:
        COMMON_PAGES[selected](services)


if __name__ == "__main__":
    main()