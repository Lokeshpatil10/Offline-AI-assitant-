from __future__ import annotations

import pytest

from app.auth.access import AccessControl
from app.auth.exceptions import (
    AuthError,
    InvalidCredentialsError,
    PermissionDeniedError,
    UserAlreadyExistsError,
    WorkspaceNotFoundError,
)
from app.auth.repository import ROLE_ADMIN, ROLE_MEMBER
from app.auth.service import AuthService


@pytest.fixture
def auth(tmp_path) -> AuthService:
    return AuthService(tmp_path / "auth.db")


def _bootstrap(auth: AuthService, username="admin", password="pw12345"):
    return auth.bootstrap_admin(username=username, password=password)["user"]


class TestBootstrapAdmin:
    def test_creates_first_admin(self, auth) -> None:
        result = auth.bootstrap_admin(password="pw12345")
        assert result["user"].role == ROLE_ADMIN
        assert result["generated_password"] is False

    def test_generates_random_password_when_empty(self, auth) -> None:
        result = auth.bootstrap_admin(username="admin", password="")
        assert result["generated_password"] is True

    def test_is_idempotent(self, auth) -> None:
        auth.bootstrap_admin(password="pw12345")
        again = auth.bootstrap_admin(password="pw99999")
        assert again["generated_password"] is False
        assert auth.repository.count_users() == 1
        # Original password still works; bootstrap did not replace it.
        auth.authenticate("admin", "pw12345")

    def test_existing_admin_distinguishes_users(self, auth) -> None:
        admin = _bootstrap(auth)
        # has_admin must be True even after creating member users
        auth.create_user(admin, username="member1", password="memberpw", role=ROLE_MEMBER)
        again = auth.bootstrap_admin(password="ignored")
        assert again["generated_password"] is False


class TestAuthentication:
    def test_valid_credentials_returns_user(self, auth) -> None:
        created = _bootstrap(auth)
        user = auth.authenticate("admin", "pw12345")
        assert user.user_id == created.user_id
        assert user.username == "admin"
        assert user.role == ROLE_ADMIN

    def test_wrong_password_raises(self, auth) -> None:
        _bootstrap(auth)
        with pytest.raises(InvalidCredentialsError):
            auth.authenticate("admin", "nope")

    def test_unknown_user_raises(self, auth) -> None:
        with pytest.raises(InvalidCredentialsError):
            auth.authenticate("ghost", "nope")


class TestUserManagement:
    def test_create_user_requires_admin(self, auth) -> None:
        with pytest.raises(PermissionDeniedError):
            auth.create_user(None, username="x", password="pw", role=ROLE_MEMBER)

    def test_create_and_list_users(self, auth) -> None:
        admin = _bootstrap(auth)
        auth.create_user(admin, "bob", "bobpw", ROLE_MEMBER)
        users = auth.list_users(admin)
        assert {u["username"] for u in users} == {"admin", "bob"}

    def test_duplicate_username_raises(self, auth) -> None:
        admin = _bootstrap(auth)
        with pytest.raises(UserAlreadyExistsError):
            auth.create_user(admin, "admin", "pw", ROLE_MEMBER)

    def test_invalid_role_rejected(self, auth) -> None:
        admin = _bootstrap(auth)
        with pytest.raises(AuthError):
            auth.create_user(admin, "troll", "pw", "superuser")

    def test_list_users_requires_admin(self, auth) -> None:
        with pytest.raises(PermissionDeniedError):
            auth.list_users(_member_user(auth))

    def test_cannot_demote_last_admin(self, auth) -> None:
        admin = _bootstrap(auth)
        with pytest.raises(AuthError):
            auth.set_role(admin, admin.user_id, ROLE_MEMBER)


def _member_user(auth: AuthService):
    admin = _bootstrap(auth)
    member = auth.create_user(admin, "member", "memberpw", ROLE_MEMBER)
    return member


class TestWorkspaces:
    def test_member_cannot_manage_workspaces(self, auth) -> None:
        member = _member_user(auth)
        with pytest.raises(PermissionDeniedError):
            auth.create_workspace(member, "HR")

    def test_admin_creates_and_lists(self, auth) -> None:
        admin = _bootstrap(auth)
        ws = auth.create_workspace(admin, "HR")
        assert auth.list_workspaces(admin) == [ws]

    def test_delete_missing_workspace_raises(self, auth) -> None:
        admin = _bootstrap(auth)
        with pytest.raises(WorkspaceNotFoundError):
            auth.delete_workspace(admin, "nope")

    def test_empty_name_rejected(self, auth) -> None:
        admin = _bootstrap(auth)
        with pytest.raises(AuthError):
            auth.create_workspace(admin, "   ")


