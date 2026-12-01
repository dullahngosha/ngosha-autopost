"""Pata TIKTOK_REFRESH_TOKEN kwa OAuth2 + PKCE (Content Posting API).

Kabla ya kuendesha: weka redirect URI http://localhost:8080/callback kwenye
app yako ya developers.tiktok.com.

Matumizi:
    set TIKTOK_CLIENT_KEY=...      (au utaombwa)
    set TIKTOK_CLIENT_SECRET=...
    python scripts/get_tiktok_token.py
"""

import base64
import hashlib
import http.server
import json
import os
import secrets
import threading
import urllib.parse
import urllib.request
import webbrowser

PORT = 8080
REDIRECT_URI = f"http://localhost:{PORT}/callback"
SCOPES = os.environ.get("TIKTOK_SCOPES", "video.upload")

_result: dict[str, str] = {}


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802
        query = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        _result.update({k: v[0] for k, v in query.items() if v})
        body = "<h2>Imekamilika. Unaweza kufunga tab hii na kurudi kwenye terminal.</h2>"
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(body.encode("utf-8"))
        threading.Thread(target=self.server.shutdown, daemon=True).start()

    def log_message(self, *args) -> None:
        pass


def _post_form(url: str, data: dict[str, str]) -> dict:
    req = urllib.request.Request(
        url,
        data=urllib.parse.urlencode(data).encode(),
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode())


def main() -> None:
    client_key = os.environ.get("TIKTOK_CLIENT_KEY") or input("Client key: ").strip()
    client_secret = os.environ.get("TIKTOK_CLIENT_SECRET") or input("Client secret: ").strip()

    verifier = secrets.token_urlsafe(64)[:64]
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    state = secrets.token_urlsafe(16)

    auth_url = "https://www.tiktok.com/v2/auth/authorize/?" + urllib.parse.urlencode(
        {
            "client_key": client_key,
            "scope": SCOPES,
            "response_type": "code",
            "redirect_uri": REDIRECT_URI,
            "state": state,
            "code_challenge": challenge,
            "code_challenge_method": "S256",
        }
    )

    server = http.server.HTTPServer(("localhost", PORT), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print("Ukurasa wa idhini unafunguka kwenye browser...")
    webbrowser.open(auth_url)
    server.serve_forever()

    if "error" in _result:
        raise SystemExit(f"Kosa: {_result.get('error_description', _result['error'])}")
    if _result.get("state") != state:
        raise SystemExit("Kosa: state hailingani (jaribu tena).")
    code = _result.get("code")
    if not code:
        raise SystemExit("Kosa: hakuna code iliyopatikana.")

    payload = _post_form(
        "https://open.tiktokapis.com/v2/oauth/token/",
        {
            "client_key": client_key,
            "client_secret": client_secret,
            "code": code,
            "grant_type": "authorization_code",
            "redirect_uri": REDIRECT_URI,
            "code_verifier": verifier,
        },
    )
    if "refresh_token" not in payload:
        raise SystemExit(f"Kosa: {json.dumps(payload, ensure_ascii=False)}")

    print("\nWeka hizi kwenye GitHub Secrets:\n")
    print(f"TIKTOK_CLIENT_KEY={client_key}")
    print(f"TIKTOK_CLIENT_SECRET={client_secret}")
    print(f"TIKTOK_REFRESH_TOKEN={payload['refresh_token']}")


if __name__ == "__main__":
    main()
