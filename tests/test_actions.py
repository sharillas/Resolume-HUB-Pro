from reso_hub.actions import require_admin, ActionResult


def test_require_admin_passes_when_admin():
    assert require_admin(True) is None


def test_require_admin_blocks_when_not():
    r = require_admin(False)
    assert isinstance(r, ActionResult)
    assert r.ok is False
    assert "administrador" in r.message.lower()
