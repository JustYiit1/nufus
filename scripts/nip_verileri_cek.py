#!/usr/bin/env python3
"""Fetch missing demographic datasets from https://nip.tuik.gov.tr/ and export
them into data/<ID>.js + data/katalog_ek.js compatible with baglan.js.
"""

from __future__ import annotations

import html
import json
import os
import re
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")
BASE_NIP = "https://nip.tuik.gov.tr"
BASE_FS = "https://firestore.googleapis.com/v1/projects/tuikaksoy/databases/(default)/documents"

# Official Turkish plate order (01..81) -> province names matching HARITA.iller
PLATE_TO_NAME = {
    1: "Adana", 2: "Adıyaman", 3: "Afyonkarahisar", 4: "Ağrı", 5: "Amasya",
    6: "Ankara", 7: "Antalya", 8: "Artvin", 9: "Aydın", 10: "Balıkesir",
    11: "Bilecik", 12: "Bingöl", 13: "Bitlis", 14: "Bolu", 15: "Burdur",
    16: "Bursa", 17: "Çanakkale", 18: "Çankırı", 19: "Çorum", 20: "Denizli",
    21: "Diyarbakır", 22: "Edirne", 23: "Elazığ", 24: "Erzincan", 25: "Erzurum",
    26: "Eskişehir", 27: "Gaziantep", 28: "Giresun", 29: "Gümüşhane", 30: "Hakkari",
    31: "Hatay", 32: "Isparta", 33: "Mersin", 34: "İstanbul", 35: "İzmir",
    36: "Kars", 37: "Kastamonu", 38: "Kayseri", 39: "Kırklareli", 40: "Kırşehir",
    41: "Kocaeli", 42: "Konya", 43: "Kütahya", 44: "Malatya", 45: "Manisa",
    46: "Kahramanmaraş", 47: "Mardin", 48: "Muğla", 49: "Muş", 50: "Nevşehir",
    51: "Niğde", 52: "Ordu", 53: "Rize", 54: "Sakarya", 55: "Samsun",
    56: "Siirt", 57: "Sinop", 58: "Sivas", 59: "Tekirdağ", 60: "Tokat",
    61: "Trabzon", 62: "Tunceli", 63: "Şanlıurfa", 64: "Uşak", 65: "Van",
    66: "Yozgat", 67: "Zonguldak", 68: "Aksaray", 69: "Bayburt", 70: "Karaman",
    71: "Kırıkkale", 72: "Batman", 73: "Şırnak", 74: "Bartın", 75: "Ardahan",
    76: "Iğdır", 77: "Yalova", 78: "Karabük", 79: "Kilis", 80: "Osmaniye",
    81: "Düzce",
}


def tr_norm(s: str) -> str:
    s = html.unescape(s or "").strip()
    s = s.replace("İ", "i").replace("I", "ı").lower()
    for a, b in [("ç", "c"), ("ğ", "g"), ("ı", "i"), ("ö", "o"), ("ş", "s"), ("ü", "u")]:
        s = s.replace(a, b)
    s = re.sub(r"\s+", " ", s)
    return s


def http_get(url: str, timeout: int = 45) -> bytes:
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception:
            if attempt == 2:
                raise
            time.sleep(2)


