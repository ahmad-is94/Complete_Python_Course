"""Entry point for FinTrack — Personal Finance Management System."""

from __future__ import annotations

from ui.app import FinTrackApp


def main() -> None:
    app = FinTrackApp()
    app.mainloop()


if __name__ == "__main__":
    main()