class TestMembership:
    def test_add_and_list_members(self, auth) -> None:
        admin = _bootstrap(auth)
        member = auth.create_user(admin, "m", "mpw", ROLE_MEMBER)
        ws = auth.create_workspace(admin, "Ops")
        auth.add_member(admin, ws["workspace_id"], member.user_id)
        assert auth.list_members(admin, ws["workspace_id"]) == [member.user_id]

    def test_add_missing_user_raises(self, auth) -> None:
        admin = _bootstrap(auth)
        ws = auth.create_workspace(admin, "Ops")
        with pytest.raises(AuthError):
            auth.add_member(admin, ws["workspace_id"], "no-such-user")

    def test_remove_member(self, auth) -> None:
        admin = _bootstrap(auth)
        member = auth.create_user(admin, "m", "mpw", ROLE_MEMBER)
        ws = auth.create_workspace(admin, "Ops")
        auth.add_member(admin, ws["workspace_id"], member.user_id)
        auth.remove_member(admin, ws["workspace_id"], member.user_id)
        assert auth.list_members(admin, ws["workspace_id"]) == []


class TestAudit:
    def test_record_and_list(self, auth) -> None:
        admin = _bootstrap(auth)
        auth.record(admin, "login", "admin")
        auth.record(None, "login.failed", "someone")
        rows = auth.list_audit(admin)
        assert len(rows) == 2
        assert rows[0]["action"] == "login.failed"  # newest first

    def test_member_cannot_list_audit(self, auth) -> None:
        member = _member_user(auth)
        with pytest.raises(PermissionDeniedError):
            auth.list_audit(member)


class TestAccessControl:
    def test_admin_sees_all_documents(self, auth, tmp_path) -> None:
        admin = _bootstrap(auth)
        documents = _fake_documents(tmp_path, ids=["d1", "d2"])
        ac = AccessControl(auth, documents)
        assert ac.visible_document_ids(admin) == ["d1", "d2"]

    def test_member_sees_only_workspace_documents(self, auth, tmp_path) -> None:
        admin = _bootstrap(auth)
        member = auth.create_user(admin, "m", "mpw", ROLE_MEMBER)
        ws = auth.create_workspace(admin, "HR")
        ws2 = auth.create_workspace(admin, "Eng")
        auth.add_member(admin, ws["workspace_id"], member.user_id)
        auth.assign_document(admin, ws["workspace_id"], "d1")
        auth.assign_document(admin, ws["workspace_id"], "d2")
        auth.assign_document(admin, ws2["workspace_id"], "d3")

        documents = _fake_documents(tmp_path, ids=["d1", "d2", "d3"])
        ac = AccessControl(auth, documents)
        assert ac.visible_document_ids(member) == ["d1", "d2"]
        assert ac.can_read(member, "d1") is True
        assert ac.can_read(member, "d3") is False

    def test_member_with_no_workspace_sees_nothing(self, auth, tmp_path) -> None:
        admin = _bootstrap(auth)
        member = auth.create_user(admin, "m", "mpw", ROLE_MEMBER)
        auth.create_workspace(admin, "HR")
        documents = _fake_documents(tmp_path, ids=["d1"])
        ac = AccessControl(auth, documents)
        assert ac.visible_document_ids(member) == []

    def test_ingest_requires_admin(self, auth, tmp_path) -> None:
        admin = _bootstrap(auth)
        member = auth.create_user(admin, "m", "mpw", ROLE_MEMBER)
        documents = _fake_documents(tmp_path, ids=[])
        ac = AccessControl(auth, documents)
        with pytest.raises(PermissionDeniedError):
            ac.ingest(member, tmp_path / "x.pdf")


class _FakeDocuments:
    """Minimal stand-in for DocumentService used by AccessControl tests."""

    def __init__(self, records):
        self._records = records

    def list_documents(self):
        return self._records

    def ingest_file(self, file_path):
        class Result:
            record = None
        return Result()

    def delete_document(self, document_id):
        return False


def _fake_documents(tmp_path, ids):
    from app.documents.document_repository import DocumentRecord

    records = [
        DocumentRecord(
            document_id=doc_id,
            filename=f"{doc_id}.pdf",
            file_path=str(tmp_path / f"{doc_id}.pdf"),
            file_hash=doc_id,
            num_pages=1,
            num_chunks=1,
            status="indexed",
            created_at="2026-01-01T00:00:00",
            updated_at="2026-01-01T00:00:00",
        )
        for doc_id in ids
    ]
    return _FakeDocuments(records)