#!/usr/bin/env python3
"""apple_devices.json ve android_devices.json dosyalarını kaynaklarından yeniden üretir.

Kullanım:  python3 scripts/update_devices.py
Ek paket gerektirmez (Python 3.9+).

Her iki dosyanın yapısı aynıdır:
    { "<model kodu>": [ { "brand": "...", "name": "..." }, ... ] }
"""

import csv
import io
import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

GOOGLE_CSV = "https://storage.googleapis.com/play_public/supported_devices.csv"
APPLEDB = "https://api.appledb.dev/device/main.json"
APPLE_NAMES = (
    "https://raw.githubusercontent.com/kyle-seongwoo-jun/"
    "apple-device-identifiers/main/{}-device-identifiers.json"
)
APPLE_PLATFORMS = ("ios", "watchos", "tvos", "visionos", "mac")

# AppleDB kablo, kılıf, kulaklık gibi ürünleri de içerir; yalnızca cihazları al.
APPLE_IDENTIFIER = re.compile(
    r"(iPhone|iPad|iPod|Watch|AppleTV|RealityDevice|AudioAccessory(Single)?"
    r"|Mac|MacBook|MacBookAir|MacBookPro|Macmini|MacPro|iMac|iMacPro)\d+,\d+"
)
APPLE_NOT_A_PRODUCT = re.compile(r"^Unreleased|^T\d$|virtual machine", re.I)

# Yeni dosya eskisinin bu oranından küçükse kaynak bozulmuş sayılır.
MIN_SIZE_RATIO = 0.95
MUST_CONTAIN = {
    "apple_devices.json": ("iPhone17,2", "Apple", "iPhone 16 Pro Max"),
    "android_devices.json": ("SM-S9480", "Samsung", "Galaxy S26 Ultra"),
}


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "device-names-updater"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()


def as_list(value):
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


# --- Apple -------------------------------------------------------------------

def simplify_apple_name(name):
    """AppleDB adlarından bölge, bağlantı ve kasa boyutu eklerini atar."""
    name = re.sub(r" Wi-Fi( \+ (Cellular|Ethernet))?( \(1 or 2 TB\))?$", "", name)
    name = re.sub(r" \(China mainland\)$", "", name, flags=re.I)
    name = re.sub(r", Unknown Model\)$", ")", name)
    if name.startswith("iPhone"):
        name = re.sub(r" \((?![^)]*generation)[^)]*\)$", "", name)
    if name.startswith("Apple Watch"):
        name = re.sub(r", \d+mm\)$", ")", name)
        name = re.sub(r" \(\d+mm\)$", "", name)
    return name


def build_apple():
    names = {}

    # AppleDB günceldir ve en geniş listedir.
    for device in json.loads(fetch(APPLEDB)):
        if APPLE_NOT_A_PRODUCT.search(device["name"]):
            continue
        for identifier in as_list(device.get("identifier")):
            if APPLE_IDENTIFIER.fullmatch(identifier):
                names.setdefault(identifier, []).append(simplify_apple_name(device["name"]))

    # Bu liste geriden gelir ama adları daha sadedir; bildiği cihazlarda onu kullan.
    for platform in APPLE_PLATFORMS:
        for identifier, value in json.loads(fetch(APPLE_NAMES.format(platform))).items():
            names[identifier] = as_list(value)

    return {
        identifier: [{"brand": "Apple", "name": name} for name in dict.fromkeys(values)]
        for identifier, values in names.items()
    }


# --- Android -----------------------------------------------------------------

def clean(text):
    return re.sub(r"\\(.)", r"\1", text).strip()


def build_android():
    text = fetch(GOOGLE_CSV).decode("utf-16")
    rows = csv.reader(io.StringIO(text, newline=""))
    header = next(rows)
    expected = ["Retail Branding", "Marketing Name", "Device", "Model"]
    if header != expected:
        sys.exit(f"Google CSV başlığı değişmiş: {header}")

    devices = {}
    for brand, name, _device, model in rows:
        brand, name, model = clean(brand), clean(name), clean(model)
        if not model:
            continue
        # "Galaxy A5 (2016)" ile "Galaxy A5(2016)" aynı cihazdır.
        key = re.sub(r"\s+", "", f"{brand}|{name}").casefold()
        variants = devices.setdefault(model, {})
        if key not in variants or len(name) > len(variants[key]["name"]):
            variants[key] = {"brand": brand, "name": name}

    result = {}
    for model, variants in devices.items():
        entries = list(variants.values())
        named = [entry for entry in entries if entry["name"]]
        # Google ad vermemişse model kodunun kendisini ad olarak kullan.
        result[model] = named or [{"brand": e["brand"], "name": model} for e in entries]
    return result


# --- Yazma -------------------------------------------------------------------

def write(filename, devices):
    path = ROOT / filename

    model, brand, name = MUST_CONTAIN[filename]
    if {"brand": brand, "name": name} not in devices.get(model, []):
        sys.exit(f"{filename}: {model} için beklenen '{brand} {name}' bulunamadı, yazılmadı.")

    old_count = len(json.loads(path.read_text("utf-8"))) if path.exists() else 0
    if len(devices) < old_count * MIN_SIZE_RATIO:
        sys.exit(f"{filename}: kayıt {old_count} -> {len(devices)} düştü, yazılmadı.")

    # Her model tek satırda: git diff'leri okunur kalır.
    lines = (
        f"{json.dumps(model, ensure_ascii=False)}:"
        f"{json.dumps(devices[model], ensure_ascii=False, separators=(',', ':'))}"
        for model in sorted(devices)
    )
    path.write_text("{\n" + ",\n".join(lines) + "\n}\n", "utf-8")
    print(f"{filename}: {old_count} -> {len(devices)} model")


def main():
    # Kaynakların hepsi okunmadan dosyalara dokunma.
    apple, android = build_apple(), build_android()
    write("apple_devices.json", apple)
    write("android_devices.json", android)


if __name__ == "__main__":
    main()
