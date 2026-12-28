from app.db.session import Base
from app import models  # noqa: F401


def test_cms_tables_are_registered():
    expected = {
        "admin_users",
        "site_sections",
        "content_blocks",
        "services",
        "service_features",
        "how_we_work_steps",
        "team_members",
        "contact_settings",
        "contact_inquiries",
    }
    assert expected.issubset(set(Base.metadata.tables))
