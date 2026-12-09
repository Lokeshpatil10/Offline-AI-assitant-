from __future__ import annotations

import streamlit as st

from app.auth.exceptions import InvalidCredentialsError
from app.auth.repository import User
from app.ui.helpers import user_message_for

_SESSION_USER = "auth_user"


def current_user() -> User | None:
    return st.session_state.get(_SESSION_USER)


def set_current_user(user: User | None) -> None:
    if user is None:
        st.session_state.pop(_SESSION_USER, None)
    else:
        st.session_state[_SESSION_USER] = user


def is_authenticated() -> bool:
    return current_user() is not None


def render_login(services) -> None:
    """Login screen shown when no user is authenticated in this session."""
    st.subheader("Sign in")
    st.caption("Credentials are checked against local accounts; nothing is "
               "sent over the network.")

    with st.form("login_form"):
        username = st.text_input("Username", key="login_username")
        password = st.text_input("Password", type="password", key="login_password")
        submitted = st.form_submit_button("Sign in", type="primary")

    if submitted:
        try:
            user = services.auth.authenticate(username, password)
        except InvalidCredentialsError as exc:
            st.error(user_message_for(exc))
            services.auth.record(None, "login.failed", username or "?")
            return
        set_current_user(user)
        services.auth.record(user, "login", user.username)
        st.rerun()

    st.divider()
    st.caption("Need an account? Ask an administrator to create one "
               "(or check the ADMIN_USERNAME/ADMIN_PASSWORD settings for "
               "first-run access).")