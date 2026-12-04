"""Record a demo video of the deployed API's Swagger UI with shot-scraper.

Flow: register -> Authorize (log in) -> create an application -> list applications.

A throwaway demo account with a random email and password is generated on every
run. The storyboard that contains them is written to a temporary folder and
deleted at the end, so no credentials are saved in the repository.

Usage (from the repository root):
    python scripts/record_demo.py
    python scripts/record_demo.py --shot-scraper PATH --output PATH
"""

import argparse
import json
import secrets
import subprocess
import sys
import tempfile
from pathlib import Path

BASE_URL = "https://job-tracker-api-ttov.onrender.com/docs"

REGISTER = "#operations-auth-register_auth_register_post"
CREATE = "#operations-applications-create_application_applications_post"
LIST = "#operations-applications-list_applications_applications_get"
SCROLL_TOP = "window.scrollTo({top: 0, behavior: 'smooth'})"

DEFAULT_SHOT_SCRAPER = Path.home() / "tools" / "shot-env" / "Scripts" / "shot-scraper.exe"
DEFAULT_OUTPUT = Path.home() / "Desktop" / "job-tracker-demo.webm"


def q(value: str) -> str:
    """Quote a value for YAML (a JSON string is a valid YAML string)."""
    return json.dumps(value)


def run_operation(op: str, body: str | None = None) -> list[str]:
    """Steps to expand an operation, try it out, execute it and show the response."""
    steps = [
        f"      - click: {q(op + ' .opblock-summary-control')}",
        "      - pause: 0.8",
        f"      - click: {q(op + ' .try-out__btn')}",
        "      - pause: 0.6",
    ]
    if body is not None:
        steps += [
            "      - fill:",
            f"          into: {q(op + ' textarea.body-param__text')}",
            f"          text: {q(body)}",
            "      - pause: 1",
        ]
    steps += [
        f"      - click: {q(op + ' .execute')}",
        f"      - wait_for: {q(op + ' .live-responses-table')}",
        "      - javascript: |",
        f"          document.querySelector({q(op + ' .live-responses-table')})",
        "            .scrollIntoView({behavior: 'smooth', block: 'center'});",
        "      - pause: 2.5",
        f"      - click: {q(op + ' .opblock-summary-control')}",
        "      - pause: 0.6",
    ]
    return steps


def build_storyboard(email: str, password: str, output: Path) -> str:
    register_body = json.dumps({"email": email, "password": password}, indent=2)
    create_body = json.dumps(
        {
            "company": "Lumen Data Solutions S.L.",
            "position": "Junior Backend Developer (Python)",
            "status": "applied",
        },
        indent=2,
    )
    lines = [
        f"output: {q(str(output))}",
        f"url: {q(BASE_URL)}",
        "viewport:",
        "  width: 1280",
        "  height: 800",
        "cursor: true",
        f"wait_for: {q(REGISTER)}",
        "scenes:",
        "  - name: register",
        "    do:",
        "      - pause: 1.5",
        *run_operation(REGISTER, register_body),
        "  - name: authorize",
        "    do:",
        f"      - js: {q(SCROLL_TOP)}",
        "      - pause: 0.8",
        f"      - click: {q('.auth-wrapper .btn.authorize')}",
        "      - pause: 0.8",
        "      - type:",
        f"          into: {q('#oauth_username')}",
        f"          text: {q(email)}",
        "          delay_ms: 40",
        "      - type:",
        f"          into: {q('#oauth_password')}",
        f"          text: {q(password)}",
        "          delay_ms: 40",
        f"      - click: {q('.modal-ux .btn.modal-btn.auth.authorize')}",
        "      - pause: 1.5",
        f"      - click: {q('.modal-ux .btn-done')}",
        "      - pause: 0.8",
        "  - name: create",
        "    do:",
        *run_operation(CREATE, create_body),
        "  - name: list",
        "    do:",
        *run_operation(LIST),
        "      - pause: 1",
    ]
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--shot-scraper", type=Path, default=DEFAULT_SHOT_SCRAPER)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    email = f"candidate.{secrets.token_hex(3)}@example.com"
    password = secrets.token_urlsafe(12)

    with tempfile.TemporaryDirectory() as tmp:
        storyboard = Path(tmp) / "storyboard.yml"
        storyboard.write_text(build_storyboard(email, password, args.output), encoding="utf-8")
        # 120 s timeout: the free Render service can take ~1 min to wake up.
        result = subprocess.run(
            [str(args.shot_scraper), "video", str(storyboard), "--timeout", "120000"]
        )

    if result.returncode == 0:
        print(f"Video saved to {args.output}")
    return result.returncode


if __name__ == "__main__":
    sys.exit(main())
