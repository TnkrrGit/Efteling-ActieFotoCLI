#!/usr/bin/env python3
"""
Efteling Photos Client - herbruikbare module
==============================================

Een volledig werkende Python client die alle DigiPass foto's/video's
van een Efteling account kan ophalen en downloaden.

Endpoints (gereverse-engineered uit APK 5.13.1):
- GET /app/api/digipass                          -> lijst van user's DigiPassen
- GET /app/api/digipass/media                    -> alle foto's/video's
- GET /app/api/digipass/media?fileId=X           -> enkele file
- GET /app/api/digipass/media/preview?poiId=X&photoId=X  -> preview suggesties

Media CDN:
- https://media.pomvom.com/uk/ef/{fileId}/thumb.jpg  -> thumbnail (~13KB)
  (originele kwaliteit is alleen beschikbaar als canDownload=True, wat
   een actieve Digital Photo Pass vereist. Zonder aankoop levert de
   backend geen hogere resolutie)
"""
from __future__ import annotations

import base64
import json
import os
import time
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Optional

import requests

import efteling_config as config
from efteling_auth import EftelingAuth


API_BASE = "https://api.efteling.com"
POMVOM_BASE = "https://media.pomvom.com"


POI_NAMES = {
    "symbolica": "Symbolica",
    "vogelrok": "Vogel Rok",
    "devliegendehollander": "De Vliegende Hollander",
    "pirana": "Piraña",
    "baron1898": "Baron 1898",
    "python": "Python",
    "joris": "Joris en de Draak",
    "fataMorgana": "Fata Morgana",
    "droomvlucht": "Droomvlucht",
    "VV": "De Vliegende Hollander (video)",
    "PV": "Piraña (video)",
    "SV": "Symbolica (video)",
    "VR": "Vogel Rok (video)",
    "BV": "Baron 1898 (video)",
}


def pretty_poi(poi_id: str) -> str:
    if poi_id in POI_NAMES:
        return POI_NAMES[poi_id]
    return poi_id.replace("_", " ").replace("-", " ").title()


def sanitize(name: str) -> str:
    bad = '<>:"/\\|?*'
    return "".join(c if c not in bad else "_" for c in name)


@dataclass
class DigipassInfo:
    digipass_id: str
    currently_active: bool
    updated_on: str
    terms: str = ""

    @classmethod
    def from_api(cls, data: dict) -> "DigipassInfo":
        return cls(
            digipass_id=data.get("digipassId", ""),
            currently_active=bool(data.get("currentlyActive", False)),
            updated_on=data.get("updatedOn", ""),
            terms=data.get("terms", ""),
        )


@dataclass
class MediaItem:
    digipass_id: str
    file_id: str
    poi_id: str
    photo_id: str
    media_type: str  # "photo" or "video"
    can_download: bool
    thumbnail_url: str
    image_url: str
    media_url: str
    visit_date: str
    visible_until: str
    create_datetime: str

    @classmethod
    def from_api(cls, data: dict) -> "MediaItem":
        return cls(
            digipass_id=data.get("digipassId", ""),
            file_id=data.get("fileId", ""),
            poi_id=data.get("poiId", ""),
            photo_id=str(data.get("photoId", "")),
            media_type=data.get("mediaType", "photo"),
            can_download=bool(data.get("canDownload", False)),
            thumbnail_url=data.get("thumbnailUrl", ""),
            image_url=data.get("imageUrl", ""),
            media_url=data.get("mediaUrl", ""),
            visit_date=data.get("visitDate", ""),
            visible_until=data.get("visibleUntil", ""),
            create_datetime=data.get("createDateTime", ""),
        )

    @property
    def poi_name(self) -> str:
        return pretty_poi(self.poi_id)

    @property
    def filename(self) -> str:
        """Logische filename voor lokaal opslaan.

        Pomvom CDN levert momenteel uitsluitend een thumbnail JPEG
        (ook voor video-items). Pas wanneer canDownload=True (actieve
        Digital Photo Pass) levert de backend het echte MP4/hi-res JPG.
        We kiezen daarom de extensie op basis van de daadwerkelijke
        media-URL.
        """
        date = self.visit_date or "unknown"
        safe_poi = sanitize(self.poi_name)
        # Bepaal extensie op basis van URL (CDN serveert thumb.jpg)
        url = (self.media_url or self.thumbnail_url or "").lower()
        if url.endswith(".mp4"):
            ext = "mp4"
        elif url.endswith(".png"):
            ext = "png"
        elif url.endswith(".webp"):
            ext = "webp"
        else:
            ext = "jpg"
        marker = "_video_thumb" if self.media_type == "video" and ext == "jpg" else ""
        return f"{date}_{safe_poi}{marker}_{self.file_id[:8]}.{ext}"


