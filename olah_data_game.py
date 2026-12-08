import csv
from pathlib import Path
from collections import Counter

KOLOM_WAJIB = [
    "peringkat_agregat", "nama_game", "kategori",
    "peringkat_playstation", "peringkat_xbox", "peringkat_pc",
    "periode_data", "sumber",
]

def baca_csv(path):
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None:
            raise ValueError("CSV tidak memiliki header.")
        hilang = [k for k in KOLOM_WAJIB if k not in reader.fieldnames]
        if hilang:
            raise ValueError(f"Kolom wajib tidak ditemukan: {', '.join(hilang)}")
        return list(reader)

def bersihkan_data(rows):
    seen, bersih, catatan = set(), [], []
    duplikat = 0
    ditolak = 0
    for nomor, row in enumerate(rows, start=2):
        nama = (row.get("nama_game") or "").strip()
        if not nama:
            ditolak += 1
            catatan.append(f"Baris {nomor}: nama game kosong.")
            continue
        key = nama.casefold()
        if key in seen:
            duplikat += 1
            catatan.append(f"Baris {nomor}: duplikat game '{nama}' dihapus.")
            continue
        try:
            if int(row["peringkat_agregat"]) <= 0:
                raise ValueError("peringkat agregat harus positif")
            for kolom in ["peringkat_playstation", "peringkat_xbox", "peringkat_pc"]:
                nilai = (row.get(kolom) or "").strip()
                if nilai and int(nilai) <= 0:
                    raise ValueError(f"{kolom} harus positif")
            if not (row.get("kategori") or "").strip():
                raise ValueError("kategori kosong")
        except ValueError as err:
            ditolak += 1
            catatan.append(f"Baris {nomor}: data tidak valid ({err}).")
            continue
        seen.add(key)
        row["nama_game"] = nama
        bersih.append(row)
    return bersih, duplikat, ditolak, catatan

def buat_laporan(data, jumlah_awal, duplikat, ditolak, path):
    fields = [
        "jenis_baris", "no", "nama_game", "kategori",
        "peringkat_playstation", "peringkat_xbox", "peringkat_pc",
        "indikator", "nilai", "keterangan",
    ]
    hasil = []
    for no, r in enumerate(data, start=1):
        hasil.append({
            "jenis_baris": "data",
            "no": no,
            "nama_game": r["nama_game"],
            "kategori": r["kategori"],
            "peringkat_playstation": r["peringkat_playstation"] or "-",
            "peringkat_xbox": r["peringkat_xbox"] or "-",
            "peringkat_pc": r["peringkat_pc"] or "-",
        })

    statistik = [
        ("Jumlah data awal", jumlah_awal, "Jumlah baris dari CSV sumber."),
        ("Jumlah duplikat dihapus", duplikat, "Duplikasi berdasarkan nama game."),
        ("Jumlah data ditolak", ditolak, "Data yang tidak lolos validasi."),
        ("Jumlah data akhir", len(data), "Jumlah game setelah pembersihan."),
    ]
    for platform, key in [
        ("PlayStation", "peringkat_playstation"),
        ("Xbox", "peringkat_xbox"),
        ("PC", "peringkat_pc"),
    ]:
        ranks = [int(r[key]) for r in data if (r.get(key) or "").strip()]
        statistik.extend([
            (f"Game dengan peringkat {platform}", len(ranks),
             f"Jumlah game yang memiliki peringkat pada {platform}."),
            (f"Peringkat terbaik {platform}", min(ranks) if ranks else "",
             "Peringkat terkecil adalah posisi tertinggi."),
            (f"Rata-rata peringkat {platform}", round(sum(ranks)/len(ranks), 2) if ranks else "",
             "Dihitung dari game yang memiliki peringkat."),
        ])

    for kategori, jumlah in sorted(Counter(r["kategori"] for r in data).items()):
        statistik.append((f"Jumlah game kategori {kategori}", jumlah,
                          "Jumlah game dalam kategori pada dataset."))

    for indikator, nilai, keterangan in statistik:
        hasil.append({
            "jenis_baris": "ringkasan",
            "indikator": indikator,
            "nilai": nilai,
            "keterangan": keterangan,
        })

    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(hasil)

def tampilkan(data, jumlah_awal, duplikat, ditolak):
    print("DATA GAME POPULER LINTAS PLATFORM")
    print("Sumber: GameCompass | Periode data: 1 Desember 2026")
    print("Peringkat PS = PlayStation; Xbox = Xbox; PC = PC\n")
    print(f"{'No.':<5}{'Nama Game':<36}{'Kategori':<34}{'PS':<7}{'Xbox':<7}{'PC':<7}")
    print("-" * 96)
    for i, r in enumerate(data, start=1):
        print(f"{i:<5}{r['nama_game']:<36}{r['kategori']:<34}"
              f"{(r['peringkat_playstation'] or '-'):<7}"
              f"{(r['peringkat_xbox'] or '-'):<7}"
              f"{(r['peringkat_pc'] or '-'):<7}")
    print("\nRINGKASAN PENGOLAHAN DATA")
    print(f"Jumlah data awal                  : {jumlah_awal}")
    print(f"Jumlah data duplikat dihapus      : {duplikat}")
    print(f"Jumlah data ditolak               : {ditolak}")
    print(f"Jumlah data akhir                 : {len(data)}")
    for platform, key in [
        ("PlayStation", "peringkat_playstation"),
        ("Xbox", "peringkat_xbox"),
        ("PC", "peringkat_pc"),
    ]:
        print(f"Game dengan peringkat {platform:<12}: "
              f"{sum(bool((r.get(key) or '').strip()) for r in data)}")
    print("\nCatatan: '-' berarti peringkat platform tidak tersedia pada sumber.")

def main():
    folder = Path(__file__).resolve().parent
    try:
        raw = baca_csv(folder / "data_game_populer.csv")
        data, duplikat, ditolak, catatan = bersihkan_data(raw)
        tampilkan(data, len(raw), duplikat, ditolak)
        output = folder / "laporan_game_populer.csv"
        buat_laporan(data, len(raw), duplikat, ditolak, output)
        print(f"\nFile hasil pengolahan berhasil dibuat: {output.name}")
        if catatan:
            print("\nCATATAN VALIDASI")
            for item in catatan:
                print("-", item)
    except (FileNotFoundError, PermissionError, ValueError, csv.Error) as err:
        print(f"[ERROR] {err}")

if __name__ == "__main__":
    main()
