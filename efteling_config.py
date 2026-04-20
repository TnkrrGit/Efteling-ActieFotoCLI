"""
Efteling API configuratie.

Credentials (EFTELING_USERNAME / EFTELING_PASSWORD) worden NIET in deze
file gezet. Gebruik daarvoor een van deze opties:

  1. Environment variables:
        set EFTELING_USERNAME=jouw@mail.nl
        set EFTELING_PASSWORD=jouw-wachtwoord

  2. Een .env file in dezelfde map (wordt automatisch geladen als
     python-dotenv geinstalleerd is):
        EFTELING_USERNAME=jouw@mail.nl
        EFTELING_PASSWORD=jouw-wachtwoord

  3. CLI flags:
        python efteling_cli.py --user jouw@mail.nl --password xxxx list

De onderstaande ENCRYPTED_* constanten komen rechtstreeks uit de
publieke Efteling Android APK (v5.13.1) en zijn geen persoonlijke
gegevens.
"""
from __future__ import annotations

import os

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


EFTELING_USERNAME: str | None = os.environ.get("EFTELING_USERNAME")
EFTELING_PASSWORD: str | None = os.environ.get("EFTELING_PASSWORD")

AWS_REGION = "eu-west-1"

ENCRYPTED_POOL_ID = "zKHd19qr38/Nsd/jnJ2rmeObqw=="
ENCRYPTED_CLIENT_ID = "q9nZp6Oo3KbfnduerK7ZpqGm2Z+p3Kqtqdw="
ENCRYPTED_CLIENT_SECRET = (
    "3qqgnd2p3J2upNqrrN6dpKfdqdyn4JqanKqjoqqhrtinp9qun6Kk16qqpq+goqWooN6f3w=="
)

API_BASE_URL = "https://api.efteling.com/"
API_VERSION = "9"
ENCRYPTED_API_KEY = "3bnY2aHXoK+5wavczKi43M3C3qebmc7M4KebwcLfxsTLmr68yLnbmw=="
