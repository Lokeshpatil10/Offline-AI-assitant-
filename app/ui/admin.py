from __future__ import annotations

import streamlit as st

from app.auth.repository import ROLE_ADMIN, ROLE_MEMBER
from app.ui.helpers import user_message_for


def render_admin(services) -> None:
    """Admin-only: user accounts, workspaces + membership, audit log."""
    user = st.session_state.get("auth_user")
    if user is None or user.role != ROLE_ADMIN:
        st.error("Administrator permission is required.")
        return

    tab_users, tab_workspaces, tab_audit = st.tabs(
        ["Users", "Workspaces", "Audit log"]
    )

    with tab_users:
        _render_users(services)

    with tab_workspaces:
        _render_workspaces(services)

    with tab_audit:
        _render_audit(services)


def _render_users(services) -> None:
    st.subheader("Users")
    with st.form("create_user_form", clear_on_submit=True):
        col1, col2, col3 = st.columns([2, 2, 1])
        username = col1.text_input("Username")
        password = col2.text_input("Password", type="password")
        role = col3.selectbox("Role", [ROLE_MEMBER, ROLE_ADMIN])
        if st.form_submit_button("Create user", type="primary"):
            try:
                services.auth.create_user(
                    st.session_state["auth_user"],
                    username=username,
                    password=password,
                    role=role,
                )
                services.auth.record(
                    st.session_state["auth_user"],
                    "user.create",
                    username or "?",
                    role,
                )
                st.success(f"Created user `{username}`.")
            except Exception as exc:
                st.error(user_message_for(exc))

    st.divider()
    for record in services.auth.list_users(st.session_state["auth_user"]):
        with st.container(border=True):
            col_a, col_b, col_c = st.columns([2, 1, 1])
            col_a.markdown(f"**{record['username']}**")
            col_b.caption(record["role"])
            new_role = col_c.selectbox(
                "Change role",
                [ROLE_MEMBER, ROLE_ADMIN],
                index=0 if record["role"] == ROLE_MEMBER else 1,
                key=f"role-{record['user_id']}",
                label_visibility="collapsed",
            )
            if new_role != record["role"]:
                try:
                    services.auth.set_role(
                        st.session_state["auth_user"], record["user_id"], new_role
                    )
                    services.auth.record(
                        st.session_state["auth_user"],
                        "role.change",
                        record["username"],
                        new_role,
                    )
                    st.rerun()
                except Exception as exc:
                    st.error(user_message_for(exc))


def _render_workspaces(services) -> None:
    actor = st.session_state["auth_user"]
    st.subheader("Workspaces")
    st.caption("A workspace is a set of documents; a user can only see and "
               "search documents in workspaces they belong to.")

    with st.form("create_workspace_form", clear_on_submit=True):
        name = st.text_input("Workspace name")
        if st.form_submit_button("Create workspace", type="primary"):
            try:
                services.auth.create_workspace(actor, name)
                services.auth.record(actor, "workspace.create", name or "?")
                st.success(f"Workspace `{name}` created.")
            except Exception as exc:
                st.error(user_message_for(exc))

    st.divider()
    for workspace in services.auth.list_workspaces(actor):
        workspace_id = workspace["workspace_id"]
        with st.container(border=True):
            col1, col2 = st.columns([4, 1])
            col1.markdown(f"**{workspace['name']}**")

            members = services.auth.list_members(actor, workspace_id)
            docs = services.auth.repository.document_ids_for_workspace(workspace_id)
            col2.caption(f"{len(members)} members · {len(docs)} documents")

            with st.expander("Manage"):
                col_m, col_d = st.columns(2)
                with col_m:
                    st.markdown("**Members**")
                    users = {
                        u["username"]: u["user_id"]
                        for u in services.auth.list_users(actor)
                    }
                    current = {u["username"] for u in services.auth.list_users(actor)
                               if u["user_id"] in members}
                    selected_members = st.multiselect(
                        "Member accounts",
                        options=list(users),
                        default=current,
                        key=f"members-{workspace_id}",
                    )
                    if st.button("Save members", key=f"save-mem-{workspace_id}"):
                        target = {user_id for name, user_id in users.items()
                                  if name in selected_members}
                        for user_id in set(members) - target:
                            services.auth.remove_member(actor, workspace_id, user_id)
                        for user_id in target - set(members):
                            services.auth.add_member(actor, workspace_id, user_id)
                        services.auth.record(actor, "workspace.members",
                                             workspace["name"])
                        st.rerun()

                with col_d:
                    st.markdown("**Documents**")
                    doc_records = services.documents.list_documents()
                    options = {r.filename: r.document_id for r in doc_records}
                    selected_ids = set(services.auth.repository
                                       .document_ids_for_workspace(workspace_id))
                    selected_docs = st.multiselect(
                        "Documents in this workspace",
                        options=list(options),
                        default=[name for name, doc_id in options.items()
                                 if doc_id in selected_ids],
                        key=f"docs-{workspace_id}",
                    )
                    if st.button("Save documents", key=f"save-docs-{workspace_id}"):
                        target = {doc_id for name, doc_id in options.items()
                                  if name in selected_docs}
                        for doc_id in selected_ids - target:
                            services.auth.unassign_document(actor, doc_id)
                        for doc_id in target - selected_ids:
                            services.auth.assign_document(actor, workspace_id, doc_id)
                        services.auth.record(actor, "workspace.documents",
                                             workspace["name"])
                        st.rerun()

                if st.button("Delete workspace", key=f"del-ws-{workspace_id}"):
                    try:
                        services.auth.delete_workspace(actor, workspace_id)
                        services.auth.record(actor, "workspace.delete", workspace["name"])
                        st.rerun()
                    except Exception as exc:
                        st.error(user_message_for(exc))


def _render_audit(services) -> None:
    st.subheader("Audit log")
    rows = services.auth.list_audit(st.session_state["auth_user"], limit=200)
    if not rows:
        st.info("No audit entries yet.")
        return
    st.dataframe(
        [
            {
                "when": row["created_at"],
                "user": row["username"] or "-",
                "action": row["action"],
                "resource": row["resource"],
                "detail": row["detail"],
            }
            for row in rows
        ],
        use_container_width=True,
        hide_index=True,
    )