class EftelingPhotosClient:
    """Volledige client voor Efteling foto/DigiPass functionaliteit."""

    APP_VERSION = "5.13.1"
    APP_NAME = "Efteling"
    APP_ID = "nl.efteling.android"
    APP_PLATFORM = "Android"
    APP_LANGUAGE = "nl"
    APP_TIMEZONE = "Europe/Amsterdam"

    def __init__(self, username: Optional[str] = None, password: Optional[str] = None,
                 device_id: Optional[str] = None):
        self.username = username or config.EFTELING_USERNAME
        self.password = password or config.EFTELING_PASSWORD
        self.access_token: Optional[str] = None
        self.device_id = device_id or f"efteling-py-{int(time.time())}"
        self.session = requests.Session()
        self._auth: Optional[EftelingAuth] = None

    def login(self, verbose: bool = True) -> bool:
        """Log in via AWS Cognito User Pool."""
        if not self.username or not self.password:
            print("[AUTH] Geen credentials. Zet EFTELING_USERNAME + "
                  "EFTELING_PASSWORD (env / .env) of geef ze mee.")
            return False
        self._auth = EftelingAuth()
        try:
            tokens = self._auth.login(self.username, self.password, verbose=verbose)
            self.access_token = tokens["access_token"]
            return True
        except Exception as e:
            print(f"[AUTH] Login gefaald: {e}")
            return False

    def _headers(self) -> dict:
        """Genereer alle app headers (zoals de echte app doet)."""
        return {
            "Authorization": f"Bearer {self.access_token}",
            "X-App-Version": self.APP_VERSION,
            "X-App-Name": self.APP_NAME,
            "X-App-ID": self.APP_ID,
            "X-App-Platform": self.APP_PLATFORM,
            "X-App-Language": self.APP_LANGUAGE,
            "Accept-Language": self.APP_LANGUAGE,
            "X-App-Timezone": self.APP_TIMEZONE,
            "X-App-DeviceId": self.device_id,
            "X-Api-Version": "9",
            "X-Api-Key": self._api_key(),
            "Accept": "application/json",
            "User-Agent": "okhttp/4.12.0",
        }

    def _api_key(self) -> str:
        """Decrypt de API key (zelfde algoritme als sources/Nn/b.java)."""
        encrypted = config.ENCRYPTED_API_KEY
        decoded = base64.b64decode(encrypted)
        length = len(decoded)
        temp = bytearray(length)
        for i in range(length):
            temp[(length - i) - 1] = (~decoded[i]) & 0xFF
        result = bytearray(length)
        for i in range(length):
            v = temp[i] + 17
            result[i] = v if v <= 255 else temp[i] - 238
        return result.decode("utf-8")

    def _require_auth(self):
        if not self.access_token:
            raise RuntimeError("Niet ingelogd - roep eerst login() aan")

    # ---------- API calls ----------

    def list_digipasses(self) -> list[DigipassInfo]:
        """Haal alle DigiPassen van de gebruiker op."""
        self._require_auth()
        r = self.session.get(
            f"{API_BASE}/app/api/digipass",
            headers=self._headers(),
            timeout=15,
        )
        r.raise_for_status()
        return [DigipassInfo.from_api(d) for d in r.json()]

    def list_media(self) -> list[MediaItem]:
        """Haal alle foto's/video's op van alle gelinkte DigiPassen."""
        self._require_auth()
        r = self.session.get(
            f"{API_BASE}/app/api/digipass/media",
            headers=self._headers(),
            timeout=15,
        )
        r.raise_for_status()
        return [MediaItem.from_api(d) for d in r.json()]

    def get_media_by_file_id(self, file_id: str) -> Optional[MediaItem]:
        """Haal 1 media item op via fileId."""
        self._require_auth()
        r = self.session.get(
            f"{API_BASE}/app/api/digipass/media",
            params={"fileId": file_id},
            headers=self._headers(),
            timeout=15,
        )
        r.raise_for_status()
        items = r.json()
        if items:
            return MediaItem.from_api(items[0])
        return None

    def get_preview(self, poi_id: str, photo_id: str) -> Optional[dict]:
        """
        Haal preview op voor een specifieke poiId + photoId combinatie.
        Wordt in de app gebruikt als je een QR code scant bij een attractie.
        """
        self._require_auth()
        r = self.session.get(
            f"{API_BASE}/app/api/digipass/media/preview",
            params={"poiId": poi_id, "photoId": photo_id},
            headers=self._headers(),
            timeout=15,
        )
        if r.status_code == 200:
            return r.json()
        return None

    # ---------- Download ----------

    def download_media(self, item: MediaItem, output_dir: str = "downloads") -> str:
        """Download een media item (thumbnail).

        Returns: pad naar opgeslagen bestand.

        LET OP: het gedownloade bestand is de thumbnail (~13KB JPEG).
        De originele kwaliteit (HD foto / HD video) is alleen beschikbaar
        als je een actieve Digital Photo Pass hebt (canDownload=True).
        De backend serveert zonder PhotoPass geen originele varianten.
        """
        os.makedirs(output_dir, exist_ok=True)
        filename = item.filename
        out_path = os.path.join(output_dir, filename)

        url = item.thumbnail_url
        # Thumbnail URL heeft geen auth nodig (public CDN)
        r = self.session.get(url, timeout=30, stream=True)
        r.raise_for_status()
        with open(out_path, "wb") as f:
            for chunk in r.iter_content(8192):
                f.write(chunk)
        return out_path

    def download_all(self, output_dir: str = "downloads", verbose: bool = True) -> list[str]:
        """Download alle beschikbare media van de gebruiker."""
        items = self.list_media()
        if verbose:
            print(f"[DOWNLOAD] {len(items)} items gevonden")
        paths = []
        for i, item in enumerate(items, 1):
            try:
                path = self.download_media(item, output_dir=output_dir)
                if verbose:
                    size = os.path.getsize(path)
                    print(f"  [{i:2d}/{len(items)}] OK  {item.poi_name:<35} -> {path} ({size} bytes)")
                paths.append(path)
            except Exception as e:
                if verbose:
                    print(f"  [{i:2d}/{len(items)}] ERR {item.poi_name}: {e}")
        return paths

    def save_metadata(self, output_path: str = "efteling_metadata.json") -> dict:
        """Sla alle DigiPass + media metadata op als JSON."""
        digipasses = self.list_digipasses()
        media = self.list_media()

        meta = {
            "generated_at": datetime.now().isoformat(),
            "user": self.username,
            "digipasses": [asdict(d) for d in digipasses],
            "media": [asdict(m) for m in media],
            "summary": {
                "digipass_count": len(digipasses),
                "media_count": len(media),
                "photo_count": sum(1 for m in media if m.media_type == "photo"),
                "video_count": sum(1 for m in media if m.media_type == "video"),
                "downloadable_count": sum(1 for m in media if m.can_download),
            },
        }

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(meta, f, indent=2, ensure_ascii=False)
        return meta


# --------------------------------------------------------------------------
# Demo
# --------------------------------------------------------------------------
if __name__ == "__main__":
    client = EftelingPhotosClient()
    if client.login():
        digipasses = client.list_digipasses()
        print(f"\n{len(digipasses)} DigiPassen gevonden:")
        for d in digipasses:
            active = "ACTIEF" if d.currently_active else "INACTIEF"
            print(f"  - {d.digipass_id} [{active}] updated={d.updated_on}")

        media = client.list_media()
        print(f"\n{len(media)} media items gevonden:")
        for m in media:
            mark = "DL" if m.can_download else "--"
            print(f"  [{mark}] {m.media_type:<5} {m.poi_name:<30} {m.visit_date} fileId={m.file_id}")
