"""Pata YOUTUBE_REFRESH_TOKEN kwa kutumia OAuth client ya Desktop.

Matumizi: python scripts/get_youtube_token.py [client_secret.json]
"""

import sys

from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def main() -> None:
    path = sys.argv[1] if len(sys.argv) > 1 else "client_secret.json"
    flow = InstalledAppFlow.from_client_secrets_file(path, SCOPES)
    creds = flow.run_local_server(port=0, prompt="consent")
    info = flow.client_config
    print("\nWeka hizi kwenye GitHub Secrets:\n")
    print(f"YOUTUBE_CLIENT_ID={info['client_id']}")
    print(f"YOUTUBE_CLIENT_SECRET={info['client_secret']}")
    print(f"YOUTUBE_REFRESH_TOKEN={creds.refresh_token}")
    if not creds.refresh_token:
        print("\nONYO: refresh_token haipo. Futa ruhusa za app kwenye akaunti yako kisha jaribu tena.")


if __name__ == "__main__":
    main()
