#!/usr/bin/env python3
"""
Efteling Photos - Command Line Interface
==========================================

Volledig werkende CLI applicatie die:
  - Inlogt op je Efteling-account (AWS Cognito)
  - Alle gelinkte DigiPassen toont
  - Alle foto's en video's per bezoekdag oplijst
  - Thumbnails downloadt naar lokale folder
  - Metadata als JSON exporteert

Gebruik:
    python efteling_cli.py                        # interactief menu
    python efteling_cli.py list                   # toon alle foto's
    python efteling_cli.py download               # download alle thumbnails
    python efteling_cli.py download --dir ./out   # naar specifieke folder
    python efteling_cli.py export                 # export metadata JSON
    python efteling_cli.py info <fileId>          # info over 1 foto
    python efteling_cli.py preview <poiId> <photoId>  # preview bij attractie

Credentials via efteling_config.py OF via --user/--password flags OF via
omgevingsvariabelen EFTELING_USERNAME / EFTELING_PASSWORD.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import asdict

from efteling_photos_client import EftelingPhotosClient, pretty_poi


BOX_TOP = "+" + "-" * 78 + "+"


def header(title: str) -> None:
    print(BOX_TOP)
    print(f"| {title.center(76)} |")
    print(BOX_TOP)


def get_client(args) -> EftelingPhotosClient:
    user = args.user or os.environ.get("EFTELING_USERNAME")
    pw   = args.password or os.environ.get("EFTELING_PASSWORD")
    client = EftelingPhotosClient(username=user, password=pw)
    if not client.login():
        sys.exit("[FATAL] Inloggen mislukt")
    return client


# -------- commands --------

def cmd_list(args):
    header("EFTELING DIGIPASS - OVERZICHT")
    c = get_client(args)
    digipasses = c.list_digipasses()
    media = c.list_media()

    print(f"\n{'='*80}")
    print(f"DIGIPASSEN ({len(digipasses)})")
    print(f"{'='*80}")
    for d in digipasses:
        active = "ACTIEF" if d.currently_active else "INACTIEF"
        print(f"  {d.digipass_id}  [{active}]  bijgewerkt: {d.updated_on}")

    print(f"\n{'='*80}")
    print(f"MEDIA ({len(media)} items)")
    print(f"{'='*80}")
    print(f"{'#':<3} {'Type':<5} {'DL':<3} {'Datum':<12} {'Attractie':<30} {'fileId'}")
    print("-" * 80)
    for i, m in enumerate(media, 1):
        dl = "JA" if m.can_download else "NEE"
        print(f"{i:<3} {m.media_type:<5} {dl:<3} {m.visit_date:<12} {m.poi_name:<30} {m.file_id}")

    photos = sum(1 for m in media if m.media_type == "photo")
    videos = sum(1 for m in media if m.media_type == "video")
    download_ok = sum(1 for m in media if m.can_download)
    print(f"\n  Totaal: {photos} foto's, {videos} video's")
    print(f"  Originele kwaliteit beschikbaar: {download_ok}/{len(media)}")
    if download_ok == 0 and len(media) > 0:
        print("  (Geen actieve Digital Photo Pass -> alleen thumbnails downloadbaar)")


def cmd_download(args):
    header(f"DOWNLOAD NAAR: {args.dir}")
    c = get_client(args)
    media = c.list_media()
    if not media:
        print("\n[INFO] Geen foto's gevonden om te downloaden.")
        return

    # Filter als --photo-only / --video-only
    if args.photo_only:
        media = [m for m in media if m.media_type == "photo"]
    if args.video_only:
        media = [m for m in media if m.media_type == "video"]
    if args.poi:
        media = [m for m in media if m.poi_id.lower() == args.poi.lower()]

    # Subfolder per bezoekdatum
    os.makedirs(args.dir, exist_ok=True)
    total_bytes = 0
    successful = 0

    print(f"\n{len(media)} items te downloaden...\n")
    for i, m in enumerate(media, 1):
        subdir = os.path.join(args.dir, m.visit_date or "onbekend")
        try:
            path = c.download_media(m, output_dir=subdir)
            size = os.path.getsize(path)
            total_bytes += size
            successful += 1
            print(f"  [{i:2d}/{len(media)}] OK    {m.poi_name:<30} -> {os.path.basename(path)} ({size:,} bytes)")
        except Exception as e:
            print(f"  [{i:2d}/{len(media)}] FOUT  {m.poi_name}: {e}")

    print(f"\n[OK] {successful}/{len(media)} bestanden gedownload ({total_bytes:,} bytes totaal)")
    print(f"     Locatie: {os.path.abspath(args.dir)}")

    if any(not m.can_download for m in media):
        print("\n[WAARSCHUWING] Dit zijn thumbnails (lage resolutie).")
        print("                Originele kwaliteit vereist een Digital Photo Pass.")


def cmd_export(args):
    header("METADATA EXPORT")
    c = get_client(args)
    path = args.output or "efteling_metadata.json"
    meta = c.save_metadata(path)
    s = meta["summary"]
    print(f"\n[OK] Metadata opgeslagen: {path}")
    print(f"     DigiPasses: {s['digipass_count']}")
    print(f"     Media:      {s['media_count']} ({s['photo_count']} foto's + {s['video_count']} video's)")
    print(f"     Origineel beschikbaar: {s['downloadable_count']}")


def cmd_info(args):
    header(f"INFO: {args.file_id}")
    c = get_client(args)
    item = c.get_media_by_file_id(args.file_id)
    if not item:
        print(f"\n[INFO] Geen media gevonden voor fileId {args.file_id}")
        return
    print(json.dumps(asdict(item), indent=2, ensure_ascii=False, default=str))


def cmd_preview(args):
    header(f"PREVIEW: poi={args.poi_id} photoId={args.photo_id}")
    c = get_client(args)
    preview = c.get_preview(args.poi_id, args.photo_id)
    if not preview:
        print(f"\n[INFO] Geen preview gevonden")
        return
    print(json.dumps(preview, indent=2, ensure_ascii=False))


def cmd_interactive(args):
    """Interactieve menu modus."""
    header("EFTELING PHOTOS - INTERACTIEF")
    c = get_client(args)
    digipasses = c.list_digipasses()
    media = c.list_media()

    while True:
        print(f"\n{'-'*80}")
        print(f" DigiPasses: {len(digipasses)} | Media: {len(media)} items "
              f"({sum(1 for m in media if m.media_type == 'photo')} foto's, "
              f"{sum(1 for m in media if m.media_type == 'video')} video's)")
        print(f"{'-'*80}")
        print(" 1) Toon DigiPass overzicht")
        print(" 2) Toon alle media")
        print(" 3) Download alle thumbnails")
        print(" 4) Download media per attractie")
        print(" 5) Toon info over 1 media item")
        print(" 6) Export metadata naar JSON")
        print(" 7) Vernieuwen (refresh)")
        print(" 0) Stoppen")
        choice = input("\nKeuze: ").strip()

        if choice == "1":
            for d in digipasses:
                active = "ACTIEF" if d.currently_active else "INACTIEF"
                print(f"  {d.digipass_id} [{active}]")

        elif choice == "2":
            for i, m in enumerate(media, 1):
                dl = "JA" if m.can_download else "NO"
                print(f"  {i:2d}. [{m.media_type}] [{dl}] {m.visit_date} | "
                      f"{m.poi_name:<25} | {m.file_id}")

        elif choice == "3":
            out = input("Doelmap [downloads]: ").strip() or "downloads"
            for i, m in enumerate(media, 1):
                subdir = os.path.join(out, m.visit_date or "onbekend")
                try:
                    path = c.download_media(m, output_dir=subdir)
                    print(f"  [{i}] OK  {m.poi_name:<30} -> {os.path.basename(path)}")
                except Exception as e:
                    print(f"  [{i}] ERR {m.poi_name}: {e}")

        elif choice == "4":
            pois = sorted(set(m.poi_id for m in media))
            for i, p in enumerate(pois, 1):
                print(f"  {i}. {pretty_poi(p)} ({p})")
            idx = input("Kies nummer: ").strip()
            try:
                poi = pois[int(idx) - 1]
            except Exception:
                print("  Ongeldige keuze")
                continue
            subset = [m for m in media if m.poi_id == poi]
            out = input("Doelmap [downloads]: ").strip() or "downloads"
            for m in subset:
                try:
                    path = c.download_media(m, out)
                    print(f"  OK -> {path}")
                except Exception as e:
                    print(f"  ERR: {e}")

        elif choice == "5":
            idx = input("Nummer van media (1-based): ").strip()
            try:
                m = media[int(idx) - 1]
            except Exception:
                print("  Ongeldige keuze")
                continue
            print(json.dumps(asdict(m), indent=2, ensure_ascii=False))

        elif choice == "6":
            path = input("Bestandspad [efteling_metadata.json]: ").strip() or "efteling_metadata.json"
            meta = c.save_metadata(path)
            print(f"  Opgeslagen: {path} ({meta['summary']['media_count']} items)")

        elif choice == "7":
            digipasses = c.list_digipasses()
            media = c.list_media()
            print(f"  Vernieuwd.")

        elif choice == "0":
            print("Tot ziens!")
            break
        else:
            print("  Onbekende keuze")


# -------- main --------

def main():
    ap = argparse.ArgumentParser(
        description="Efteling Photos CLI - toegang tot je DigiPass foto's/video's",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    ap.add_argument("--user", help="Efteling email (override config)")
    ap.add_argument("--password", help="Efteling wachtwoord (override config)")

    sub = ap.add_subparsers(dest="cmd")

    sub.add_parser("list", help="Toon alle DigiPassen en media")

    dl = sub.add_parser("download", help="Download thumbnails naar folder")
    dl.add_argument("--dir", default="downloads", help="Doelmap (default: downloads)")
    dl.add_argument("--photo-only", action="store_true", help="Alleen foto's")
    dl.add_argument("--video-only", action="store_true", help="Alleen videos")
    dl.add_argument("--poi", help="Filter op specifieke poiId (bv. 'symbolica')")

    ex = sub.add_parser("export", help="Export alle metadata naar JSON")
    ex.add_argument("--output", default="efteling_metadata.json", help="Output bestand")

    info = sub.add_parser("info", help="Toon details van 1 media item")
    info.add_argument("file_id")

    prev = sub.add_parser("preview", help="Haal preview op voor attractie+photoId")
    prev.add_argument("poi_id")
    prev.add_argument("photo_id")

    args = ap.parse_args()

    if not args.cmd:
        cmd_interactive(args)
        return

    commands = {
        "list": cmd_list,
        "download": cmd_download,
        "export": cmd_export,
        "info": cmd_info,
        "preview": cmd_preview,
    }
    commands[args.cmd](args)


if __name__ == "__main__":
    main()