def http_post(path: str, params: dict | list | None = None, timeout: int = 60) -> str:
    data = urllib.parse.urlencode(params or {}, doseq=True).encode("utf-8")
    for attempt in range(3):
        try:
            req = urllib.request.Request(BASE_NIP + path, data=data, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read().decode("utf-8", "replace")
        except Exception:
            if attempt == 2:
                raise
            time.sleep(2)


def load_harita_map() -> tuple[dict[str, str], dict[int, str]]:
    dz = json.loads(http_get(BASE_FS + "/paketler/_dizin").decode("utf-8"))["fields"]
    _, n, _ = dz["harita"]["stringValue"].split("|")
    har = json.loads("".join(
        json.loads(http_get(f"{BASE_FS}/paketler/harita__{i}").decode("utf-8"))["fields"]["json"]["stringValue"]
        for i in range(int(n))
    ))
    name_to_kod: dict[str, str] = {"turkiye": "TR", "toplam": "TR"}
    for p in har["iller"]:
        name_to_kod[tr_norm(p["ad"])] = p["kod"]
    # Known aliases on TUIK portal
    name_to_kod["icel"] = name_to_kod["mersin"]
    name_to_kod["afyon"] = name_to_kod["afyonkarahisar"]
    plate_to_kod = {pl: name_to_kod[tr_norm(nm)] for pl, nm in PLATE_TO_NAME.items()}
    return name_to_kod, plate_to_kod


def parse_tr_num(val: str) -> int | float | None:
    s = html.unescape(val or "").strip()
    if not s or s in ("-", "–", "...", "..", "Yok", "nan"):
        return None
    s = s.replace("\xa0", "").replace(" ", "")
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
        v = float(s)
        return int(v) if v.is_integer() else round(v, 4)
    s = s.replace(".", "")
    try:
        return int(s)
    except ValueError:
        try:
            return round(float(s), 4)
        except ValueError:
            return None


def parse_html_table(markup: str) -> tuple[list[list[str]], list[list[str]]]:
    headers: list[list[str]] = []
    rows: list[list[str]] = []
    tbody_m = re.search(r"<tbody[^>]*>(.*?)</tbody>", markup, re.S | re.I)
    thead_m = re.search(r"<thead[^>]*>(.*?)</thead>", markup, re.S | re.I)
    if thead_m:
        for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", thead_m.group(1), re.S | re.I):
            cells = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", c))).strip()
                     for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", tr, re.S | re.I)]
            if cells:
                headers.append(cells)
    body_html = tbody_m.group(1) if tbody_m else markup
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", body_html, re.S | re.I):
        if "<th" in tr.lower() and not tbody_m:
            continue
        cells = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", c))).strip()
                 for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", tr, re.S | re.I)]
        if cells:
            rows.append(cells)
    return headers, rows


def fetch_table_rows(name: str, values: list[str]) -> list[list[str]]:
    all_rows: list[list[str]] = []
    for val in values:
        markup = http_post("/Home/GetInformation", {"status": 1, "name": name, "value": val})
        _, rows = parse_html_table(markup)
        all_rows.extend(rows)
    return all_rows


def build_il_table(
    rows_parsed: list[tuple[str, str, tuple[int, ...], int | float]],
    name_to_kod: dict[str, str],
) -> dict:
    periods = sorted({p for _, p, _, _ in rows_parsed}, key=lambda x: (len(x), x))
    p_idx = {p: i for i, p in enumerate(periods)}
    il_set = {kod for kod, _, _, _ in rows_parsed}
    ils = (["TR"] if "TR" in il_set else []) + sorted([k for k in il_set if k != "TR"])
    il_idx = {k: i for i, k in enumerate(ils)}
    seen: dict[tuple[int, int, tuple[int, ...]], int | float] = {}
    for kod, per, dims, val in rows_parsed:
        seen[(il_idx[kod], p_idx[per], dims)] = val
    out_rows = [[i_k, i_p, *dims, v] for (i_k, i_p, dims), v in sorted(seen.items())]
    return {"p": periods, "il": ils, "r": out_rows}


def build_non_il_table(
    rows_parsed: list[tuple[str, tuple[int, ...], int | float]],
) -> dict:
    periods = sorted({p for p, _, _ in rows_parsed}, key=lambda x: (len(x), x))
    p_idx = {p: i for i, p in enumerate(periods)}
    seen: dict[tuple[int, tuple[int, ...]], int | float] = {}
    for per, dims, val in rows_parsed:
        seen[(p_idx[per], dims)] = val
    out_rows = [[-1, i_p, *dims, v] for (i_p, dims), v in sorted(seen.items())]
    return {"p": periods, "il": [], "r": out_rows}


def map_il(raw_name: str, name_to_kod: dict[str, str]) -> str | None:
    key = tr_norm(raw_name)
    if key in name_to_kod:
        return name_to_kod[key]
    return None


def fetch_dogum_yeri(name_to_kod: dict[str, str], plate_to_kod: dict[int, str]):
    print("Fetching DogumYeriNufusForTable...")
    all_recs = []
    start = 0
    length = 5000
    total = None
    while total is None or start < total:
        res = json.loads(http_post("/Home/DogumYeriNufusForTable", {
            "ilAdi": "Hepsi",
            "dogumYeriAd": "Hepsi",
            "draw": 1,
            "start": start,
            "length": length,
            "search[value]": "",
        }, timeout=60))
        total = res["recordsTotal"]
        batch = res["data"]
        if not batch:
            break
        all_recs.extend(batch)
        start += len(batch)
        print(f"  DogumYeriNufusForTable: {start}/{total}")

    # Aggregate by (year, il_kod, category) -> [toplam, erkek, kadin]
    # Categories: 0=Toplam, 1=Doğduğu ilde yaşayan, 2=Başka ilde doğan, 3=Yurt dışı doğumlu, 4=Bilinmeyen
    agg: dict[tuple[str, str, int], list[int]] = {}
    tr_agg: dict[tuple[str, int], list[int]] = {}

    def add(d, key, t, e, k):
        cur = d.setdefault(key, [0, 0, 0])
        cur[0] += t
        cur[1] += e
        cur[2] += k

    for rec in all_recs:
        yr = str(rec["Yil"])
        il_no = rec.get("IlKayitNo")
        il_kod = plate_to_kod.get(il_no) if il_no in plate_to_kod else map_il(rec.get("IlAdi", ""), name_to_kod)
        if not il_kod:
            continue
        dy_kod = rec.get("DogumYeriKod")
        dy_ad = tr_norm(rec.get("DogumYeriAd", ""))
        if "yurtdisi" in dy_ad or dy_kod == 998:
            cat = 3
        elif "bilinmeyen" in dy_ad or dy_kod == 999:
            cat = 4
        elif dy_kod == il_no or dy_ad == tr_norm(rec.get("IlAdi", "")):
            cat = 1
        else:
            cat = 2
        t = int(rec["Toplam"] or 0)
        e = int(rec["Erkek"] or 0)
        k = int(rec["Kadin"] or 0)
        add(agg, (yr, il_kod, 0), t, e, k)
        add(agg, (yr, il_kod, cat), t, e, k)
        add(tr_agg, (yr, 0), t, e, k)
        add(tr_agg, (yr, cat), t, e, k)

    parsed = []
    for (yr, il_kod, cat), vals in agg.items():
        for sex_i, v in enumerate(vals):
            parsed.append((il_kod, yr, (sex_i, cat), v))
    for (yr, cat), vals in tr_agg.items():
        for sex_i, v in enumerate(vals):
            parsed.append(("TR", yr, (sex_i, cat), v))

    meta = {
        "id": "NIP_DOGUM_YERI",
        "ad": "İllere ve doğum yerine göre nüfus",
        "g": "Doğum yeri",
        "il": True,
        "ent": -1,
        "dims": [
            {"id": "SEX", "ad": "Cinsiyet", "k": [["_T", "Toplam"], ["1", "Erkek"], ["2", "Kadın"]], "v": 0},
            {"id": "DOGUM_YERI", "ad": "Doğum yeri", "k": [
                ["_T", "Toplam"],
                ["AYNI_IL", "Doğduğu ilde ikamet eden"],
                ["DIGER_IL", "Başka ilde doğan"],
                ["YURTDISI", "Yurt dışı doğumlu"],
                ["_U", "Bilinmeyen"],
            ], "v": 0},
        ],
    }
    return meta, build_il_table(parsed, name_to_kod)


def fetch_country_table(nip_name: str, tid: str, ad: str, g: str, dim_id: str, dim_ad: str):
    print(f"Fetching {nip_name}...")
    rows = fetch_table_rows(nip_name, ["Hepsi"])
    # cols: [Yıl, Ülke, Toplam, Erkek, Kadın]
    countries = []
    seen_c = set()
    for r in rows:
        if len(r) < 5:
            continue
        c = html.unescape(r[1]).strip()
        if c and c not in seen_c:
            seen_c.add(c)
            countries.append(c)
    countries.sort()
    c_idx = {c: i for i, c in enumerate(countries)}
    parsed = []
    for r in rows:
        if len(r) < 5:
            continue
        yr = r[0].strip()
        c = html.unescape(r[1]).strip()
        if not yr.isdigit() or c not in c_idx:
            continue
        for sex_i, col_i in enumerate([2, 3, 4]):
            v = parse_tr_num(r[col_i])
            if v is not None:
                parsed.append((yr, (c_idx[c], sex_i), v))
    meta = {
        "id": tid,
        "ad": ad,
        "g": g,
        "il": False,
        "ent": 0,
        "dims": [
            {"id": dim_id, "ad": dim_ad, "k": [[c, c] for c in countries], "v": 0},
            {"id": "SEX", "ad": "Cinsiyet", "k": [["_T", "Toplam"], ["1", "Erkek"], ["2", "Kadın"]], "v": 0},
        ],
    }
    return meta, build_non_il_table(parsed)


def fetch_bina_konut_2021(
    nip_name: str, tid: str, ad: str, dim_id: str, dim_ad: str,
    col_map: list[tuple[int, str, str]], name_to_kod: dict[str, str]
):
    print(f"Fetching {nip_name} (2021)...")
    rows = fetch_table_rows(nip_name, ["", "Hepsi"])
    parsed = []
    for r in rows:
        if len(r) <= max(c[0] for c in col_map):
            continue
        kod = map_il(r[0], name_to_kod)
        if not kod:
            continue
        for d_i, (col_i, _, _) in enumerate(col_map):
            v = parse_tr_num(r[col_i])
            if v is not None:
                parsed.append((kod, "2021", (d_i,), v))
    meta = {
        "id": tid,
        "ad": ad,
        "g": "Bina ve konut",
        "il": True,
        "ent": -1,
        "dims": [
            {"id": dim_id, "ad": dim_ad, "k": [[code, lbl] for _, code, lbl in col_map], "v": 0}
        ],
    }
    return meta, build_il_table(parsed, name_to_kod)


def fetch_kolaylik(name_to_kod: dict[str, str]):
    print("Fetching Kolaylik (2021)...")
    rows = fetch_table_rows("Kolaylik", ["", "Hepsi"])
    # cols: [İl Adı, Kolaylık Türü, Toplam, Konut Dışında, Konut İçinde, Yok]
    types = ["Borulu Su Sistemi", "Tuvalet", "Banyo"]
    t_idx = {tr_norm(t): i for i, t in enumerate(types)}
    statuses = [("_T", "Toplam"), ("ICINDE", "Konut İçinde"), ("DISINDA", "Konut Dışında"), ("YOK", "Yok")]
    col_for_status = [2, 4, 3, 5]
    parsed = []
    for r in rows:
        if len(r) < 6:
            continue
        kod = map_il(r[0], name_to_kod)
        ti = t_idx.get(tr_norm(r[1]))
        if not kod or ti is None:
            continue
        for s_i, col_i in enumerate(col_for_status):
            v = parse_tr_num(r[col_i])
            if v is not None:
                parsed.append((kod, "2021", (ti, s_i), v))
    meta = {
        "id": "NIP_KONUT_KOLAYLIK",
        "ad": "Konuttaki kullanım kolaylıklarına göre hanehalkı sayısı",
        "g": "Bina ve konut",
        "il": True,
        "ent": -1,
        "dims": [
            {"id": "KOLAYLIK_TURU", "ad": "Kolaylık türü", "k": [[t, t] for t in types], "v": 0},
            {"id": "DURUM", "ad": "Durum", "k": [[c, l] for c, l in statuses], "v": 0},
        ],
    }
    return meta, build_il_table(parsed, name_to_kod)


def fetch_yearly_multi(
    nip_name: str, tid: str, ad: str, g: str, dim_id: str, dim_ad: str,
    col_map: list[tuple[int, str, str]], name_to_kod: dict[str, str]
):
    print(f"Fetching {nip_name}...")
    rows = fetch_table_rows(nip_name, ["", "Hepsi"])
    parsed = []
    for r in rows:
        if len(r) <= max(c[0] for c in col_map):
            continue
        yr = r[0].strip()
        if not yr.isdigit():
            continue
        kod = map_il(r[1], name_to_kod)
        if not kod:
            continue
        for d_i, (col_i, _, _) in enumerate(col_map):
            v = parse_tr_num(r[col_i])
            if v is not None:
                parsed.append((kod, yr, (d_i,), v))
    meta = {
        "id": tid,
        "ad": ad,
        "g": g,
        "il": True,
        "ent": -1,
        "dims": [
            {"id": dim_id, "ad": dim_ad, "k": [[code, lbl] for _, code, lbl in col_map], "v": 0}
        ],
    }
    return meta, build_il_table(parsed, name_to_kod)


def fetch_uluslararasi_il(name_to_kod: dict[str, str]):
    print("Fetching UluslarArasiIl...")
    rows = fetch_table_rows("UluslarArasiIl", ["", "Hepsi"])
    # cols: [Yıl, Düzey, Gelen, Erkek Gelen, Kadın Gelen, Giden, Erkek Giden, Kadın Giden]
    parsed = []
    for r in rows:
        if len(r) < 8 or not r[0].strip().isdigit():
            continue
        yr = r[0].strip()
        kod = map_il(r[1], name_to_kod)
        if not kod:
            continue
        vals = [parse_tr_num(r[i]) for i in range(2, 8)]
        if any(v is None for v in vals):
            continue
        g_t, g_e, g_k, d_t, d_e, d_k = vals
        # dir: 0=Gelen, 1=Giden, 2=Net dış göç
        for s_i, (gv, dv) in enumerate([(g_t, d_t), (g_e, d_e), (g_k, d_k)]):
            parsed.append((kod, yr, (0, s_i), gv))
            parsed.append((kod, yr, (1, s_i), dv))
            parsed.append((kod, yr, (2, s_i), gv - dv))
    meta = {
        "id": "NIP_DIS_GOC_IL",
        "ad": "İllere göre uluslararası (dış) göç",
        "g": "Göç ve yabancı nüfus",
        "il": True,
        "ent": -1,
        "dims": [
            {"id": "YON", "ad": "Göç yönü", "k": [["GELEN", "Gelen göç"], ["GIDEN", "Giden göç"], ["NET", "Net dış göç"]], "v": 0},
            {"id": "SEX", "ad": "Cinsiyet", "k": [["_T", "Toplam"], ["1", "Erkek"], ["2", "Kadın"]], "v": 0},
        ],
    }
    return meta, build_il_table(parsed, name_to_kod)


def fetch_yearly_single(
    nip_name: str, tid: str, ad: str, g: str, dim_label: str, name_to_kod: dict[str, str]
):
    print(f"Fetching {nip_name}...")
    rows = fetch_table_rows(nip_name, ["", "Hepsi"])
    parsed = []
    for r in rows:
        if len(r) < 3 or not r[0].strip().isdigit():
            continue
        yr = r[0].strip()
        kod = map_il(r[1], name_to_kod)
        if not kod:
            continue
        v = parse_tr_num(r[2])
        if v is not None:
            parsed.append((kod, yr, (), v))
    meta = {
        "id": tid,
        "ad": ad,
        "g": g,
        "il": True,
        "ent": -1,
        "dims": [],
    }
    return meta, build_il_table(parsed, name_to_kod)


def fetch_okuryazar_il(name_to_kod: dict[str, str], plate_to_kod: dict[int, str]):
    print("Fetching D3-OkumaYazmaOran.json...")
    obj = json.loads(http_get(BASE_NIP + "/maps/assets/veri/D3-OkumaYazmaOran.json").decode("utf-8"))
    years = [str(y) for y in obj["sureler"]]
    parsed = []
    for item in obj["veriler"]:
        kod = plate_to_kod.get(item["duzeyKodu"])
        if not kod:
            continue
        for y, v in zip(years, item["veri"]):
            if v is not None:
                parsed.append((kod, y, (), round(float(v), 2)))
    meta = {
        "id": "NIP_OKURYAZAR_IL",
        "ad": "İllere göre okuma yazma bilen oranı (%)",
        "g": "Eğitim ve okuryazarlık",
        "il": True,
        "ent": -1,
        "dims": [],
    }
    return meta, build_il_table(parsed, name_to_kod)


def save_js_table(tid: str, table_obj: dict):
    path = os.path.join(DATA_DIR, f"{tid}.js")
    with open(path, "w", encoding="utf-8") as f:
        f.write("window.TABLO=" + json.dumps(table_obj, ensure_ascii=False, separators=(",", ":")) + ";")
    print(f"  -> saved {tid}.js (periods={len(table_obj['p'])}, ils={len(table_obj['il'])}, rows={len(table_obj['r'])}, bytes={os.path.getsize(path)})")


def main():
    os.makedirs(DATA_DIR, exist_ok=True)
    name_to_kod, plate_to_kod = load_harita_map()
    guncelle = []
    ekle = []

    # 1. Fix DF_ADNKS_T06 (Hanehalkı tipi)
    meta, tbl = fetch_yearly_multi(
        "HanehalkiTipi",
        "DF_ADNKS_T06",
        "İllere ve hanehalkı tiplerine göre hanehalkı sayısı",
        "Hanehalkı",
        "HANEHALKI_TIPI",
        "Hanehalkı tipi",
        [
            (2, "_T", "Toplam"),
            (3, "1", "Tek Kişilik Hanehalkı"),
            (5, "2", "Tek Çekirdek Aileden Oluşan Hanehalkı"),
            (4, "3", "En Az Bir Çekirdek Aile ve Diğer Kişilerden Oluşan Hanehalkı"),
            (6, "4", "Çekirdek Aile Bulunmayan Birden Fazla Kişiden Oluşan Hanehalkı"),
        ],
        name_to_kod,
    )
    save_js_table(meta["id"], tbl)
    guncelle.append(meta)

    # 2. Hanehalki buyuklugu (il bazinda)
    meta, tbl = fetch_yearly_multi(
        "HanehalkiBuyukluguneGoreHs",
        "NIP_HANEHALKI_BUYUKLUK",
        "İllere ve hanehalkı büyüklüğüne göre hanehalkı sayısı",
        "Hanehalkı",
        "HANEHALKI_BUYUKLUGU",
        "Hanehalkı büyüklüğü",
        [
            (2, "1", "1 kişi"), (3, "2", "2 kişi"), (4, "3", "3 kişi"),
            (5, "4", "4 kişi"), (6, "5", "5 kişi"), (7, "6", "6 kişi"),
            (8, "7", "7 kişi"), (9, "8", "8 kişi"), (10, "9", "9 kişi"),
            (11, "10+", "10+ kişi"),
        ],
        name_to_kod,
    )
    save_js_table(meta["id"], tbl)
    ekle.append(meta)

    # 3. Doğum Yeri
    for meta, tbl in [
        fetch_dogum_yeri(name_to_kod, plate_to_kod),
        fetch_country_table(
            "YurtdisiDogumluNufus",
            "NIP_YURTDISI_DOGUM",
            "Yurt dışı doğumlu nüfus (ülkelere göre)",
            "Doğum yeri",
            "DOGUM_ULKESI",
            "Doğum ülkesi",
        ),
    ]:
        save_js_table(meta["id"], tbl)
        ekle.append(meta)

    # 4. Bina ve Konut (2021)
    bina_konut_specs = [
        ("InsaYili", "NIP_BINA_INSA_YILI", "İkamet edilen binanın inşa yılına göre hanehalkı sayısı", "INSA_YILI", "İnşa yılı",
         [(1, "_T", "Toplam"), (2, "LE1980", "1980 ve Öncesi"), (3, "1981_2000", "1981–2000"), (4, "GE2001", "2001 ve Sonrası"), (5, "_U", "Bilinmeyen")]),
        ("KatSayisi", "NIP_BINA_KAT_SAYISI", "İkamet edilen binanın kat sayısına göre hanehalkı sayısı", "KAT_SAYISI", "Kat sayısı",
         [(1, "_T", "Toplam"), (2, "K1", "1 kat"), (3, "K2", "2 kat"), (4, "K3", "3 kat"), (5, "K4", "4 kat"), (6, "K5", "5 kat"), (7, "K6P", "6 ve üstü kat"), (9, "ORT", "Kat ortalaması")]),
        ("Mulkiyet", "NIP_KONUT_MULKIYET", "Konutun mülkiyet durumuna göre hanehalkı sayısı", "MULKIYET", "Mülkiyet durumu",
         [(1, "_T", "Toplam"), (2, "EV_SAHIBI", "Ev Sahibi"), (3, "KIRACI", "Kiracı"), (4, "DIGER", "Diğer"), (5, "_U", "Bilinmeyen")]),
        ("OdaSayisi", "NIP_KONUT_ODA", "Konutun oda sayısına göre hanehalkı sayısı", "ODA_SAYISI", "Oda sayısı",
         [(1, "_T", "Toplam"), (2, "LE2", "2 ve az oda"), (3, "O3", "3 oda"), (4, "O4", "4 oda"), (5, "GE5", "5 ve fazla oda"), (6, "KISI_BASI", "Kişi başı oda"), (7, "ORT", "Oda ortalaması")]),
        ("Isitma", "NIP_KONUT_ISITMA", "Konutta kullanılan ısıtma sistemine göre hanehalkı sayısı", "ISITMA", "Isıtma sistemi",
         [(1, "_T", "Toplam"), (2, "SOBA", "Soba"), (3, "KAL_KAT", "Kalorifer (kat)"), (4, "KAL_MERK", "Kalorifer (merkezi)"), (5, "DIGER", "Diğer"), (6, "_U", "Bilinmeyen")]),
        ("YakitTuru", "NIP_KONUT_YAKIT", "Konuttaki ana yakıt türüne göre hanehalkı sayısı", "YAKIT", "Yakıt türü",
         [(1, "_T", "Toplam"), (2, "KATI", "Katı yakıt"), (3, "DOGALGAZ", "Doğalgaz"), (4, "DIGER", "Diğer"), (5, "_U", "Bilinmeyen")]),
    ]
    for spec in bina_konut_specs:
        meta, tbl = fetch_bina_konut_2021(*spec, name_to_kod)
        save_js_table(meta["id"], tbl)
        ekle.append(meta)

    meta, tbl = fetch_kolaylik(name_to_kod)
    save_js_table(meta["id"], tbl)
    ekle.append(meta)

    # 5. Göç (İç ve Dış)
    meta, tbl = fetch_yearly_multi(
        "UlkeIciGoc",
        "NIP_IC_GOC",
        "İllere göre iç göç (aldığı, verdiği, net göç ve net göç hızı)",
        "Göç ve yabancı nüfus",
        "IC_GOC_GOSTERGE",
        "Gösterge",
        [
            (2, "ALDIGI", "Aldığı göç"),
            (3, "VERDIGI", "Verdiği göç"),
            (4, "NET", "Net göç"),
            (5, "NET_HIZ", "Net göç hızı (‰)"),
        ],
        name_to_kod,
    )
    save_js_table(meta["id"], tbl)
    ekle.append(meta)

    for meta, tbl in [
        fetch_uluslararasi_il(name_to_kod),
        fetch_country_table(
            "UluslarArasiGelenGoc",
            "NIP_DIS_GOC_GELEN_ULKE",
            "Vatandaşlık ülkesine göre Türkiye'ye gelen dış göç",
            "Göç ve yabancı nüfus",
            "VATANDASLIK_ULKESI",
            "Vatandaşlık ülkesi",
        ),
        fetch_country_table(
            "UluslarArasiGidenGoc",
            "NIP_DIS_GOC_GIDEN_ULKE",
            "Vatandaşlık ülkesine göre Türkiye'den giden dış göç",
            "Göç ve yabancı nüfus",
            "VATANDASLIK_ULKESI",
            "Vatandaşlık ülkesi",
        ),
    ]:
        save_js_table(meta["id"], tbl)
        ekle.append(meta)

    # 6. Nüfus büyüklüğü (cinsiyete göre nüfus) & Hayati istatistik sayıları & Okuryazarlık (il)
    meta, tbl = fetch_yearly_multi(
        "CinsiyeteGoreNufus",
        "NIP_NUFUS_CINSIYET",
        "İllere ve cinsiyete göre nüfus",
        "Nüfus yapısı",
        "SEX",
        "Cinsiyet",
        [(2, "_T", "Toplam"), (3, "1", "Erkek"), (4, "2", "Kadın")],
        name_to_kod,
    )
    save_js_table(meta["id"], tbl)
    ekle.append(meta)

    for nip_name, tid, ad, g in [
        ("CanliDogum", "NIP_CANLI_DOGUM", "İllere göre canlı doğum sayısı", "Doğum ve ölüm"),
        ("Olum", "NIP_OLUM_SAYI", "İllere göre ölüm sayısı", "Doğum ve ölüm"),
        ("Evlenme", "NIP_EVLENME_SAYI", "İllere göre evlenme sayısı", "Evlilik ve medeni durum"),
        ("Bosanma", "NIP_BOSANMA_SAYI", "İllere göre boşanma sayısı", "Evlilik ve medeni durum"),
    ]:
        meta, tbl = fetch_yearly_single(nip_name, tid, ad, g, ad, name_to_kod)
        save_js_table(meta["id"], tbl)
        ekle.append(meta)

    meta, tbl = fetch_okuryazar_il(name_to_kod, plate_to_kod)
    save_js_table(meta["id"], tbl)
    ekle.append(meta)

    # Write data/katalog_ek.js
    ek_path = os.path.join(DATA_DIR, "katalog_ek.js")
    payload = {"guncelle": guncelle, "ekle": ekle}
    with open(ek_path, "w", encoding="utf-8") as f:
        f.write("window.KATALOG_EK=" + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";")
    print(f"Done! guncelle={len(guncelle)}, ekle={len(ekle)}, katalog_ek.js bytes={os.path.getsize(ek_path)}")


if __name__ == "__main__":
    main()
