"""External same-host lab recovery rehearsal; no service or production entry point."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "r28bt"))
from qualify import Lab, DISABLED, private_dir, snapshot, identity, copy_tree, require

SCOPE = "SYNTHETIC_OWNER_PRIVATE_LAB_ONLY"


class Rehearsal:
    def __init__(self, root, pinned):
        self.root = root
        private_dir(root)
        self.pinned = pinned
        self.original = Lab(root / "original", pinned)
        self.backup = root / "backup"

    def _backup_exact(self):
        require(identity(snapshot(self.backup, True)) == self.pinned, "backup mismatch")

    def backup_create(self, scope, expected_state):
        require(scope == SCOPE, "no production authority")
        with self.original.locked():
            require(self.original.state() == expected_state and
                    expected_state["selected"] == DISABLED, "backup requires exact disabled state")
            self.original.verify()
            self.backup.mkdir(mode=0o700)  # no overwrite or reuse
            copy_tree(self.original.site(), self.backup, self.pinned, True)
            self._backup_exact()

    def decision(self, scope, expected_state):
        """Return a lab-only decision, not an authorization receipt."""
        if scope != SCOPE:
            return "DENY_SCOPE"
        try:
            with self.original.locked():
                if self.original.state() != expected_state or expected_state["selected"] != DISABLED:
                    return "DENY_STATE"
                self.original.verify()
                self._backup_exact()
        except (OSError, ValueError):
            return "DENY_INTEGRITY"
        return "LAB_PREFLIGHT_READY"

    def restore(self, scope, expected_state):
        """Create a fresh disabled lab solely from verified backup bytes.

        The old lab is never overwritten. A partial restore is not reusable.
        This simulates restoring a payload, not an actual service.
        """
        require(scope == SCOPE, "no production authority")
        with self.original.locked():
            require(self.original.state() == expected_state and
                    expected_state["selected"] == DISABLED, "restore requires exact disabled state")
            self._backup_exact()
            restored = Lab.create(self.root / "restored", self.pinned)
            restored.distribute(self.backup)
            restored.install()
            restored.verify()
            self._backup_exact()
            require(restored.state() == {"epoch": 0, "selected": DISABLED}, "restore must be disabled")
            return restored
