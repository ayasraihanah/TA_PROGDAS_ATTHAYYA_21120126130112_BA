"""SaveQuest - Simulator Tabungan Dana Darurat & Wishlist Gadget.

Isi file:
  1. Konstanta dan warna
  2. Logika  : Stack, Queue, DataPengguna (HP, Wallet Lock, JSON)
  3. Gambar  : maskot pixel-art, hati, logo, gadget
  4. Widget  : Kartu, tombol, label, Maskot beranimasi
  5. Halaman : Dashboard, Transaksi, Wishlist
  6. Aplikasi: SaveQuestApp, overlay Wallet Lock
"""

import copy
import json                      # [MATERI TAMBAHAN: File Handling & JSON]
import os
import tkinter as tk
from collections import deque
from datetime import datetime
from tkinter import ttk, messagebox


# =====================================================================
# 1. KONSTANTA DAN WARNA
# =====================================================================
# [MATERI: Variables & Data Types] konstanta integer, string, list, dictionary
MINIMAL_NOMINAL = 1000
MAKSIMAL_NOMINAL = 1000000000
XP_PER_LEVEL = 100
BATAS_UNDO = 20
HP_MAKSIMAL = 5
GELAR = ["Pemula Celengan", "Penjaga Koin", "Ksatria Hemat",
         "Penyihir Tabungan", "Legenda Finansial"]

FOLDER = os.path.dirname(os.path.abspath(__file__))
FILE_DATA = os.path.join(FOLDER, "savequest_data.json")

W = {"krem": "#F8F4E4", "gelap": "#2B1622", "bayang": "#E6DFC8",
     "magenta": "#DB1374", "plum": "#991F5C", "pink": "#F8D3E6",
     "lime": "#E6EFAA", "biru": "#D3DEF3", "biru_tua": "#4F6FC4",
     "kuning": "#FBE7A1", "putih": "#FFFFFF", "abu": "#6B5A64",
     "mati": "#CFC7C9"}

LEBAR, TINGGI, SIDEBAR = 1180, 640, 160
ISI = LEBAR - SIDEBAR           # lebar area halaman (1020)
BARIS_PER_HALAMAN = 5
JEDA_NOTIF = 1900               # milidetik tiap notifikasi
JEDA_ANIMASI = 60               # milidetik tiap bingkai animasi
FILTER = ["SEMUA", "SAVE", "SPEND", "EMERGENCY", "BELI", "DITOLAK"]
PESAN_TERKUNCI = "Dompet terkunci! Tekan RECOVER untuk lanjut."


# =====================================================================
# 2. LOGIKA PROGRAM (tidak bergantung pada GUI)
# =====================================================================
# [MATERI: Stack] LIFO - data terakhir masuk, pertama keluar (untuk Undo)
class Stack:
    def __init__(self):
        self._isi = []

    def push(self, data):
        self._isi.append(data)
        if len(self._isi) > BATAS_UNDO:
            self._isi.pop(0)                 # buang data paling lama

    def pop(self):
        if self.is_empty():
            return None
        return self._isi.pop()

    def is_empty(self):
        return len(self._isi) == 0

    def size(self):
        return len(self._isi)


# [MATERI: Queue] FIFO - data pertama masuk, pertama keluar (untuk notifikasi)
class Queue:
    def __init__(self):
        self._isi = deque()

    def enqueue(self, data):
        self._isi.append(data)

    def dequeue(self):
        if self.is_empty():
            return None
        return self._isi.popleft()

    def is_empty(self):
        return len(self._isi) == 0

    def size(self):
        return len(self._isi)

    def clear(self):
        # [MATERI: While Loop] keluarkan isi antrean sampai habis
        while not self.is_empty():
            self.dequeue()


def format_rupiah(angka):
    return "Rp" + format(angka, ",").replace(",", ".")


def ubah_ke_angka(teks):
    """Mengubah teks input menjadi integer. Contoh sah: 50000, 50.000, Rp 50.000"""
    bersih = teks.strip().lower().replace("rp", "", 1).strip()
    if bersih == "":
        raise ValueError("Nominal masih kosong.")
    if bersih.startswith("-"):
        raise ValueError("Nominal tidak boleh negatif.")

    # titik hanya boleh sebagai pemisah ribuan (3 angka di belakangnya)
    bagian = bersih.split(".")
    for potongan in bagian[1:]:
        if len(potongan) != 3:
            raise ValueError("Format salah. Contoh: 50000 atau 50.000")
    gabung = "".join(bagian)

    # [MATERI: Conditionals] validasi nominal
    if not (gabung.isascii() and gabung.isdigit()):
        raise ValueError("Nominal harus berupa angka bulat.")
    angka = int(gabung)
    if angka < MINIMAL_NOMINAL:
        raise ValueError("Nominal minimal " + format_rupiah(MINIMAL_NOMINAL) + ".")
    elif angka > MAKSIMAL_NOMINAL:
        raise ValueError("Nominal maksimal " + format_rupiah(MAKSIMAL_NOMINAL) + ".")
    return angka


def hitung_progres(terkumpul, target):
    """Persentase 0.0 - 100.0 (tipe float)."""
    if target <= 0:
        return 0.0
    return min(100.0, terkumpul / target * 100)


# [MATERI: OOP] class, constructor, attribute, method, encapsulation
class DataPengguna:
    def __init__(self, file_data=FILE_DATA):
        self.file_data = file_data
        self.undo_stack = Stack()
        self.antrean = Queue()          # isi: (pesan, suasana, teks_melayang)
        self._atur_awal()
        self.muat()

    def _atur_awal(self):
        # diawali "_" = encapsulation: hanya diubah lewat method class ini
        self._darurat = 0               # saldo dana darurat (int)
        self._wishlist = 0              # saldo tabungan wishlist (int)
        self._xp = 0
        self._hp = HP_MAKSIMAL          # [FITUR HP] 5 nyawa
        self.nama_pemain = "Ayaa"
        self.target_darurat = 1000000
        self.nama_gadget = "Smartphone Impian"
        self.harga_gadget = 3000000
        self.gadget_dibeli = 0
        self.riwayat = []               # [MATERI: List] berisi dictionary

    # ---------- getter ----------
    @property
    def darurat(self):
        return self._darurat

    @property
    def wishlist(self):
        return self._wishlist

    @property
    def xp(self):
        return self._xp

    @property
    def hp(self):
        return self._hp

    @property
    def terkunci(self):
        # [WALLET LOCK] boolean: True jika nyawa habis
        return self._hp <= 0

    @property
    def total(self):
        return self._darurat + self._wishlist

    @property
    def level(self):
        # [MATERI: Conditionals + While] naik level setiap 100 XP
        level = 1
        while self._xp >= level * XP_PER_LEVEL:
            level += 1
        return level

    @property
    def gelar(self):
        return GELAR[min(self.level, len(GELAR)) - 1]

    def status_dompet(self):
        # [FITUR HP] status kesehatan dompet berdasarkan nyawa
        if self._hp == 0:
            return "TERKUNCI - nyawa habis"
        elif self._hp == 1:
            return "KRITIS - jangan jajan dulu!"
        elif self._hp <= 3:
            return "WASPADA - mulai berhemat"
        return "SEHAT - pertahankan!"

    def progres_darurat(self):
        return hitung_progres(self._darurat, self.target_darurat)

    def progres_wishlist(self):
        return hitung_progres(self._wishlist, self.harga_gadget)

    def wishlist_siap(self):
        siap = self._wishlist >= self.harga_gadget      # boolean
        return siap

    # ---------- bantuan internal ----------
    def _kabari(self, pesan, suasana, melayang=""):
        self.antrean.enqueue((pesan, suasana, melayang))

    def _cek_terkunci(self):
        """[WALLET LOCK] dipanggil di awal SETIAP function transaksi."""
        if self.terkunci:
            self._kabari(PESAN_TERKUNCI, "lemas", "LOCKED")
            return True
        return False

    def _foto_data(self):
        """Salinan data transaksi sebelum diubah, untuk disimpan di Stack."""
        return {"darurat": self._darurat, "wishlist": self._wishlist,
                "xp": self._xp, "hp": self._hp,
                "gadget_dibeli": self.gadget_dibeli,
                "riwayat": copy.deepcopy(self.riwayat)}

    def _catat(self, jenis, nominal, perubahan_xp, keterangan):
        # [MATERI TAMBAHAN: Dictionary] satu transaksi = satu dictionary
        self.riwayat.append({
            "waktu": datetime.now().strftime("%d/%m %H:%M"),
            "jenis": jenis, "nominal": nominal,
            "xp": perubahan_xp, "ket": keterangan})

    def _ubah_xp(self, jumlah):
        """Menambah/mengurangi XP (tidak boleh < 0). Mengembalikan selisih asli."""
        lama = self._xp
        self._xp = max(0, self._xp + jumlah)
        return self._xp - lama

    def _kabari_level(self, level_lama):
        # [MATERI: Conditionals] kondisi kenaikan / penurunan level
        if self.level > level_lama:
            self._kabari("LEVEL UP! Kamu Level " + str(self.level) + " - " +
                         self.gelar + "!", "levelup", "LEVEL UP!")
        elif self.level < level_lama:
            self._kabari("Yah, turun ke Level " + str(self.level) + ".", "sedih")

    def _ubah_hp(self, jumlah):
        # [FITUR HP] HP selalu di antara 0 dan 5
        self._hp = max(0, min(HP_MAKSIMAL, self._hp + jumlah))

    def _baca_nominal(self, teks):
        # [MATERI TAMBAHAN: Exception Handling]
        try:
            return ubah_ke_angka(teks)
        except ValueError as galat:
            self._kabari(str(galat), "kaget")
            return None

    # ---------- aksi utama ----------
    def menabung(self, teks, kantong):
        """kantong: "darurat" atau "wishlist". Mengembalikan True jika berhasil."""
        if self._cek_terkunci():
            return False
        nominal = self._baca_nominal(teks)
        if nominal is None:
            return False
        if self.total + nominal > MAKSIMAL_NOMINAL * 100:
            self._kabari("Brankas sudah penuh!", "kaget")
            return False

        self.undo_stack.push(self._foto_data())
        level_lama = self.level
        darurat_penuh = self.progres_darurat() >= 100
        wishlist_penuh = self.wishlist_siap()

        if kantong == "darurat":
            self._darurat += nominal
            nama = "Dana Darurat"
        else:
            self._wishlist += nominal
            nama = "Wishlist"

        # Reward: 10 XP + 1 XP tiap Rp10.000, maksimal 100 XP
        hadiah = min(100, 10 + nominal // 10000)
        self._catat("SAVE", nominal, self._ubah_xp(hadiah), nama)
        self._kabari("Hebat! " + format_rupiah(nominal) + " masuk " + nama + ".",
                     "senang", "+" + str(hadiah) + " XP")
        self._kabari_level(level_lama)

        if not darurat_penuh and self.progres_darurat() >= 100:
            self._kabari("ACHIEVEMENT! Target dana darurat tercapai!",
                         "levelup", "ACHIEVEMENT!")
        if not wishlist_penuh and self.wishlist_siap():
            self._kabari("ACHIEVEMENT! Tabungan wishlist cukup. Gadget siap dibeli!",
                         "levelup", "ACHIEVEMENT!")
        self.simpan()
        return True

    def belanja(self, teks):
        """Pengeluaran impulsif: -XP dan -1 HP. Potong Wishlist dulu."""
        if self._cek_terkunci():
            return False
        nominal = self._baca_nominal(teks)
        if nominal is None:
            return False
        level_lama = self.level

        # [MATERI: Conditionals] penalti bila pengeluaran melebihi saldo
        if nominal > self.total:
            if self._xp > 0:
                self.undo_stack.push(self._foto_data())
                selisih = self._ubah_xp(-20)
                self._catat("DITOLAK", nominal, selisih, "Saldo tidak cukup")
                self.simpan()
                self._kabari("Saldo tidak cukup! Transaksi ditolak.", "sedih",
                             str(selisih) + " XP")
                self._kabari_level(level_lama)
            else:
                self._kabari("Saldo tidak cukup! Transaksi ditolak.", "sedih")
            return False

        self.undo_stack.push(self._foto_data())
        dari_wishlist = min(nominal, self._wishlist)
        self._wishlist -= dari_wishlist
        self._darurat -= nominal - dari_wishlist
        self._ubah_hp(-1)                                   # [FITUR HP]

        penalti = min(100, 15 + nominal // 10000)
        selisih = self._ubah_xp(-penalti)
        self._catat("SPEND", nominal, selisih, "Jajan impulsif (-1 HP)")
        self._kabari("Jajan " + format_rupiah(nominal) + "... " + str(selisih) +
                     " XP dan -1 HP.", "sedih", "-1 HP")
        if self.terkunci:                                   # [WALLET LOCK]
            self._kabari("Nyawa habis... Dompet terkunci.", "lemas", "LOCKED")
        elif self._hp == 1:
            self._kabari("KRITIS! HP tinggal 1. Kondisi dompet genting!",
                         "kaget", "KRITIS!")
        else:
            self._kabari("Aduh! HP tinggal " + str(self._hp) + ".", "kaget")
        self._kabari_level(level_lama)
        self.simpan()
        return True

    def pakai_darurat(self, teks):
        """Kebutuhan mendesak: hanya dari Dana Darurat, tanpa penalti."""
        if self._cek_terkunci():
            return False
        nominal = self._baca_nominal(teks)
        if nominal is None:
            return False
        if nominal > self._darurat:
            self._kabari("Dana darurat tidak cukup. Tersedia " +
                         format_rupiah(self._darurat), "kaget")
            return False

        self.undo_stack.push(self._foto_data())
        self._darurat -= nominal
        self._catat("EMERGENCY", nominal, 0, "Kebutuhan darurat")
        self._kabari("Dana darurat dipakai " + format_rupiah(nominal) +
                     ". Semoga lekas membaik!", "kaget")
        self.simpan()
        return True

    def beli_gadget(self):
        if self._cek_terkunci():
            return False
        if not self.wishlist_siap():
            kurang = self.harga_gadget - self._wishlist
            self._kabari("Belum cukup. Kurang " + format_rupiah(kurang), "kaget")
            return False
        self.undo_stack.push(self._foto_data())
        level_lama = self.level
        self._wishlist -= self.harga_gadget
        self.gadget_dibeli += 1
        self._catat("BELI", self.harga_gadget, self._ubah_xp(50), self.nama_gadget)
        self._kabari("YAY! " + self.nama_gadget + " berhasil dibeli!",
                     "levelup", "+50 XP")
        self._kabari_level(level_lama)
        self.simpan()
        return True

    def undo(self):
        if self._cek_terkunci():            # Undo tidak bisa membobol kunci
            return False
        data = self.undo_stack.pop()        # [MATERI: Stack - pop]
        self.antrean.clear()                # notifikasi lama tidak berlaku lagi
        if data is None:
            self._kabari("Tidak ada transaksi untuk di-undo.", "kaget")
            return False
        self._darurat = data["darurat"]
        self._wishlist = data["wishlist"]
        self._xp = data["xp"]
        self._hp = data["hp"]
        self.gadget_dibeli = data["gadget_dibeli"]
        self.riwayat = data["riwayat"]
        self._kabari("Undo berhasil! Transaksi terakhir dibatalkan.", "normal")
        self.simpan()
        return True

    def pulihkan(self):
        """[WALLET LOCK] RECOVER: HP penuh lagi; saldo, XP, riwayat tetap."""
        if not self.terkunci:
            return False
        self._hp = HP_MAKSIMAL
        self.undo_stack = Stack()       # titik awal baru setelah pulih
        self.antrean.clear()
        self._kabari("Energi pulih! Dompet aktif lagi. Ayo lebih hemat!",
                     "senang", "+5 HP")
        self.simpan()
        return True

    def atur_target(self, nama_pemain, nama, teks_harga, teks_darurat):
        nama_pemain = " ".join(nama_pemain.split())
        nama = " ".join(nama.split())
        if nama_pemain == "" or len(nama_pemain) > 14:
            self._kabari("Nama pemain harus 1-14 karakter.", "kaget")
            return False
        if nama == "" or len(nama) > 20:
            self._kabari("Nama gadget harus 1-20 karakter.", "kaget")
            return False
        try:
            harga = ubah_ke_angka(teks_harga)
            target = ubah_ke_angka(teks_darurat)
        except ValueError as galat:
            self._kabari(str(galat), "kaget")
            return False
        self.nama_pemain = nama_pemain
        self.nama_gadget = nama
        self.harga_gadget = harga
        self.target_darurat = target
        self._kabari("Pengaturan disimpan. Semangat!", "senang")
        self.simpan()
        return True

    def reset(self):
        self._atur_awal()
        self.undo_stack = Stack()
        self.antrean.clear()
        self._kabari("Petualangan baru dimulai!", "senang")
        self.simpan()

    # ---------- riwayat: searching & sorting ----------
    def ambil_riwayat(self, jenis="SEMUA", urutan="TERBARU"):
        # [MATERI TAMBAHAN: Searching] linear search berdasarkan jenis
        hasil = []
        for transaksi in self.riwayat:
            if jenis == "SEMUA" or transaksi["jenis"] == jenis:
                hasil.append(transaksi)
        hasil.reverse()                          # yang terbaru di atas

        # [MATERI TAMBAHAN: Sorting] selection sort dari nominal terbesar
        if urutan == "TERBESAR":
            for i in range(len(hasil)):
                maks = i
                for j in range(i + 1, len(hasil)):
                    if hasil[j]["nominal"] > hasil[maks]["nominal"]:
                        maks = j
                hasil[i], hasil[maks] = hasil[maks], hasil[i]
        return hasil

    # ---------- database JSON ----------
    def simpan(self):
        data = self._foto_data()
        data["nama_pemain"] = self.nama_pemain
        data["target_darurat"] = self.target_darurat
        data["nama_gadget"] = self.nama_gadget
        data["harga_gadget"] = self.harga_gadget
        try:
            # tulis ke file sementara dulu agar data lama tidak rusak
            sementara = self.file_data + ".tmp"
            with open(sementara, "w", encoding="utf-8") as berkas:
                json.dump(data, berkas, indent=4)
            os.replace(sementara, self.file_data)
        except OSError:
            self._kabari("Gagal menyimpan data ke file JSON!", "kaget")

    def muat(self):
        if not os.path.exists(self.file_data):
            self._kabari("Halo! Ayo mulai menabung hari ini.", "normal")
            self.simpan()
            return
        try:
            with open(self.file_data, "r", encoding="utf-8") as berkas:
                data = json.load(berkas)
            # data versi lama belum punya "hp", jadi diberi 5
            hp = data.get("hp", HP_MAKSIMAL)
            # pastikan semua angka benar-benar integer dan tidak negatif
            angka = [hp]
            for kunci in ["darurat", "wishlist", "xp", "gadget_dibeli",
                          "target_darurat", "harga_gadget"]:
                angka.append(data[kunci])
            for nilai in angka:
                if type(nilai) is not int or nilai < 0:
                    raise ValueError("angka tidak valid")
            for t in data["riwayat"]:
                if type(t["nominal"]) is not int or type(t["xp"]) is not int:
                    raise ValueError("riwayat tidak valid")
                t["waktu"], t["jenis"], t["ket"]       # kunci wajib ada
            self._darurat = data["darurat"]
            self._wishlist = data["wishlist"]
            self._xp = data["xp"]
            self._hp = min(hp, HP_MAKSIMAL)
            self.gadget_dibeli = data["gadget_dibeli"]
            self.target_darurat = data["target_darurat"]
            self.harga_gadget = data["harga_gadget"]
            self.nama_pemain = str(data.get("nama_pemain", "Ayaa"))[:14]
            self.nama_gadget = str(data["nama_gadget"])[:20]
            self.riwayat = list(data["riwayat"])
            if self.terkunci:
                self._kabari(PESAN_TERKUNCI, "lemas")
            else:
                self._kabari("Selamat datang kembali!", "senang")
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            # file rusak: simpan sebagai cadangan lalu mulai dari awal
            try:
                os.replace(self.file_data, self.file_data + ".rusak")
            except OSError:
                pass
            self._atur_awal()
            self._kabari("File data rusak. Dicadangkan, mulai data baru.", "kaget")
            self.simpan()


# =====================================================================
# 3. GAMBAR PIXEL-ART (digambar sendiri, tanpa file gambar)
# =====================================================================
GARIS = "#3A2230"
RAMBUT = "#6B4150"
KILAU = "#8F5B69"
KULIT = "#FFE3D6"
PIPI = "#F7A8B8"
MATA = "#3A2230"
PUTIH = "#FFFFFF"
BAJU = "#F3C1DB"
BAJU_TUA = "#DB1374"
ROK = "#BAC9E8"
SEPATU = "#991F5C"
AKSEN = "#DBE687"
AIR = "#6FB7F0"


def _kotak(grid, x1, y1, x2, y2, warna):
    for y in range(y1, y2 + 1):
        for x in range(x1, x2 + 1):
            grid[(x, y)] = warna


def _simetris(grid, baris_awal, daftar_kiri, warna):
    """Setiap angka = kolom paling kiri pada satu baris; sisi kanan dicerminkan."""
    for i, kiri in enumerate(daftar_kiri):
        _kotak(grid, kiri, baris_awal + i, 31 - kiri, baris_awal + i, warna)


def _titik(grid, daftar, warna, cermin=False):
    for x, y in daftar:
        grid[(x, y)] = warna
        if cermin:
            grid[(31 - x, y)] = warna


def buat_maskot(suasana="normal", kedip=False):
    """Menyusun piksel maskot 32 x 44 sebagai dictionary {(x, y): warna}."""
    g = {}
    # rambut belakang (panjang dan bergelombang)
    _simetris(g, 2, [11, 9, 7, 6, 5, 4, 4, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3,
                     3, 4, 4, 3, 3, 4, 4, 3, 3, 4, 5, 7], RAMBUT)
    # wajah dan leher
    _simetris(g, 10, [11, 9, 8, 8, 8, 8, 8, 8, 8, 8, 9, 10, 12], KULIT)
    _kotak(g, 14, 23, 17, 23, KULIT)
    # poni
    _simetris(g, 9, [8, 8], RAMBUT)
    _titik(g, [(8, 11), (9, 11), (10, 11), (11, 11), (12, 11), (14, 11), (15, 11),
               (8, 12), (9, 12), (11, 12), (8, 13), (8, 14)], RAMBUT, True)
    _kotak(g, 10, 5, 14, 5, KILAU)
    _kotak(g, 8, 6, 10, 6, KILAU)
    # headphone
    _kotak(g, 10, 1, 21, 1, PUTIH)
    _titik(g, [(8, 2), (9, 2), (7, 3), (6, 4), (5, 5), (4, 6), (4, 7), (4, 8),
               (3, 9), (3, 10), (3, 11), (3, 12)], PUTIH, True)
    _kotak(g, 3, 13, 6, 18, BAJU)
    _kotak(g, 25, 13, 28, 18, BAJU)
    _kotak(g, 4, 14, 5, 17, PUTIH)
    _kotak(g, 26, 14, 27, 17, PUTIH)
    # jepit rambut bintang
    _titik(g, [(21, 4), (20, 5), (21, 5), (22, 5), (21, 6)], AKSEN)

    # badan: sweater, tangan, rok, kaki, sepatu
    _simetris(g, 24, [11, 10, 10, 10, 10, 10, 10, 10, 10], BAJU)
    if suasana in ("senang", "levelup"):           # tangan terangkat
        _kotak(g, 7, 25, 9, 27, BAJU)
        _kotak(g, 22, 25, 24, 27, BAJU)
        _kotak(g, 4, 23, 6, 26, BAJU)
        _kotak(g, 25, 23, 27, 26, BAJU)
        _kotak(g, 4, 21, 5, 22, KULIT)
        _kotak(g, 26, 21, 27, 22, KULIT)
    else:
        _kotak(g, 8, 25, 9, 31, BAJU)
        _kotak(g, 22, 25, 23, 31, BAJU)
        _kotak(g, 8, 32, 9, 33, KULIT)
        _kotak(g, 22, 32, 23, 33, KULIT)
    _titik(g, [(13, 24), (14, 24), (15, 25)], PUTIH, True)
    _titik(g, [(14, 27), (14, 28), (15, 28), (15, 29)], BAJU_TUA, True)   # hati
    _simetris(g, 33, [10, 9, 9, 9], ROK)
    for x in [11, 14, 17, 20]:
        _kotak(g, x, 34, x, 36, PUTIH)
    _kotak(g, 12, 37, 14, 40, KULIT)
    _kotak(g, 17, 37, 19, 40, KULIT)
    _kotak(g, 12, 39, 14, 40, PUTIH)
    _kotak(g, 17, 39, 19, 40, PUTIH)
    _kotak(g, 11, 41, 14, 42, SEPATU)
    _kotak(g, 17, 41, 20, 42, SEPATU)

    _gambar_ekspresi(g, suasana, kedip)
    return g


def _gambar_ekspresi(g, suasana, kedip):
    # [MATERI: Conditionals] ekspresi berubah sesuai kondisi
    pipi = [(9, 19), (10, 19)]
    if suasana == "senang":
        _titik(g, [(10, 17), (11, 16), (12, 16), (13, 17)], MATA, True)
        _kotak(g, 14, 19, 17, 19, GARIS)
        _kotak(g, 15, 20, 16, 20, BAJU_TUA)
    elif suasana == "sedih":
        _titik(g, [(10, 15), (11, 15), (12, 14), (13, 14)], GARIS, True)   # alis
        _kotak(g, 11, 16, 12, 17, MATA)
        _kotak(g, 19, 16, 20, 17, MATA)
        _titik(g, [(11, 18), (11, 19), (11, 20), (10, 20)], AIR, True)     # air mata
        _titik(g, [(15, 20), (14, 21)], GARIS, True)
        pipi = []
    elif suasana == "kaget":
        if kedip:
            _kotak(g, 10, 17, 13, 17, GARIS)
            _kotak(g, 18, 17, 21, 17, GARIS)
        else:
            _kotak(g, 10, 15, 13, 18, PUTIH)
            _kotak(g, 18, 15, 21, 18, PUTIH)
            _kotak(g, 11, 16, 12, 17, MATA)
            _kotak(g, 19, 16, 20, 17, MATA)
        _kotak(g, 15, 20, 16, 21, GARIS)
        _titik(g, [(24, 12), (24, 13), (23, 14), (24, 14)], AIR)     # keringat
    elif suasana == "lemas":
        _kotak(g, 10, 17, 13, 17, GARIS)
        _kotak(g, 18, 17, 21, 17, GARIS)
        _titik(g, [(10, 18), (11, 19), (12, 19)], "#C9A0B4", True)    # kantung mata
        _titik(g, [(13, 21), (14, 20), (15, 21), (16, 20), (17, 21), (18, 20)], GARIS)
        _titik(g, [(23, 11), (23, 12), (22, 13), (23, 13)], AIR)
        pipi = []
    else:   # normal dan levelup
        if kedip:
            _kotak(g, 10, 17, 13, 17, GARIS)
            _kotak(g, 18, 17, 21, 17, GARIS)
        else:
            _kotak(g, 10, 15, 13, 15, GARIS)
            _kotak(g, 18, 15, 21, 15, GARIS)
            _kotak(g, 11, 16, 12, 18, MATA)
            _kotak(g, 19, 16, 20, 18, MATA)
            _titik(g, [(11, 16), (19, 16)], PUTIH)
        if suasana == "levelup":
            _kotak(g, 14, 19, 17, 19, GARIS)
            _kotak(g, 14, 20, 17, 20, BAJU_TUA)
        else:
            _titik(g, [(14, 20), (15, 21)], GARIS, True)
    _titik(g, pipi, PIPI, True)


def gambar_maskot(canvas, x, y, skala, suasana="normal", kedip=False):
    """Menggambar maskot; (x, y) = pojok kiri atas, skala = ukuran 1 piksel."""
    canvas.delete("maskot")
    grid = buat_maskot(suasana, kedip)

    # garis tepi otomatis: piksel gelap di sekeliling piksel terluar
    tepi = {}
    for (gx, gy) in grid:
        for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
            if (gx + dx, gy + dy) not in grid:
                tepi[(gx + dx, gy + dy)] = GARIS
    grid.update(tepi)

    # piksel sebaris yang warnanya sama digabung agar animasi tetap ringan
    for gy in range(-1, 45):
        gx = -1
        while gx <= 32:
            warna = grid.get((gx, gy))
            akhir = gx + 1
            while warna and grid.get((akhir, gy)) == warna:
                akhir += 1
            if warna:
                canvas.create_rectangle(
                    x + gx * skala, y + gy * skala, x + akhir * skala,
                    y + (gy + 1) * skala, fill=warna, width=0, tags="maskot")
            gx = akhir


# bentuk hati pixel 7 x 6
POLA_HATI = ["0110110", "1111111", "1111111", "0111110", "0011100", "0001000"]


def gambar_hati(canvas, x, y, skala, warna, kilau=None, tag="hati"):
    for baris, pola in enumerate(POLA_HATI):
        for kolom, titik in enumerate(pola):
            if titik == "1":
                warna_titik = kilau if kilau and (kolom, baris) == (1, 1) else warna
                kiri = x + kolom * skala
                atas = y + baris * skala
                canvas.create_rectangle(kiri, atas, kiri + skala, atas + skala,
                                        fill=warna_titik, width=0, tags=tag)


# Huruf pixel 5 x 5 untuk logo
HURUF = {
    "A": ["01110", "10001", "11111", "10001", "10001"],
    "E": ["11111", "10000", "11110", "10000", "11111"],
    "Q": ["01110", "10001", "10101", "10010", "01101"],
    "S": ["01111", "10000", "01110", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "01010", "00100"],
}


def gambar_judul(canvas, x, y, teks, skala, warna, bayangan):
    for geser, isi in [(skala // 2 + 1, bayangan), (0, warna)]:
        posisi = x
        for huruf_ke in teks:
            for baris, pola in enumerate(HURUF[huruf_ke]):
                for kolom, titik in enumerate(pola):
                    if titik == "1":
                        kiri = posisi + kolom * skala + geser
                        atas = y + baris * skala + geser
                        canvas.create_rectangle(kiri, atas, kiri + skala,
                                                atas + skala, fill=isi, width=0)
            posisi += 6 * skala


def gambar_gadget(canvas, x, y, skala):
    """Ikon smartphone pixel dengan hati."""
    def kotak(x1, y1, x2, y2, warna):
        canvas.create_rectangle(x + x1 * skala, y + y1 * skala,
                                x + x2 * skala, y + y2 * skala,
                                fill=warna, width=0)
    kotak(1, 0, 13, 22, GARIS)
    kotak(0, 1, 14, 21, GARIS)
    kotak(1, 1, 13, 21, BAJU_TUA)
    kotak(2, 3, 12, 18, ROK)
    kotak(5, 1.5, 9, 2.5, GARIS)
    kotak(6, 19, 8, 20, PUTIH)
    gambar_hati(canvas, x + 3.5 * skala, y + 7 * skala, skala, PUTIH)


# =====================================================================
# 4. WIDGET BUATAN SENDIRI
# =====================================================================
def huruf(ukuran, tebal=False, pixel=False):
    # ukuran negatif = satuan piksel, agar tata letak tidak berubah di layar HiDPI
    nama = "Consolas" if pixel else "Segoe UI"
    return (nama, -ukuran, "bold" if tebal else "normal")


def kotak_bulat(canvas, x1, y1, x2, y2, r, **opsi):
    """Persegi bersudut bulat memakai polygon yang dihaluskan."""
    titik = [x1 + r, y1, x1 + r, y1, x2 - r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
             x2, y1 + r, x2, y2 - r, x2, y2 - r, x2, y2, x2 - r, y2, x2 - r, y2,
             x1 + r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y2 - r, x1, y1 + r,
             x1, y1 + r, x1, y1]
    return canvas.create_polygon(titik, smooth=True, **opsi)


# [MATERI: Inheritance] Kartu adalah Canvas yang punya latar bersudut bulat
class Kartu(tk.Canvas):
    def __init__(self, induk, x, y, lebar, tinggi, warna):
        super().__init__(induk, bg=W["krem"], highlightthickness=0)
        self.warna = warna
        self.place(x=x, y=y, width=lebar + 4, height=tinggi + 4)
        kotak_bulat(self, 3, 4, lebar + 3, tinggi + 3, 18,
                    fill=W["bayang"], outline=W["bayang"])
        self.bentuk = kotak_bulat(self, 1, 1, lebar - 1, tinggi - 1, 18,
                                  fill=warna, outline=W["gelap"], width=2)


def warna_latar(induk):
    return getattr(induk, "warna", None) or induk["bg"]


def buat_label(induk, x, y, teks="", ukuran=14, tebal=False, warna=None,
               pixel=False, lebar=None, rata="w"):
    label = tk.Label(induk, text=teks, font=huruf(ukuran, tebal, pixel),
                     bg=warna_latar(induk), fg=warna or W["gelap"], anchor=rata,
                     justify="left", bd=0)
    if lebar:
        label.place(x=x, y=y, width=lebar)
    else:
        label.place(x=x, y=y)
    return label


def buat_tombol(induk, x, y, lebar, tinggi, teks, perintah,
                warna=None, tulisan=None, ukuran=15):
    # [MATERI: GUI] command menghubungkan tombol dengan function
    tombol = tk.Button(induk, text=teks, command=perintah,
                       font=huruf(ukuran, True, True),
                       bg=warna or W["magenta"], fg=tulisan or W["putih"],
                       activebackground=W["kuning"], activeforeground=W["gelap"],
                       disabledforeground=W["abu"], relief="flat", bd=0,
                       cursor="hand2")
    tombol.place(x=x, y=y, width=lebar, height=tinggi)
    tombol.warna_asli = (tombol["bg"], tombol["fg"])

    # efek hover: warna berubah saat kursor di atas tombol
    def masuk(event):
        if str(tombol["state"]) != "disabled":
            tombol.warna_asli = (tombol["bg"], tombol["fg"])
            tombol.config(bg=W["kuning"], fg=W["gelap"])

    def keluar(event):
        if tombol["bg"] == W["kuning"]:
            tombol.config(bg=tombol.warna_asli[0], fg=tombol.warna_asli[1])

    tombol.bind("<Enter>", masuk)
    tombol.bind("<Leave>", keluar)
    return tombol


def buat_input(induk, x, y, lebar, tinggi, aksi, ukuran=20):
    kotak = tk.Entry(induk, font=huruf(ukuran, True, True), bd=0,
                     highlightthickness=2, highlightbackground=W["gelap"],
                     highlightcolor=W["magenta"], disabledbackground=W["mati"])
    kotak.place(x=x, y=y, width=lebar, height=tinggi)
    kotak.bind("<Return>", lambda event: aksi())     # tekan Enter
    return kotak


def buat_bar(induk, x, y, lebar, gaya):
    bar = ttk.Progressbar(induk, style=gaya + ".Horizontal.TProgressbar",
                          maximum=100)
    bar.place(x=x, y=y, width=lebar, height=16)
    return bar


# [ANIMASI] karakter yang bergerak. Satu bingkai = satu panggilan gerak()
class Maskot(tk.Canvas):
    # pola gerak: daftar posisi naik-turun (piksel) tiap bingkai
    POLA = {
        "normal": [0, 0, 0, -1, -2, -3, -4, -4, -4, -3, -2, -1],
        "senang": [0, -6, -11, -14, -11, -6, 0, 2],
        "levelup": [0, -8, -14, -17, -14, -8, 0, 3],
        "sedih": [0, 1, 1, 2, 2, 3, 3, 3, 3, 2, 2, 1],
        "kaget": [0, -1, -2, -1],
        "lemas": [4, 4, 4, 4, 5, 5, 6, 6, 6, 6, 5, 5],
    }

    def __init__(self, induk, x, y, lebar, tinggi, skala, latar):
        super().__init__(induk, bg=latar, highlightthickness=0)
        self.place(x=x, y=y, width=lebar, height=tinggi)
        self.skala = skala
        self.lebar = lebar
        self.kiri = (lebar - 32 * skala) // 2
        self.atas = tinggi - 46 * skala
        self.suasana = "normal"
        self.tik = 0            # nomor bingkai
        self.mata_tutup = False
        self.geser_x = 0
        self.geser_y = 0
        self.melayang = []      # teks yang sedang naik: [id, sisa bingkai]
        # bayangan di lantai
        tengah = lebar // 2
        dasar = tinggi - 2 * skala
        self.create_oval(tengah - 12 * skala, dasar - skala, tengah + 12 * skala,
                         dasar + skala, fill="#B9AFC4", width=0)
        self._gambar_ulang()

    def _gambar_ulang(self):
        gambar_maskot(self, self.kiri, self.atas, self.skala, self.suasana,
                      self.mata_tutup)
        self.geser_x = 0
        self.geser_y = 0
        self.tag_raise("melayang")

    def atur_suasana(self, suasana, teks=""):
        self.suasana = suasana
        self.tik = 0
        self.mata_tutup = False
        self._gambar_ulang()
        self.delete("melayang")
        self.melayang = []
        if teks:                # contoh: "+60 XP" atau "-1 HP"
            ukuran = max(13, self.skala * 3)
            nomor = self.create_text(self.lebar // 2, ukuran // 2 + 28,
                                     text=teks, fill=W["plum"], tags="melayang",
                                     font=huruf(ukuran, True, True))
            self.melayang = [[nomor, 26]]

    def gerak(self):
        self.tik += 1
        # berkedip: mata tertutup 3 bingkai setiap 50 bingkai
        tutup = self.suasana in ("normal", "kaget") and self.tik % 50 >= 47
        if tutup != self.mata_tutup:
            self.mata_tutup = tutup
            self._gambar_ulang()

        pola = self.POLA[self.suasana]
        lambat = 1 if self.suasana in ("senang", "levelup", "kaget") else 2
        y = pola[(self.tik // lambat) % len(pola)] * self.skala // 6
        x = 0
        if self.suasana == "kaget" and self.tik < 14:       # gemetar
            x = 4 if self.tik % 2 else -4
        # move() hanya menggeser gambar, jadi ringan dan tidak freeze
        self.move("maskot", x - self.geser_x, y - self.geser_y)
        self.geser_x, self.geser_y = x, y

        self.delete("hiasan")
        if self.suasana in ("senang", "levelup"):            # bintang berkelip
            for i, (px, py) in enumerate([(1, 8), (29, 12), (2, 30), (30, 34)]):
                if (self.tik // 3 + i) % 2 == 0:
                    sx = self.kiri + px * self.skala
                    sy = self.atas + py * self.skala
                    s = self.skala
                    self.create_rectangle(sx - s, sy, sx + 2 * s, sy + s,
                                          fill="#F2B705", width=0, tags="hiasan")
                    self.create_rectangle(sx, sy - s, sx + s, sy + 2 * s,
                                          fill="#F2B705", width=0, tags="hiasan")
        elif self.suasana == "lemas":                        # Zzz
            naik = self.tik % 24
            self.create_text(self.kiri + 29 * self.skala,
                             self.atas + 10 * self.skala - naik, text="z Z",
                             fill=W["biru_tua"], tags="hiasan",
                             font=huruf(max(11, self.skala * 3), True, True))

        for item in self.melayang:
            self.move(item[0], 0, -1)
            item[1] -= 1
            if item[1] <= 0:
                self.delete(item[0])
        self.melayang = [item for item in self.melayang if item[1] > 0]


# =====================================================================
# 5. HALAMAN
# =====================================================================
# [MATERI: Inheritance] semua halaman mewarisi class Halaman
class Halaman(tk.Frame):
    judul = ""

    def __init__(self, induk, app):
        super().__init__(induk, bg=W["krem"])
        self.app = app
        self.data = app.data
        self.maskot = None
        self.dikunci = []       # widget yang dimatikan saat dompet terkunci
        if self.judul:
            kepala = Kartu(self, 16, 14, 984, 52, W["pink"])
            buat_label(kepala, 20, 13, self.judul, 22, True, W["plum"], True)
            self.lbl_hp = buat_label(kepala, 640, 16, ukuran=18, tebal=True,
                                     warna=W["magenta"], lebar=320, rata="e")
        self.buat_isi()

    def buat_isi(self):
        raise NotImplementedError("Halaman anak wajib punya buat_isi()")

    def perbarui(self):
        # tampilan yang sama untuk semua halaman: status kunci dan HP
        status = "disabled" if self.data.terkunci else "normal"
        for widget in self.dikunci:
            widget.config(state=status)
        if self.judul:
            self.lbl_hp.config(text="HP " + "♥" * self.data.hp +
                               "♡" * (HP_MAKSIMAL - self.data.hp))

    def tampil_suasana(self, pesan, suasana, melayang):
        """Dipanggil saat notifikasi keluar dari antrean."""

    def _pilihan_kantong(self, induk, x, y):
        for geser, teks, nilai in [(0, "Dana Darurat", "darurat"),
                                   (150, "Wishlist", "wishlist")]:
            radio = tk.Radiobutton(induk, text=teks, value=nilai,
                                   variable=self.app.kantong, font=huruf(14, True),
                                   bg=warna_latar(induk),
                                   activebackground=warna_latar(induk))
            radio.place(x=x + geser, y=y)
            self.dikunci.append(radio)


class HalamanHome(Halaman):
    """Dashboard: header, HP, dompet, karakter, wishlist, dan transaksi."""

    def buat_isi(self):
        # --- header ---
        kepala = Kartu(self, 16, 12, 984, 66, W["putih"])
        gambar_judul(kepala, 20, 21, "SAVEQUEST", 4, W["magenta"], W["gelap"])
        self.lbl_sapa = buat_label(kepala, 270, 10, ukuran=16, tebal=True, lebar=360)
        buat_label(kepala, 270, 36, "Dompet sehat dimulai dari hari ini.", 13,
                   warna=W["abu"])
        self.lbl_level = buat_label(kepala, 640, 10, ukuran=15, tebal=True,
                                    warna=W["plum"], pixel=True, lebar=322)
        self.bar_xp = buat_bar(kepala, 640, 33, 322, "Ungu")
        self.lbl_xp = buat_label(kepala, 640, 50, ukuran=11, warna=W["abu"],
                                 lebar=322, rata="e")

        # --- kesehatan dompet ---
        sehat = Kartu(self, 16, 90, 984, 70, W["pink"])
        buat_label(sehat, 20, 12, "NYAWA DOMPET", 15, True, W["plum"], True)
        self.lbl_angka_hp = buat_label(sehat, 20, 36, ukuran=13)
        self.hati = tk.Canvas(sehat, bg=W["pink"], highlightthickness=0)
        self.hati.place(x=170, y=10, width=270, height=48)
        self.lbl_status = buat_label(sehat, 460, 23, ukuran=17, tebal=True,
                                     lebar=300)
        self.btn_pulih = buat_tombol(sehat, 774, 15, 190, 40, "RECOVER / RESTART",
                                     self.app.aksi_pulih, W["plum"], ukuran=13)
        self.hp_tampil = self.data.hp
        self.kedip_hati = 0

        # --- karakter ---
        tokoh = Kartu(self, 16, 174, 276, 450, W["biru"])
        self.balon = tk.Label(tokoh, font=huruf(14, True), bg=W["putih"],
                              fg=W["gelap"], wraplength=220, justify="center")
        self.balon.place(x=18, y=16, width=240, height=86)
        # ekor balon percakapan
        tokoh.create_polygon(124, 100, 152, 100, 138, 116, fill=W["putih"],
                             outline="")
        self.maskot = Maskot(tokoh, 18, 118, 240, 276, 5, W["biru"])
        self.lbl_gelar = tk.Label(tokoh, font=huruf(14, True, True),
                                  bg=W["plum"], fg=W["putih"])
        self.lbl_gelar.place(x=18, y=402, width=240, height=32)

        # --- dompet ---
        dompet = Kartu(self, 306, 174, 336, 252, W["putih"])
        buat_label(dompet, 18, 14, "TOTAL SALDO", 14, True, W["abu"], True)
        self.lbl_total = buat_label(dompet, 18, 36, ukuran=32, tebal=True,
                                    warna=W["plum"], pixel=True, lebar=304)
        buat_label(dompet, 18, 92, "♥ Dana darurat", 15, True)
        self.lbl_darurat = buat_label(dompet, 160, 92, ukuran=15, tebal=True,
                                      lebar=156, rata="e")
        buat_label(dompet, 18, 126, "Progress target tabungan", 13, warna=W["abu"])
        self.bar_darurat = buat_bar(dompet, 18, 150, 298, "Pink")
        self.lbl_progres = buat_label(dompet, 18, 172, ukuran=13, lebar=298)
        buat_label(dompet, 18, 210, "★ Tabungan wishlist", 15, True)
        self.lbl_kantong = buat_label(dompet, 170, 210, ukuran=15, tebal=True,
                                      lebar=146, rata="e")

        # --- wishlist ---
        ingin = Kartu(self, 306, 440, 336, 184, W["kuning"])
        buat_label(ingin, 18, 12, "GADGET IMPIAN", 14, True, W["plum"], True)
        self.lbl_gadget = buat_label(ingin, 18, 34, ukuran=15, tebal=True, lebar=298)
        self.lbl_harga = buat_label(ingin, 18, 64, ukuran=14, lebar=298)
        self.bar_wishlist = buat_bar(ingin, 18, 92, 298, "Biru")
        self.lbl_wishlist = buat_label(ingin, 18, 114, ukuran=13, lebar=298)
        buat_tombol(ingin, 18, 142, 298, 30, "LIHAT & ATUR WISHLIST ▶",
                    lambda: self.app.buka("wishlist"), W["plum"], ukuran=13)

        # --- transaksi cepat ---
        kartu = Kartu(self, 656, 174, 344, 450, W["lime"])
        buat_label(kartu, 18, 12, "TRANSAKSI", 17, True, W["gelap"], True)
        buat_label(kartu, 18, 40, "Nominal (Rp)", 13, True)
        self.input = buat_input(kartu, 18, 62, 308, 38, self.aksi_simpan)
        self.dikunci.append(self.input)
        self._pilihan_kantong(kartu, 14, 108)
        self.dikunci.append(buat_tombol(kartu, 18, 142, 148, 42, "SAVE +",
                                        self.aksi_simpan, W["plum"], ukuran=18))
        self.dikunci.append(buat_tombol(kartu, 178, 142, 148, 42, "SPEND -",
                                        self.aksi_belanja, ukuran=18))
        buat_label(kartu, 18, 192, "SPEND = jajan impulsif, HP berkurang 1", 12,
                   warna=W["abu"])
        buat_label(kartu, 18, 220, "RIWAYAT", 14, True, pixel=True)
        self.btn_undo = buat_tombol(kartu, 220, 214, 106, 30, "", self.app.aksi_undo,
                                    W["putih"], W["gelap"], 12)
        self.dikunci.append(self.btn_undo)
        self.tabel = tk.Frame(kartu, bg=W["putih"])
        self.tabel.place(x=18, y=250, width=308, height=148)
        buat_tombol(kartu, 18, 406, 308, 32, "SEMUA RIWAYAT & EMERGENCY ▶",
                    lambda: self.app.buka("transaksi"), W["putih"], W["gelap"], 13)

    def aksi_simpan(self):
        self.app.transaksi("save", self.input)

    def aksi_belanja(self):
        self.app.transaksi("spend", self.input)

    def gambar_nyawa(self):
        # [FITUR HP] 5 hati: magenta = aktif, abu-abu = hilang
        self.hati.delete("all")
        for i in range(HP_MAKSIMAL):
            if i < self.data.hp:
                gambar_hati(self.hati, 6 + i * 52, 6, 6, W["magenta"], PUTIH)
            elif i < self.hp_tampil and self.kedip_hati % 4 < 2:
                gambar_hati(self.hati, 6 + i * 52, 6, 6, "#FF8A3D")   # baru hilang
            else:
                gambar_hati(self.hati, 6 + i * 52, 6, 6, W["mati"])

    def animasi_hati(self):
        """Hati yang baru hilang berkedip sebentar."""
        if self.kedip_hati > 0:
            self.kedip_hati -= 1
            if self.kedip_hati == 0:
                self.hp_tampil = self.data.hp
            self.gambar_nyawa()

    def perbarui(self):
        super().perbarui()
        d = self.data
        if d.hp < self.hp_tampil:
            self.kedip_hati = 20
        else:
            self.hp_tampil = d.hp
            self.kedip_hati = 0
        self.gambar_nyawa()
        self.lbl_angka_hp.config(text="HP {} / {}".format(d.hp, HP_MAKSIMAL))
        warna = W["magenta"] if d.hp <= 1 else W["gelap"]
        self.lbl_status.config(text=d.status_dompet(), fg=warna)
        if d.terkunci:
            self.btn_pulih.place(x=774, y=15, width=190, height=40)
        else:
            self.btn_pulih.place_forget()

        jam = datetime.now().hour
        if 4 <= jam < 11:
            waktu = "pagi"
        elif 11 <= jam < 15:
            waktu = "siang"
        elif 15 <= jam < 18:
            waktu = "sore"
        else:
            waktu = "malam"
        self.lbl_sapa.config(text="Selamat " + waktu + ", " + d.nama_pemain + "!")
        self.lbl_level.config(text="LV {} · {} XP".format(d.level, d.xp))
        self.bar_xp["value"] = d.xp % XP_PER_LEVEL
        self.lbl_xp.config(text="{} XP lagi ke Level {}".format(
            XP_PER_LEVEL - d.xp % XP_PER_LEVEL, d.level + 1))
        self.lbl_gelar.config(text=d.gelar)

        total = format_rupiah(d.total)
        self.lbl_total.config(text=total,
                              font=huruf(32 if len(total) <= 14 else 24, True, True))
        self.lbl_darurat.config(text=format_rupiah(d.darurat))
        self.bar_darurat["value"] = d.progres_darurat()
        self.lbl_progres.config(text="{:.1f}% dari {}".format(
            d.progres_darurat(), format_rupiah(d.target_darurat)))
        self.lbl_kantong.config(text=format_rupiah(d.wishlist))
        self.lbl_gadget.config(text=d.nama_gadget)
        self.lbl_harga.config(text="Harga target: " + format_rupiah(d.harga_gadget))
        self.bar_wishlist["value"] = d.progres_wishlist()
        self.lbl_wishlist.config(text="{:.1f}% tercapai".format(d.progres_wishlist()))

        self.btn_undo.config(text="↶ UNDO " + str(d.undo_stack.size()))
        for anak in self.tabel.winfo_children():
            anak.destroy()
        daftar = d.ambil_riwayat()
        if not daftar:
            buat_label(self.tabel, 10, 10, "Belum ada transaksi.", 13, warna=W["abu"])
        # [MATERI: For Loop] 5 transaksi terbaru
        for i, t in enumerate(daftar[:5]):
            y = 4 + i * 28
            tk.Label(self.tabel, text=t["jenis"], font=huruf(11, True, True),
                     bg=W["lime"] if t["jenis"] == "SAVE" else W["pink"],
                     fg=W["gelap"]).place(x=6, y=y, width=80, height=24)
            buat_label(self.tabel, 92, y + 3, format_rupiah(t["nominal"]), 13, True,
                       lebar=134, rata="e")
            buat_label(self.tabel, 230, y + 3, "{:+d} XP".format(t["xp"]), 12, True,
                       W["plum"], lebar=72, rata="e")

    def tampil_suasana(self, pesan, suasana, melayang):
        warna = {"levelup": W["kuning"], "sedih": W["pink"],
                 "lemas": "#E4DDE3"}.get(suasana, W["putih"])
        self.balon.config(text=pesan, bg=warna)
        self.maskot.atur_suasana(suasana, melayang)


class HalamanTransaksi(Halaman):
    judul = "NABUNG & BELANJA"

    def buat_isi(self):
        self.filter_ke = 0
        self.urutan = "TERBARU"
        self.halaman_ke = 0

        # --- kartu menabung ---
        simpan = Kartu(self, 16, 80, 485, 176, W["lime"])
        buat_label(simpan, 18, 12, "NOMINAL TABUNGAN (Rp)", 15, True, pixel=True)
        self.in_tabung = buat_input(simpan, 18, 38, 449, 38, self.aksi_menabung)
        self._pilihan_kantong(simpan, 14, 82)
        tombol_save = buat_tombol(simpan, 18, 118, 449, 42, "SAVE +",
                                  self.aksi_menabung, W["plum"], ukuran=18)

        # --- kartu pengeluaran ---
        keluar = Kartu(self, 515, 80, 485, 176, W["pink"])
        buat_label(keluar, 18, 12, "NOMINAL PENGELUARAN (Rp)", 15, True, pixel=True)
        self.in_keluar = buat_input(keluar, 18, 38, 449, 38, self.aksi_belanja)
        buat_label(keluar, 18, 82, "SPEND = jajan impulsif (-XP dan -1 HP)", 13)
        buat_label(keluar, 18, 98, "EMERGENCY = pakai dana darurat (aman)", 13)
        tombol_spend = buat_tombol(keluar, 18, 118, 218, 42, "SPEND -",
                                   self.aksi_belanja, ukuran=18)
        tombol_darurat = buat_tombol(keluar, 249, 118, 218, 42, "EMERGENCY",
                                     self.aksi_darurat, W["kuning"], W["gelap"], 17)

        # --- kotak notifikasi ---
        self.notif = Kartu(self, 16, 270, 984, 112, W["putih"])
        self.maskot = Maskot(self.notif, 18, 6, 110, 100, 2, W["biru"])
        self.lbl_notif = tk.Label(self.notif, font=huruf(18, True), anchor="w",
                                  bg=W["putih"], fg=W["gelap"], justify="left",
                                  wraplength=630)
        self.lbl_notif.place(x=148, y=16, width=650, height=80)
        self.lbl_antrean = buat_label(self.notif, 810, 22, ukuran=13,
                                      warna=W["abu"], lebar=156, rata="e")
        self.lbl_saldo = buat_label(self.notif, 810, 66, ukuran=16, tebal=True,
                                    lebar=156, rata="e")

        # --- riwayat ---
        kartu = Kartu(self, 16, 396, 984, 228, W["biru"])
        buat_label(kartu, 18, 15, "RIWAYAT", 17, True, pixel=True)
        self.btn_filter = buat_tombol(kartu, 130, 10, 210, 32, "", self.ganti_filter,
                                      W["putih"], W["gelap"], 13)
        self.btn_urut = buat_tombol(kartu, 350, 10, 190, 32, "", self.ganti_urutan,
                                    W["putih"], W["gelap"], 13)
        buat_tombol(kartu, 570, 10, 40, 32, "◀", lambda: self.geser(-1),
                    W["putih"], W["gelap"], 13)
        self.lbl_halaman = buat_label(kartu, 616, 17, ukuran=13, lebar=60,
                                      rata="center")
        buat_tombol(kartu, 682, 10, 40, 32, "▶", lambda: self.geser(1),
                    W["putih"], W["gelap"], 13)
        self.btn_undo = buat_tombol(kartu, 806, 10, 160, 32, "", self.app.aksi_undo,
                                    W["plum"], ukuran=14)
        self.tabel = tk.Frame(kartu, bg=W["putih"])
        self.tabel.place(x=18, y=52, width=948, height=160)
        self.dikunci += [self.in_tabung, self.in_keluar, tombol_save, tombol_spend,
                         tombol_darurat, self.btn_undo]

    # ---------- aksi tombol ----------
    def aksi_menabung(self):
        self.app.transaksi("save", self.in_tabung)

    def aksi_belanja(self):
        self.app.transaksi("spend", self.in_keluar)

    def aksi_darurat(self):
        self.app.transaksi("emergency", self.in_keluar)

    def ganti_filter(self):
        self.filter_ke = (self.filter_ke + 1) % len(FILTER)
        self.halaman_ke = 0
        self.perbarui()

    def ganti_urutan(self):
        self.urutan = "TERBESAR" if self.urutan == "TERBARU" else "TERBARU"
        self.halaman_ke = 0
        self.perbarui()

    def geser(self, arah):
        self.halaman_ke += arah
        self.perbarui()

    # ---------- tampilan ----------
    def perbarui(self):
        super().perbarui()
        daftar = self.data.ambil_riwayat(FILTER[self.filter_ke], self.urutan)
        jumlah_halaman = max(1, (len(daftar) + BARIS_PER_HALAMAN - 1)
                             // BARIS_PER_HALAMAN)
        self.halaman_ke = max(0, min(self.halaman_ke, jumlah_halaman - 1))
        awal = self.halaman_ke * BARIS_PER_HALAMAN

        self.btn_filter.config(text="Filter: " + FILTER[self.filter_ke])
        self.btn_urut.config(text="Urut: " + self.urutan)
        self.btn_undo.config(text="↶ UNDO (" + str(self.data.undo_stack.size()) + ")")
        self.lbl_halaman.config(text="{}/{}".format(self.halaman_ke + 1,
                                                    jumlah_halaman))
        self.lbl_saldo.config(text=format_rupiah(self.data.total))

        for anak in self.tabel.winfo_children():
            anak.destroy()
        if not daftar:
            buat_label(self.tabel, 14, 12, "Belum ada transaksi di sini.", 14,
                       warna=W["abu"])
        # [MATERI: For Loop] menampilkan riwayat transaksi
        for i, t in enumerate(daftar[awal:awal + BARIS_PER_HALAMAN]):
            y = 5 + i * 30
            masuk = t["jenis"] == "SAVE"
            buat_label(self.tabel, 14, y + 4, t["waktu"], 13, warna=W["abu"])
            tk.Label(self.tabel, text=t["jenis"], font=huruf(13, True, True),
                     bg=W["lime"] if masuk else W["pink"],
                     fg=W["gelap"]).place(x=140, y=y, width=110, height=26)
            buat_label(self.tabel, 274, y + 4, t["ket"], 13, lebar=330)
            tanda = "+" if masuk else "-"
            if t["jenis"] == "DITOLAK":
                tanda = ""
            buat_label(self.tabel, 610, y + 3, tanda + format_rupiah(t["nominal"]),
                       14, True, lebar=200, rata="e")
            buat_label(self.tabel, 830, y + 4, "{:+d} XP".format(t["xp"]), 13, True,
                       W["plum"], lebar=100, rata="e")

    def tampil_suasana(self, pesan, suasana, melayang):
        self.lbl_notif.config(text=pesan)
        self.lbl_antrean.config(text="Antrean notif: " + str(self.data.antrean.size()))
        self.maskot.atur_suasana(suasana, melayang)


class HalamanWishlist(Halaman):
    judul = "WISHLIST & PENGATURAN"

    def buat_isi(self):
        # --- gadget impian ---
        gadget = Kartu(self, 16, 80, 600, 256, W["kuning"])
        ikon = tk.Canvas(gadget, bg=W["kuning"], highlightthickness=0)
        ikon.place(x=24, y=20, width=100, height=156)
        gambar_gadget(ikon, 1, 1, 7)
        buat_label(gadget, 150, 18, "GADGET IMPIAN", 13, True, W["plum"], True)
        self.lbl_nama = buat_label(gadget, 150, 40, ukuran=20, tebal=True, lebar=420)
        self.lbl_harga = buat_label(gadget, 150, 76, ukuran=15, lebar=420)
        self.lbl_terkumpul = buat_label(gadget, 150, 100, ukuran=15, lebar=420)
        self.lbl_sisa = buat_label(gadget, 150, 124, ukuran=15, lebar=420)
        self.lbl_dibeli = buat_label(gadget, 150, 150, ukuran=13,
                                     warna=W["abu"], lebar=420)
        self.bar_wishlist = buat_bar(gadget, 24, 188, 470, "Biru")
        self.lbl_persen = buat_label(gadget, 500, 186, ukuran=14, tebal=True,
                                     lebar=76, rata="e")
        self.btn_beli = buat_tombol(gadget, 24, 214, 552, 32, "", self.aksi_beli)

        # --- pengaturan ---
        atur = Kartu(self, 16, 350, 600, 274, W["putih"])
        buat_label(atur, 20, 10, "PENGATURAN", 17, True, W["plum"], True)
        self.input = []
        for i, teks in enumerate(["Nama pemain", "Nama gadget", "Harga gadget (Rp)",
                                  "Target dana darurat (Rp)"]):
            y = 38 + i * 41
            buat_label(atur, 20, y + 6, teks, 14, True)
            self.input.append(buat_input(atur, 240, y, 340, 33, self.aksi_simpan, 15))
        self.lbl_pesan = tk.Label(atur, font=huruf(13, True), bg=W["biru"],
                                  fg=W["gelap"], wraplength=540)
        self.lbl_pesan.place(x=20, y=204, width=560, height=24)
        buat_tombol(atur, 20, 234, 390, 32, "SIMPAN PENGATURAN", self.aksi_simpan,
                    W["plum"])
        buat_tombol(atur, 424, 234, 156, 32, "RESET DATA", self.aksi_reset,
                    W["pink"], W["gelap"], 13)

        # --- level & XP ---
        level = Kartu(self, 630, 80, 370, 256, W["lime"])
        self.lbl_level = buat_label(level, 20, 12, ukuran=30, tebal=True,
                                    warna=W["plum"], pixel=True)
        self.lbl_gelar = buat_label(level, 20, 52, ukuran=15, tebal=True, lebar=330)
        self.bar_xp = buat_bar(level, 20, 82, 330, "Ungu")
        self.lbl_xp = buat_label(level, 20, 106, ukuran=13, lebar=330)
        aturan = ["ATURAN MAIN", "SAVE: +10 XP, +1 tiap Rp10.000",
                  "SPEND: -1 HP, -15 XP, -1 tiap Rp10.000",
                  "Melebihi saldo: ditolak, -20 XP", "Beli gadget: +50 XP",
                  "HP 0: dompet terkunci"]
        for i, teks in enumerate(aturan):
            buat_label(level, 20, 134 + i * 19, teks, 13, i == 0)

        # --- dana darurat ---
        darurat = Kartu(self, 630, 350, 370, 274, W["pink"])
        buat_label(darurat, 20, 12, "♥ DANA DARURAT", 17, True, pixel=True)
        self.lbl_darurat = buat_label(darurat, 20, 42, ukuran=14, lebar=330)
        self.lbl_target = buat_label(darurat, 20, 64, ukuran=14, lebar=330)
        self.bar_darurat = buat_bar(darurat, 20, 92, 330, "Pink")
        self.lbl_persen_darurat = buat_label(darurat, 20, 114, ukuran=14,
                                             tebal=True, lebar=330, rata="center")
        self.maskot = Maskot(darurat, 110, 138, 150, 126, 2, W["pink"])
        self.isi_input()

    def isi_input(self):
        nilai = [self.data.nama_pemain, self.data.nama_gadget,
                 str(self.data.harga_gadget), str(self.data.target_darurat)]
        for kotak, isi in zip(self.input, nilai):
            kotak.delete(0, "end")
            kotak.insert(0, isi)

    def aksi_simpan(self):
        self.data.antrean.clear()
        if self.data.atur_target(*[kotak.get() for kotak in self.input]):
            self.isi_input()
        self.app.perbarui_tampilan(segera=True)

    def aksi_beli(self):
        self.data.antrean.clear()
        self.data.beli_gadget()
        self.app.perbarui_tampilan(segera=True)

    def aksi_reset(self):
        if messagebox.askyesno("Reset Data", "Hapus semua tabungan, XP, dan riwayat?"):
            self.data.reset()
            self.isi_input()
            self.app.sembunyikan_kunci()
            self.app.perbarui_tampilan(segera=True)

    def perbarui(self):
        super().perbarui()
        d = self.data
        self.lbl_nama.config(text=d.nama_gadget)
        self.lbl_harga.config(text="Harga : " + format_rupiah(d.harga_gadget))
        self.lbl_terkumpul.config(text="Terkumpul : " + format_rupiah(d.wishlist))
        self.lbl_sisa.config(text="Kurang : " +
                             format_rupiah(max(0, d.harga_gadget - d.wishlist)))
        self.lbl_dibeli.config(text="Gadget sudah dibeli: " + str(d.gadget_dibeli))
        self.bar_wishlist["value"] = d.progres_wishlist()
        self.lbl_persen.config(text="{:.1f}%".format(d.progres_wishlist()))
        if d.terkunci:
            self.btn_beli.config(text="DOMPET TERKUNCI", state="disabled")
        elif d.wishlist_siap():
            self.btn_beli.config(text="★ BELI SEKARANG ★", state="normal")
        else:
            self.btn_beli.config(text="Tabungan belum cukup", state="disabled")
        self.lbl_level.config(text="LEVEL " + str(d.level))
        self.lbl_gelar.config(text=d.gelar)
        self.bar_xp["value"] = d.xp % XP_PER_LEVEL
        self.lbl_xp.config(text="{} XP total  •  {}/100 menuju naik level".format(
            d.xp, d.xp % XP_PER_LEVEL))
        self.lbl_darurat.config(text="Saldo : " + format_rupiah(d.darurat))
        self.lbl_target.config(text="Target : " + format_rupiah(d.target_darurat))
        self.bar_darurat["value"] = d.progres_darurat()
        self.lbl_persen_darurat.config(text="{:.1f}%".format(d.progres_darurat()))

    def tampil_suasana(self, pesan, suasana, melayang):
        self.lbl_pesan.config(text=pesan)
        self.maskot.atur_suasana(suasana, melayang)


# =====================================================================
# 6. APLIKASI
# =====================================================================
class OverlayKunci(tk.Frame):
    """[WALLET LOCK] layar penutup saat nyawa habis."""

    def __init__(self, induk, app):
        super().__init__(induk, bg=W["gelap"])
        kartu = tk.Frame(self, bg=W["krem"], highlightthickness=5,
                         highlightbackground=W["magenta"])
        kartu.place(x=260, y=40, width=500, height=560)
        buat_label(kartu, 0, 18, "WALLET LOCKED!", 38, True, W["magenta"], True,
                   490, "center")
        buat_label(kartu, 0, 70, "Your energy has run out.\n"
                   "Take a break and recover your wallet.", 16, True,
                   lebar=490, rata="center").config(justify="center")
        hati = tk.Canvas(kartu, bg=W["krem"], highlightthickness=0)
        hati.place(x=125, y=126, width=240, height=34)
        for i in range(HP_MAKSIMAL):
            gambar_hati(hati, 8 + i * 48, 4, 4, W["mati"])
        buat_label(kartu, 0, 164, "Kamu sudah kehabisan 5 nyawa (HP 0/5).", 14,
                   warna=W["abu"], lebar=490, rata="center")
        self.maskot = Maskot(kartu, 145, 190, 200, 232, 4, W["krem"])
        self.maskot.atur_suasana("lemas")
        buat_label(kartu, 0, 430, "Saldo, XP, level, dan riwayatmu tetap aman.", 13,
                   warna=W["abu"], lebar=490, rata="center")
        buat_tombol(kartu, 60, 460, 370, 46, "RECOVER / RESTART", app.aksi_pulih,
                    ukuran=19)
        buat_tombol(kartu, 140, 514, 210, 28, "Lihat data saja",
                    app.sembunyikan_kunci, W["biru"], W["gelap"], 12)


class SaveQuestApp:
    def __init__(self, root, data=None):
        self.root = root
        self.data = data or DataPengguna()
        self.sedang_notif = False       # [MATERI: Boolean]
        self.jadwal = None              # id after() untuk notifikasi
        self.kunci_tampil = False

        root.title("SaveQuest - Simulator Tabungan Dana Darurat & Wishlist Gadget")
        root.geometry("{}x{}".format(LEBAR, TINGGI))
        root.resizable(True, True)
        root.configure(bg=W["krem"])
        self.kantong = tk.StringVar(value="darurat")
        self._atur_gaya()
        self._buat_sidebar()

        wadah = tk.Frame(root, bg=W["krem"])
        wadah.place(x=SIDEBAR, y=0, width=ISI, height=TINGGI)
        # [MATERI TAMBAHAN: Dictionary] nama halaman -> objek halaman
        self.halaman = {"home": HalamanHome(wadah, self),
                        "transaksi": HalamanTransaksi(wadah, self),
                        "wishlist": HalamanWishlist(wadah, self)}
        for h in self.halaman.values():
            h.place(x=0, y=0, relwidth=1, relheight=1)
        self.overlay = OverlayKunci(root, self)

        self.buka("home")
        self.perbarui_tampilan()
        if self.data.terkunci:
            self.tampilkan_kunci()
        self.animasikan()               # mulai putaran animasi

    def _atur_gaya(self):
        gaya = ttk.Style()
        gaya.theme_use("clam")          # tema yang bisa diwarnai
        for nama, warna in [("Pink", W["magenta"]), ("Biru", W["biru_tua"]),
                            ("Ungu", W["plum"])]:
            gaya.configure(nama + ".Horizontal.TProgressbar", background=warna,
                           troughcolor="#EFE9EC", bordercolor=W["gelap"],
                           lightcolor=warna, darkcolor=warna, thickness=14)

    def _buat_sidebar(self):
        sisi = tk.Frame(self.root, bg=W["gelap"])
        sisi.place(x=0, y=0, width=SIDEBAR, height=TINGGI)
        buat_label(sisi, 0, 26, "★ MENU ★", 18, True, W["pink"], True,
                   SIDEBAR, "center")
        self.tombol_menu = {}
        menu = [("home", "⌂ DASHBOARD"), ("transaksi", "$ TRANSAKSI"),
                ("wishlist", "★ WISHLIST")]
        for i, (kunci, teks) in enumerate(menu):
            self.tombol_menu[kunci] = buat_tombol(
                sisi, 12, 74 + i * 52, 136, 42, teks,
                lambda k=kunci: self.buka(k), ukuran=14)
        self.lbl_mini = tk.Label(sisi, font=huruf(14, True, True), fg=W["pink"],
                                 bg=W["gelap"])
        self.lbl_mini.place(x=12, y=250, width=136, height=70)
        buat_label(sisi, 0, 576, "made originally by:\nAtthayya Saisha Raihanah\n"
                   "Teknik Komputer 2026", 10, False, W["biru"], False,
                   SIDEBAR, "center").config(justify="center")

    def buka(self, nama):
        self.aktif = nama
        self.halaman[nama].tkraise()
        for kunci, tombol in self.tombol_menu.items():
            terpilih = kunci == nama
            warna = W["magenta"] if terpilih else W["krem"]
            tombol.config(bg=warna, fg=W["putih"] if terpilih else W["gelap"])

    # ---------- aksi bersama ----------
    def transaksi(self, jenis, kotak):
        """Dipakai Dashboard dan halaman Transaksi."""
        teks = kotak.get()
        self.data.antrean.clear()       # tampilkan reaksi transaksi terbaru
        if jenis == "save":
            berhasil = self.data.menabung(teks, self.kantong.get())
        elif jenis == "spend":
            berhasil = self.data.belanja(teks)
        else:
            berhasil = self.data.pakai_darurat(teks)
        if berhasil:
            kotak.delete(0, "end")      # hapus sebelum input dinonaktifkan
        self.halaman["transaksi"].halaman_ke = 0
        self.perbarui_tampilan(segera=True)
        if berhasil and self.data.terkunci:
            self.tampilkan_kunci()

    def aksi_undo(self):
        self.data.undo()
        self.halaman["transaksi"].halaman_ke = 0
        self.perbarui_tampilan(segera=True)

    def aksi_pulih(self):
        if self.data.pulihkan():
            self.sembunyikan_kunci()
            self.perbarui_tampilan(segera=True)

    def tampilkan_kunci(self):
        # input sudah dinonaktifkan oleh perbarui(); overlay menutup halaman
        self.kunci_tampil = True
        self.overlay.place(x=SIDEBAR, y=0, width=ISI, height=TINGGI)
        self.overlay.tkraise()
        self.root.focus_set()

    def sembunyikan_kunci(self):
        self.kunci_tampil = False
        self.overlay.place_forget()

    # ---------- tampilan, notifikasi, animasi ----------
    def perbarui_tampilan(self, segera=False):
        """Memperbarui semua halaman lalu memproses antrean notifikasi."""
        for h in self.halaman.values():
            h.perbarui()
        self.lbl_mini.config(text="LEVEL {}\n{} XP\n♥ {}/{}".format(
            self.data.level, self.data.xp, self.data.hp, HP_MAKSIMAL))
        if segera and self.jadwal is not None:
            self.root.after_cancel(self.jadwal)
            self.jadwal = None
            self.sedang_notif = False
        if not self.sedang_notif:
            self.proses_antrean()

    def proses_antrean(self):
        # [MATERI: Queue] ambil notifikasi satu per satu (FIFO)
        notif = self.data.antrean.dequeue()
        if notif is None:
            self.sedang_notif = False
            self.jadwal = None
            self._kembali_santai()
            return
        self.sedang_notif = True
        pesan, suasana, melayang = notif
        for h in self.halaman.values():
            h.tampil_suasana(pesan, suasana, melayang)
        self.jadwal = self.root.after(JEDA_NOTIF, self.proses_antrean)

    def _kembali_santai(self):
        """Setelah antrean habis, ekspresi mengikuti kondisi HP."""
        if self.data.terkunci:
            suasana = "lemas"
        elif self.data.hp == 1:
            suasana = "kaget"
        else:
            suasana = "normal"
        for h in self.halaman.values():
            h.maskot.atur_suasana(suasana)

    def animasikan(self):
        # [ANIMASI] after() menjadwalkan bingkai berikutnya tanpa membekukan GUI.
        # Hanya maskot yang sedang terlihat yang digerakkan.
        if self.kunci_tampil:
            self.overlay.maskot.gerak()
        else:
            self.halaman[self.aktif].maskot.gerak()
            if self.aktif == "home":
                self.halaman["home"].animasi_hati()
        self.root.after(JEDA_ANIMASI, self.animasikan)

# =====================================================================
# TAMBAHAN: FITUR MULTI-GADGET DI HALAMAN WISHLIST
# =====================================================================
FILE_GADGET = os.path.join(FOLDER, "savequest_gadgets.json")


class HalamanWishlistPlus(HalamanWishlist):
    """Memperluas HalamanWishlist dengan antrean daftar gadget."""

    def buat_isi(self):
        super().buat_isi()
        self.daftar_gadget = self._muat_gadget()

        # Perkecil sedikit kartu PENGATURAN di kiri bawah agar muat daftar gadget
        # dan sisipkan kartu DAFTAR WISHLIST di bawah gadget impian
        kartu_list = Kartu(self, 16, 344, 600, 128, W["biru"])
        buat_label(kartu_list, 16, 8, "DAFTAR ANTREAN GADGET", 14, True, W["plum"], True)

        self.in_add_nama = buat_input(kartu_list, 16, 32, 210, 30, self.aksi_add_gadget, 13)
        self.in_add_harga = buat_input(kartu_list, 234, 32, 160, 30, self.aksi_add_gadget, 13)
        self.in_add_nama.insert(0, "Nama gadget...")
        self.in_add_harga.insert(0, "Harga (Rp)...")
        self.in_add_nama.bind("<FocusIn>", lambda e: self._bersih_hint(self.in_add_nama, "Nama gadget..."))
        self.in_add_harga.bind("<FocusIn>", lambda e: self._bersih_hint(self.in_add_harga, "Harga (Rp)..."))

        btn_add = buat_tombol(kartu_list, 404, 32, 180, 30, "+ ADD GADGET",
                              self.aksi_add_gadget, W["magenta"], ukuran=13)
        self.dikunci += [self.in_add_nama, self.in_add_harga, btn_add]

        self.wadah_gadget = tk.Frame(kartu_list, bg=W["putih"])
        self.wadah_gadget.place(x=16, y=68, width=568, height=50)

        # Geser kartu PENGATURAN sedikit ke bawah dan rapatkan jarak inputnya
        kartu_atur = self.lbl_pesan.master
        kartu_atur.place(x=16, y=478, width=604, height=150)
        for i, kotak in enumerate(self.input):
            y = 30 + i * 26
            kotak.place(x=230, y=y, width=350, height=23)
        # Rapikan posisi label input di kartu pengaturan
        label_atur = [w for w in kartu_atur.winfo_children() if isinstance(w, tk.Label) and w != self.lbl_pesan]
        for idx, lbl in enumerate(label_atur[1:5]):
            lbl.place(x=18, y=32 + idx * 26)
        self.lbl_pesan.place_forget()
        tombol_atur = [w for w in kartu_atur.winfo_children() if isinstance(w, tk.Button)]
        if len(tombol_atur) >= 2:
            tombol_atur[0].place(x=18, y=136, width=390, height=24)
            tombol_atur[1].place(x=420, y=136, width=160, height=24)
        kartu_atur.place(x=16, y=462, width=604, height=168)

    def _bersih_hint(self, entry, hint):
        if entry.get() == hint:
            entry.delete(0, "end")

    def _muat_gadget(self):
        if os.path.exists(FILE_GADGET):
            try:
                with open(FILE_GADGET, "r", encoding="utf-8") as f:
                    return json.load(f)
            except (OSError, ValueError):
                pass
        return []

    def _simpan_gadget(self):
        try:
            with open(FILE_GADGET, "w", encoding="utf-8") as f:
                json.dump(self.daftar_gadget, f, indent=4)
        except OSError:
            pass

    def aksi_add_gadget(self):
        if self.data.terkunci:
            return
        nama = " ".join(self.in_add_nama.get().split())
        teks_harga = self.in_add_harga.get()
        if nama in ("", "Nama gadget...") or len(nama) > 20:
            self.data._kabari("Nama gadget harus 1-20 karakter.", "kaget")
            self.app.perbarui_tampilan(segera=True)
            return
        try:
            harga = ubah_ke_angka(teks_harga)
        except ValueError as err:
            self.data._kabari(str(err), "kaget")
            self.app.perbarui_tampilan(segera=True)
            return

        self.daftar_gadget.append({"nama": nama, "harga": harga})
        self._simpan_gadget()
        self.in_add_nama.delete(0, "end")
        self.in_add_harga.delete(0, "end")
        self.data._kabari(f"'{nama}' ditambahkan ke antrean!", "senang")
        self.app.perbarui_tampilan(segera=True)

    def aksi_pilih_gadget(self, idx):
        if self.data.terkunci or not (0 <= idx < len(self.daftar_gadget)):
            return
        item = self.daftar_gadget[idx]
        self.data.nama_gadget = item["nama"]
        self.data.harga_gadget = item["harga"]
        self.data.simpan()
        self.isi_input()
        self.data._kabari(f"Target diganti ke {item['nama']}!", "senang")
        self.app.perbarui_tampilan(segera=True)

    def aksi_hapus_gadget(self, idx):
        if self.data.terkunci or not (0 <= idx < len(self.daftar_gadget)):
            return
        self.daftar_gadget.pop(idx)
        self._simpan_gadget()
        self.perbarui()

    def perbarui(self):
        super().perbarui()
        for w in self.wadah_gadget.winfo_children():
            w.destroy()
        if not self.daftar_gadget:
            buat_label(self.wadah_gadget, 10, 14, "Belum ada antrean gadget.", 12, warna=W["abu"])
            return
        # Tampilkan 2 antrean teratas secara ringkas dengan tombol Pilih & Hapus
        for i, g in enumerate(self.daftar_gadget[:2]):
            y = 2 + i * 24
            buat_label(self.wadah_gadget, 8, y + 2,
                       f"• {g['nama']} ({format_rupiah(g['harga'])})", 12, True, lebar=380)
            st = "disabled" if self.data.terkunci else "normal"
            b1 = buat_tombol(self.wadah_gadget, 400, y, 90, 21, "SET TARGET",
                             lambda idx=i: self.aksi_pilih_gadget(idx), W["lime"], W["gelap"], 10)
            b2 = buat_tombol(self.wadah_gadget, 496, y, 64, 21, "HAPUS",
                             lambda idx=i: self.aksi_hapus_gadget(idx), W["pink"], W["gelap"], 10)
            b1.config(state=st)
            b2.config(state=st)


class SaveQuestAppPlus(SaveQuestApp):
    def __init__(self, root, data=None):
        super().__init__(root, data)
        wadah = self.halaman["wishlist"].master
        self.halaman["wishlist"].destroy()
        self.halaman["wishlist"] = HalamanWishlistPlus(wadah, self)
        self.halaman["wishlist"].place(x=0, y=0, relwidth=1, relheight=1)
        self.buka(self.aktif)
        self.perbarui_tampilan()

# =====================================================================
# TAMBAHAN: AUTO-FIT TO SCREEN, MAXIMIZED & FULLSCREEN (F11)
# =====================================================================
class SaveQuestAppResizable(SaveQuestApp):
    def __init__(self, root, data=None):
        super().__init__(root, data)
        root.minsize(780, 420)
        self.fullscreen = False
        root.bind("<F11>", self.toggle_fullscreen)
        root.bind("<Escape>", lambda e: self.atur_fullscreen(False))

        # Catat koordinat awal (berdasarkan 1180x640) sebelum layar diperbesar
        root.update_idletasks()
        self._asal = {}
        self._skala_canvas = {}
        self._simpan_geometri(root)

        root.bind("<Configure>", self._saat_resize)

        # Otomatis maksimalkan jendela agar langsung memenuhi layar Windows
        try:
            root.state("zoomed")
        except tk.TclError:
            root.attributes("-fullscreen", True)

    def toggle_fullscreen(self, event=None):
        self.atur_fullscreen(not self.fullscreen)

    def atur_fullscreen(self, status):
        self.fullscreen = status
        self.root.attributes("-fullscreen", status)
        if not status:
            try:
                self.root.state("zoomed")
            except tk.TclError:
                pass

    def _simpan_geometri(self, induk):
        for w in induk.winfo_children():
            info = w.place_info()
            if info and not info.get("relwidth"):
                self._asal[w] = {
                    k: float(info[k]) for k in ("x", "y", "width", "height") if info.get(k)
                }
            if isinstance(w, tk.Canvas):
                self._skala_canvas[w] = (1.0, 1.0)
            self._simpan_geometri(w)

    def _saat_resize(self, event):
        if event.widget is not self.root:
            return
        # Hindari skala 0 atau mengecil sebelum jendela siap
        if event.width < 200 or event.height < 200:
            return
        sx = event.width / LEBAR
        sy = event.height / TINGGI

        for w, g in self._asal.items():
            if not w.winfo_exists():
                continue
            if w is self.overlay and not self.kunci_tampil:
                continue

            kw = {}
            if "x" in g: kw["x"] = round(g["x"] * sx)
            if "y" in g: kw["y"] = round(g["y"] * sy)
            if "width" in g: kw["width"] = max(1, round(g["width"] * sx))
            if "height" in g: kw["height"] = max(1, round(g["height"] * sy))
            w.place_configure(**kw)

            # Skalakan isi gambar di dalam Canvas (Kartu, Logo, Hati, Maskot)
            if w in self._skala_canvas:
                lama_x, lama_y = self._skala_canvas[w]
                if lama_x > 0 and lama_y > 0:
                    w.scale("all", 0, 0, sx / lama_x, sy / lama_y)
                    self._skala_canvas[w] = (sx, sy)
                    
# =====================================================================
# TAMBAHAN: FITUR ADD GADGET WISHLIST (MULTI-GADGET)
# =====================================================================
FILE_GADGET = os.path.join(FOLDER, "savequest_gadgets.json")


class HalamanWishlistPlus(HalamanWishlist):
    def buat_isi(self):
        super().buat_isi()
        self.daftar_gadget = self._muat_gadget()

        # Kartu baru di tengah kiri untuk tambah & pilih daftar gadget
        kartu_add = Kartu(self, 16, 344, 600, 122, W["biru"])
        buat_label(kartu_add, 16, 8, "+ ADD GADGET WISHLIST", 14, True, W["plum"], True)

        self.in_nama_g = buat_input(kartu_add, 16, 32, 220, 30, self.aksi_add_gadget, 13)
        self.in_harga_g = buat_input(kartu_add, 244, 32, 160, 30, self.aksi_add_gadget, 13)
        self.in_nama_g.insert(0, "Nama gadget...")
        self.in_harga_g.insert(0, "Harga (Rp)...")
        self.in_nama_g.bind("<FocusIn>", lambda e: self._hapus_hint(self.in_nama_g, "Nama gadget..."))
        self.in_harga_g.bind("<FocusIn>", lambda e: self._hapus_hint(self.in_harga_g, "Harga (Rp)..."))

        btn_add = buat_tombol(kartu_add, 412, 32, 172, 30, "+ ADD GADGET",
                              self.aksi_add_gadget, W["magenta"], ukuran=13)
        self.dikunci += [self.in_nama_g, self.in_harga_g, btn_add]

        self.wadah_list = tk.Frame(kartu_add, bg=W["putih"])
        self.wadah_list.place(x=16, y=68, width=568, height=46)

        # Geser & rapatkan kartu PENGATURAN di bawahnya agar muat
        kartu_atur = self.lbl_pesan.master
        kartu_atur.place(x=16, y=474, width=604, height=154)
        self.lbl_pesan.place_forget()
        label_atur = [w for w in kartu_atur.winfo_children() if isinstance(w, tk.Label)]
        for i, lbl in enumerate(label_atur[1:5]):
            lbl.place(x=18, y=32 + i * 24)
        for i, kotak in enumerate(self.input):
            kotak.place(x=230, y=30 + i * 24, width=350, height=22)
        tombol_atur = [w for w in kartu_atur.winfo_children() if isinstance(w, tk.Button)]
        if len(tombol_atur) >= 2:
            tombol_atur[0].place(x=18, y=126, width=390, height=23)
            tombol_atur[1].place(x=420, y=126, width=160, height=23)

    def _hapus_hint(self, entry, teks):
        if entry.get() == teks:
            entry.delete(0, "end")

    def _muat_gadget(self):
        if os.path.exists(FILE_GADGET):
            try:
                with open(FILE_GADGET, "r", encoding="utf-8") as f:
                    return json.load(f)
            except (OSError, ValueError):
                pass
        return []

    def _simpan_gadget(self):
        try:
            with open(FILE_GADGET, "w", encoding="utf-8") as f:
                json.dump(self.daftar_gadget, f, indent=4)
        except OSError:
            pass

    def aksi_add_gadget(self):
        if self.data.terkunci:
            return
        nama = " ".join(self.in_nama_g.get().split())
        if nama in ("", "Nama gadget...") or len(nama) > 20:
            self.data._kabari("Nama gadget harus 1-20 karakter.", "kaget")
            self.app.perbarui_tampilan(segera=True)
            return
        try:
            harga = ubah_ke_angka(self.in_harga_g.get())
        except ValueError as err:
            self.data._kabari(str(err), "kaget")
            self.app.perbarui_tampilan(segera=True)
            return

        self.daftar_gadget.append({"nama": nama, "harga": harga})
        self._simpan_gadget()
        self.in_nama_g.delete(0, "end")
        self.in_harga_g.delete(0, "end")
        self.data._kabari(f"'{nama}' ditambahkan ke daftar!", "senang")
        self.app.perbarui_tampilan(segera=True)

    def aksi_pilih(self, idx):
        if self.data.terkunci or not (0 <= idx < len(self.daftar_gadget)):
            return
        item = self.daftar_gadget[idx]
        self.data.nama_gadget = item["nama"]
        self.data.harga_gadget = item["harga"]
        self.data.simpan()
        self.isi_input()
        self.data._kabari(f"Target aktif: {item['nama']}!", "senang")
        self.app.perbarui_tampilan(segera=True)

    def aksi_hapus(self, idx):
        if self.data.terkunci or not (0 <= idx < len(self.daftar_gadget)):
            return
        self.daftar_gadget.pop(idx)
        self._simpan_gadget()
        self.perbarui()

    def perbarui(self):
        super().perbarui()
        for w in self.wadah_list.winfo_children():
            w.destroy()
        if not self.daftar_gadget:
            buat_label(self.wadah_list, 10, 12, "Belum ada antrean gadget.", 12, warna=W["abu"])
            return
        for i, g in enumerate(self.daftar_gadget[:2]):
            y = 2 + i * 22
            buat_label(self.wadah_list, 8, y + 1,
                       f"• {g['nama']} ({format_rupiah(g['harga'])})", 12, True, lebar=380)
            st = "disabled" if self.data.terkunci else "normal"
            b1 = buat_tombol(self.wadah_list, 400, y, 90, 20, "SET TARGET",
                             lambda idx=i: self.aksi_pilih(idx), W["lime"], W["gelap"], 10)
            b2 = buat_tombol(self.wadah_list, 496, y, 64, 20, "HAPUS",
                             lambda idx=i: self.aksi_hapus(idx), W["pink"], W["gelap"], 10)
            b1.config(state=st)
            b2.config(state=st)


class SaveQuestAppPlus(SaveQuestApp):
    def __init__(self, root, data=None):
        super().__init__(root, data)
        wadah = self.halaman["wishlist"].master
        self.halaman["wishlist"].destroy()
        self.halaman["wishlist"] = HalamanWishlistPlus(wadah, self)
        self.halaman["wishlist"].place(x=0, y=0, relwidth=1, relheight=1)
        self.buka(self.aktif)
        self.perbarui_tampilan()
        
# =====================================================================
# TAMBAHAN: TRANSFER SALDO + HEALING STREAK (+1 HP TIAP 5x WISHLIST)
# =====================================================================
class DataPenggunaTransfer(DataPengguna):
    def transfer_saldo(self, teks, arah):
        """arah: 'ke_wishlist' atau 'ke_darurat'. Tanpa penalti HP/XP."""
        if self._cek_terkunci():
            return False
        nominal = self._baca_nominal(teks)
        if nominal is None:
            return False

        if arah == "ke_wishlist":
            if nominal > self._darurat:
                self._kabari("Dana darurat tidak cukup untuk ditransfer!", "kaget")
                return False
            self.undo_stack.push(self._foto_data())
            self._darurat -= nominal
            self._wishlist += nominal
            ket = "Darurat -> Wishlist"
        else:
            if nominal > self._wishlist:
                self._kabari("Saldo wishlist tidak cukup untuk ditransfer!", "kaget")
                return False
            self.undo_stack.push(self._foto_data())
            self._wishlist -= nominal
            self._darurat += nominal
            ket = "Wishlist -> Darurat"

        self._catat("SAVE", nominal, 0, "Transfer: " + ket)
        self._kabari(f"Transfer {format_rupiah(nominal)} ({ket}) berhasil!", "senang", "TRANSFER")
        self.simpan()
        return True


class HalamanTransaksiTransfer(HalamanTransaksi):
    def buat_isi(self):
        super().buat_isi()
        self.notif.place(x=16, y=266, width=560, height=118)
        self.lbl_notif.place(x=136, y=14, width=410, height=58)
        self.lbl_antrean.place(x=136, y=84, width=180, height=20)
        self.lbl_antrean.config(anchor="w")
        self.lbl_saldo.place(x=330, y=82, width=215, height=22)

        tf = Kartu(self, 590, 266, 410, 118, W["kuning"])
        buat_label(tf, 14, 8, "TRANSFER SALDO ANTAR KANTONG", 12, True, W["plum"], True)
        self.in_tf = buat_input(tf, 14, 32, 382, 32, lambda: self.aksi_tf("ke_wishlist"), 14)
        b1 = buat_tombol(tf, 14, 72, 186, 32, "DARURAT → WISHLIST",
                         lambda: self.aksi_tf("ke_wishlist"), W["biru_tua"], W["putih"], 11)
        b2 = buat_tombol(tf, 210, 72, 186, 32, "WISHLIST → DARURAT",
                         lambda: self.aksi_tf("ke_darurat"), W["plum"], W["putih"], 11)
        self.dikunci += [self.in_tf, b1, b2]

    def aksi_tf(self, arah):
        self.data.antrean.clear()
        if self.data.transfer_saldo(self.in_tf.get(), arah):
            self.in_tf.delete(0, "end")
        self.halaman_ke = 0
        self.app.perbarui_tampilan(segera=True)


class SaveQuestAppTransfer(SaveQuestApp):
    def __init__(self, root, data=None):
        super().__init__(root, data or DataPenggunaTransfer())
        wadah = self.halaman["transaksi"].master
        self.halaman["transaksi"].destroy()
        self.halaman["transaksi"] = HalamanTransaksiTransfer(wadah, self)
        self.halaman["transaksi"].place(x=0, y=0, relwidth=1, relheight=1)
        self.buka(self.aktif)
        self.perbarui_tampilan()


# Pewarisan berantai: DataPenggunaHeal mewarisi DataPenggunaTransfer
class DataPenggunaHeal(DataPenggunaTransfer):
    def _atur_awal(self):
        super()._atur_awal()
        self.streak_wishlist = 0

    def _foto_data(self):
        foto = super()._foto_data()
        foto["streak_wishlist"] = self.streak_wishlist
        return foto

    def muat(self):
        super().muat()
        try:
            with open(self.file_data, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.streak_wishlist = int(data.get("streak_wishlist", 0))
        except (OSError, ValueError, TypeError):
            self.streak_wishlist = 0

    def undo(self):
        data_sebelum = self.undo_stack._isi[-1] if not self.undo_stack.is_empty() else None
        berhasil = super().undo()
        if berhasil and data_sebelum is not None:
            self.streak_wishlist = data_sebelum.get("streak_wishlist", 0)
            self.simpan()
        return berhasil

    def menabung(self, teks, kantong):
        hp_sebelum = self._hp
        berhasil = super().menabung(teks, kantong)
        if not berhasil:
            return False

        if kantong == "wishlist":
            self.streak_wishlist += 1
            if self.streak_wishlist >= 5:
                self.streak_wishlist = 0
                if hp_sebelum < HP_MAKSIMAL:
                    self._ubah_hp(1)
                    self._kabari("HEAL STREAK 5x! Nyawa pulih +1 HP!", "levelup", "+1 HP!")
                else:
                    self._kabari("STREAK 5x WISHLIST! HP sudah penuh (5/5).", "senang", "STREAK 5x!")
            else:
                sisa = 5 - self.streak_wishlist
                self._kabari(f"Streak Wishlist: {self.streak_wishlist}/5 ({sisa}x lagi +1 HP)", "senang")

        self.simpan()
        return True

    def belanja(self, teks):
        berhasil = super().belanja(teks)
        if berhasil:
            self.streak_wishlist = 0
            self.simpan()
        return berhasil


# Pewarisan berantai: SaveQuestAppHeal mewarisi SaveQuestAppTransfer
class SaveQuestAppHeal(SaveQuestAppTransfer):
    def __init__(self, root, data=None):
        super().__init__(root, data or DataPenggunaHeal())

# =====================================================================
# TAMBAHAN: HALAMAN DAILY QUEST / TANTANGAN HARIAN (IMPORT RANDOM)
# =====================================================================
import random

DAFTAR_QUEST = [
    {"judul": "Benteng Darurat", "desc": "Nabung minimal Rp20.000 ke Dana Darurat",
     "kantong": "darurat", "min": 20000, "xp": 25},
    {"judul": "Tabungan Gadget", "desc": "Nabung minimal Rp50.000 ke Wishlist",
     "kantong": "wishlist", "min": 50000, "xp": 40},
    {"judul": "Langkah Kecil", "desc": "Nabung minimal Rp10.000 ke kantong mana saja",
     "kantong": "semua", "min": 10000, "xp": 20},
    {"judul": "Sultan Hemat", "desc": "Nabung minimal Rp100.000 ke Dana Darurat",
     "kantong": "darurat", "min": 100000, "xp": 60},
    {"judul": "Kejar Impian", "desc": "Nabung minimal Rp75.000 ke Wishlist",
     "kantong": "wishlist", "min": 75000, "xp": 50},
]


class DataPenggunaQuest(DataPenggunaHeal):
    def _atur_awal(self):
        super()._atur_awal()
        self.quest_aktif = random.choice(DAFTAR_QUEST)
        self.quest_selesai = False
        self.quest_diklaim = False
        self.total_quest_selesai = 0

    def _foto_data(self):
        foto = super()._foto_data()
        foto["quest_aktif"] = self.quest_aktif
        foto["quest_selesai"] = self.quest_selesai
        foto["quest_diklaim"] = self.quest_diklaim
        foto["total_quest_selesai"] = self.total_quest_selesai
        return foto

    def muat(self):
        super().muat()
        try:
            with open(self.file_data, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data.get("quest_aktif"), dict):
                self.quest_aktif = data["quest_aktif"]
            self.quest_selesai = bool(data.get("quest_selesai", False))
            self.quest_diklaim = bool(data.get("quest_diklaim", False))
            self.total_quest_selesai = int(data.get("total_quest_selesai", 0))
        except (OSError, ValueError, TypeError):
            pass

    def menabung(self, teks, kantong):
        nominal_cek = self._baca_nominal(teks)
        berhasil = super().menabung(teks, kantong)
        if not berhasil or nominal_cek is None:
            return False

        # Cek apakah transaksi memenuhi syarat Daily Quest aktif
        q = self.quest_aktif
        cocok_kantong = (q["kantong"] == "semua") or (q["kantong"] == kantong)
        if not self.quest_selesai and cocok_kantong and nominal_cek >= q["min"]:
            self.quest_selesai = True
            self._kabari(f"QUEST SELESAI: {q['judul']}! Klaim hadiah di menu Quest!",
                         "levelup", "QUEST CLEAR!")
            self.simpan()
        return True

    def klaim_quest(self):
        if self._cek_terkunci() or not self.quest_selesai or self.quest_diklaim:
            return False
        level_lama = self.level
        hadiah = self.quest_aktif["xp"]
        selisih = self._ubah_xp(hadiah)
        self.quest_diklaim = True
        self.total_quest_selesai += 1
        self._catat("SAVE", 0, selisih, "Quest: " + self.quest_aktif["judul"])
        self._kabari(f"Hadiah Quest diklaim! +{selisih} XP!", "levelup", f"+{selisih} XP")
        self._kabari_level(level_lama)
        self.simpan()
        return True

    def quest_baru(self):
        if self._cek_terkunci():
            return False
        pilihan = [q for q in DAFTAR_QUEST if q["judul"] != self.quest_aktif["judul"]]
        self.quest_aktif = random.choice(pilihan or DAFTAR_QUEST)
        self.quest_selesai = False
        self.quest_diklaim = False
        self._kabari("Misi harian baru telah diacak!", "senang", "NEW QUEST!")
        self.simpan()
        return True


class HalamanQuest(Halaman):
    judul = "DAILY QUEST & MISI RPG"

    def buat_isi(self):
        # --- Kartu Misi Aktif (Kiri) ---
        kartu = Kartu(self, 16, 80, 620, 544, W["kuning"])
        buat_label(kartu, 24, 18, "★ TANTANGAN HARIAN AKTIF ★", 16, True, W["plum"], True)
        self.lbl_judul_q = buat_label(kartu, 24, 56, ukuran=24, tebal=True,
                                      warna=W["magenta"], pixel=True, lebar=570)
        self.lbl_desc_q = buat_label(kartu, 24, 102, ukuran=16, lebar=570)
        self.lbl_hadiah_q = buat_label(kartu, 24, 150, ukuran=16, tebal=True,
                                       warna=W["plum"], lebar=570)
        self.lbl_status_q = buat_label(kartu, 24, 195, ukuran=15, tebal=True, lebar=570)

        self.btn_klaim = buat_tombol(kartu, 24, 245, 280, 46, "KLAIM HADIAH XP",
                                     self.aksi_klaim, W["magenta"], W["putih"], 15)
        self.btn_acak = buat_tombol(kartu, 318, 245, 278, 46, "ACAK MISI BARU ↻",
                                    self.aksi_baru, W["biru"], W["gelap"], 15)
        self.dikunci += [self.btn_klaim, self.btn_acak]

        # Kotak petunjuk & statistik quest
        info = tk.Frame(kartu, bg=W["putih"], highlightthickness=2,
                        highlightbackground=W["gelap"])
        info.place(x=24, y=320, width=572, height=196)
        buat_label(info, 16, 14, "CARA KERJA DAILY QUEST", 14, True, W["plum"], True)
        aturan = [
            "1. Baca syarat kantong dan minimal nominal pada misi aktif.",
            "2. Lakukan transaksi SAVE di Dashboard atau halaman Transaksi.",
            "3. Jika syarat terpenuhi, misi otomatis selesai (QUEST CLEAR!).",
            "4. Kembali ke halaman ini untuk klaim bonus XP & acak misi baru."
        ]
        for i, teks in enumerate(aturan):
            buat_label(info, 16, 44 + i * 26, teks, 13, lebar=540)
        self.lbl_total_q = buat_label(info, 16, 156, ukuran=14, tebal=True,
                                      warna=W["magenta"], lebar=540)

        # --- Kartu Maskot & Status Petualang (Kanan) ---
        kanan = Kartu(self, 650, 80, 350, 544, W["biru"])
        self.balon = tk.Label(kanan, font=huruf(14, True), bg=W["putih"],
                              fg=W["gelap"], wraplength=290, justify="center")
        self.balon.place(x=20, y=20, width=310, height=90)
        kanan.create_polygon(160, 108, 190, 108, 175, 124, fill=W["putih"], outline="")

        self.maskot = Maskot(kanan, 55, 132, 240, 290, 5, W["biru"])
        self.lbl_lvl_q = tk.Label(kanan, font=huruf(15, True, True),
                                  bg=W["plum"], fg=W["putih"])
        self.lbl_lvl_q.place(x=20, y=440, width=310, height=36)
        self.lbl_streak_q = buat_label(kanan, 20, 492, ukuran=13, tebal=True,
                                       warna=W["gelap"], lebar=310, rata="center")

    def aksi_klaim(self):
        self.data.antrean.clear()
        self.data.klaim_quest()
        self.app.perbarui_tampilan(segera=True)

    def aksi_baru(self):
        self.data.antrean.clear()
        self.data.quest_baru()
        self.app.perbarui_tampilan(segera=True)

    def perbarui(self):
        super().perbarui()
        d = self.data
        q = d.quest_aktif
        self.lbl_judul_q.config(text=q["judul"].upper())
        self.lbl_desc_q.config(text="Misi: " + q["desc"])
        self.lbl_hadiah_q.config(text=f"Hadiah: +{q['xp']} XP")
        self.lbl_total_q.config(text=f"Total Quest Diselesaikan: {d.total_quest_selesai} Misi")
        self.lbl_lvl_q.config(text=f"LV {d.level} · {d.xp} XP")
        streak = getattr(d, "streak_wishlist", 0)
        self.lbl_streak_q.config(text=f"Streak Heal Wishlist: {streak}/5")

        if d.terkunci:
            self.lbl_status_q.config(text="Status: DOMPET TERKUNCI", fg=W["abu"])
            self.btn_klaim.config(state="disabled")
        elif d.quest_diklaim:
            self.lbl_status_q.config(text="Status: SUDAH DIKLAIM ✔ (Silakan acak misi baru)",
                                     fg=W["biru_tua"])
            self.btn_klaim.config(state="disabled")
        elif d.quest_selesai:
            self.lbl_status_q.config(text="Status: SELESAI! Siap diklaim ★", fg=W["magenta"])
            self.btn_klaim.config(state="normal")
        else:
            self.lbl_status_q.config(text="Status: SEDANG BERJALAN...", fg=W["gelap"])
            self.btn_klaim.config(state="disabled")

    def tampil_suasana(self, pesan, suasana, melayang):
        self.balon.config(text=pesan)
        self.maskot.atur_suasana(suasana, melayang)


class SaveQuestAppQuest(SaveQuestAppHeal):
    def __init__(self, root, data=None):
        super().__init__(root, data or DataPenggunaQuest())

        # Daftarkan halaman baru ke container halaman
        wadah = self.halaman["home"].master
        hal_quest = HalamanQuest(wadah, self)
        hal_quest.place(x=0, y=0, relwidth=1, relheight=1)
        self.halaman["quest"] = hal_quest

        # Tambahkan tombol menu baru di sidebar tepat di bawah WISHLIST
        sidebar = self.tombol_menu["home"].master
        self.tombol_menu["quest"] = buat_tombol(
            sidebar, 12, 74 + 3 * 52, 136, 42, "⚔ QUEST",
            lambda: self.buka("quest"), ukuran=14
        )
        # Geser sedikit label mini LEVEL/XP di sidebar agar tidak menabrak tombol QUEST
        self.lbl_mini.place(x=12, y=292, width=136, height=70)

        self.buka(self.aktif)
        self.perbarui_tampilan()

# =====================================================================
# TAMBAHAN: GABUNGAN BUDGET MAKAN & ATK + SEMUA FITUR (RAPI & ANTI-TUMPUK)
# =====================================================================
class DataPenggunaBudget(DataPenggunaQuest):
    def _atur_awal(self):
        super()._atur_awal()
        self._makan = 0
        self._atk = 0

    @property
    def makan(self):
        return self._makan

    @property
    def atk(self):
        return self._atk

    @property
    def total_harian(self):
        # Total khusus Dompet Harian (terpisah dari Total Tabungan!)
        return self._makan + self._atk

    # Catatan: property `total` TIDAK di-override, sehingga tetap murni (Darurat + Wishlist)

    def _foto_data(self):
        foto = super()._foto_data()
        foto["makan"] = self._makan
        foto["atk"] = self._atk
        return foto

    def muat(self):
        super().muat()
        try:
            with open(self.file_data, "r", encoding="utf-8") as f:
                data = json.load(f)
            self._makan = max(0, int(data.get("makan", 0)))
            self._atk = max(0, int(data.get("atk", 0)))
        except (OSError, ValueError, TypeError):
            self._makan, self._atk = 0, 0

    def undo(self):
        data_sebelum = self.undo_stack._isi[-1] if not self.undo_stack.is_empty() else None
        berhasil = super().undo()
        if berhasil and data_sebelum is not None:
            self._makan = data_sebelum.get("makan", 0)
            self._atk = data_sebelum.get("atk", 0)
            self.simpan()
        return berhasil

    def menabung(self, teks, kantong):
        if kantong in ("makan", "atk"):
            if self._cek_terkunci():
                return False
            nominal = self._baca_nominal(teks)
            if nominal is None:
                return False
            self.undo_stack.push(self._foto_data())
            level_lama = self.level
            if kantong == "makan":
                self._makan += nominal
                nama = "Dompet Makan"
            else:
                self._atk += nominal
                nama = "Dompet ATK"
            hadiah = min(100, 10 + nominal // 10000)
            self._catat("SAVE", nominal, self._ubah_xp(hadiah), "Isi " + nama)
            self._kabari(f"{format_rupiah(nominal)} masuk {nama}.", "senang", f"+{hadiah} XP")
            self._kabari_level(level_lama)
            self.simpan()
            return True
        return super().menabung(teks, kantong)

    def pakai_budget(self, teks, kantong):
        """Pakai Dompet Makan / ATK: terpisah dari tabungan & tanpa mengurangi HP."""
        if self._cek_terkunci():
            return False
        nominal = self._baca_nominal(teks)
        if nominal is None:
            return False

        saldo_kantong = self._makan if kantong == "makan" else self._atk
        nama = "Dompet Makan" if kantong == "makan" else "Dompet ATK"
        if nominal > saldo_kantong:
            self._kabari(f"Saldo {nama} kurang! Tersedia {format_rupiah(saldo_kantong)}", "kaget")
            return False

        self.undo_stack.push(self._foto_data())
        if kantong == "makan":
            self._makan -= nominal
        else:
            self._atk -= nominal

        self._catat("EMERGENCY", nominal, 0, "Pakai " + nama)
        self._kabari(f"{nama} terpakai {format_rupiah(nominal)} (HP aman!).", "normal")
        self.simpan()
        return True


class HalamanHomeBudget(HalamanHome):
    def buat_isi(self):
        super().buat_isi()
        # Buat kartu terpisah khusus DOMPET HARIAN di antara Dompet Tabungan dan Wishlist
        dompet = self.lbl_kantong.master
        dompet.place(x=306, y=174, width=336, height=196)
        # Rapatkan isi kartu Dompet Tabungan agar tetap lega
        self.lbl_total.place(x=18, y=32, width=304)
        for lbl in [w for w in dompet.winfo_children() if isinstance(w, tk.Label)]:
            if "Dana darurat" in lbl.cget("text"):
                lbl.place(x=18, y=76)
            elif "Progress" in lbl.cget("text"):
                lbl.place(x=18, y=102)
            elif "Tabungan wishlist" in lbl.cget("text"):
                lbl.place(x=18, y=162)
        self.lbl_darurat.place(x=160, y=76, width=156)
        self.bar_darurat.place(x=18, y=122, width=298, height=14)
        self.lbl_progres.place(x=18, y=140, width=298)
        self.lbl_kantong.place(x=170, y=162, width=146)

        # Kartu baru: DOMPET HARIAN (terpisah total dari tabungan!)
        harian = Kartu(self, 306, 378, 336, 76, W["biru"])
        buat_label(harian, 16, 8, "DOMPET HARIAN (NON-TABUNGAN)", 11, True, W["plum"], True)
        self.lbl_makan_pisah = buat_label(harian, 16, 30, ukuran=13, tebal=True, lebar=150)
        self.lbl_atk_pisah = buat_label(harian, 172, 30, ukuran=13, tebal=True, lebar=150)
        self.lbl_total_harian = buat_label(harian, 16, 52, ukuran=11, warna=W["abu"], lebar=304)

        # Geser kartu GADGET IMPIAN sedikit ke bawah agar pas
        ingin = self.lbl_gadget.master
        ingin.place(x=306, y=462, width=336, height=162)
        self.lbl_gadget.place(x=18, y=30, width=298)
        self.lbl_harga.place(x=18, y=54, width=298)
        self.bar_wishlist.place(x=18, y=78, width=298, height=14)
        self.lbl_wishlist.place(x=18, y=96, width=298)
        btn_wl = [w for w in ingin.winfo_children() if isinstance(w, tk.Button)]
        if btn_wl:
            btn_wl[0].place(x=18, y=122, width=298, height=28)

        # Rapikan radio button 2 baris di kartu Transaksi Dashboard
        kartu_tx = self.input.master
        self.input.place(x=18, y=56, width=308, height=34)
        rb_lama = [w for w in kartu_tx.winfo_children() if isinstance(w, tk.Radiobutton)]
        if len(rb_lama) >= 2:
            rb_lama[0].place(x=14, y=94)
            rb_lama[1].place(x=155, y=94)
        for geser, teks, nilai in [(14, "Dompet Makan", "makan"), (155, "Dompet ATK", "atk")]:
            rb = tk.Radiobutton(
                kartu_tx, text=teks, value=nilai, variable=self.app.kantong,
                font=huruf(12, True), bg=warna_latar(kartu_tx),
                activebackground=warna_latar(kartu_tx)
            )
            rb.place(x=geser, y=118)
            self.dikunci.append(rb)
        tombol_tx = [w for w in kartu_tx.winfo_children() if isinstance(w, tk.Button)]
        if len(tombol_tx) >= 2:
            tombol_tx[0].place(x=18, y=148, width=148, height=36)
            tombol_tx[1].place(x=178, y=148, width=148, height=36)

    def perbarui(self):
        super().perbarui()
        self.lbl_makan_pisah.config(text=f"🍱 Makan: {format_rupiah(self.data.makan)}")
        self.lbl_atk_pisah.config(text=f"✏️ ATK: {format_rupiah(self.data.atk)}")
        self.lbl_total_harian.config(
            text=f"Total Dompet Harian: {format_rupiah(self.data.total_harian)}"
        )

class HalamanTransaksiBudget(HalamanTransaksiTransfer):
    def buat_isi(self):
        super().buat_isi()
        simpan_kartu = self.in_tabung.master
        keluar_kartu = self.in_keluar.master

        # 1. Rapikan kartu Menabung (Kiri Atas) agar 4 pilihan kantong muat rapi
        simpan_kartu.place(x=16, y=74, width=485, height=186)
        self.in_tabung.place(x=18, y=34, width=449, height=34)
        rb_lama = [w for w in simpan_kartu.winfo_children() if isinstance(w, tk.Radiobutton)]
        if len(rb_lama) >= 2:
            rb_lama[0].place(x=14, y=74)
            rb_lama[1].place(x=155, y=74)
        for geser, teks, nilai in [(14, "Dompet Makan", "makan"), (155, "Dompet ATK", "atk")]:
            rb = tk.Radiobutton(
                simpan_kartu, text=teks, value=nilai, variable=self.app.kantong,
                font=huruf(12, True), bg=warna_latar(simpan_kartu),
                activebackground=warna_latar(simpan_kartu)
            )
            rb.place(x=geser, y=98)
            self.dikunci.append(rb)
        btn_save = [w for w in simpan_kartu.winfo_children() if isinstance(w, tk.Button)]
        if btn_save:
            btn_save[0].place(x=18, y=132, width=449, height=40)

        # 2. Rapikan kartu Pengeluaran (Kanan Atas) agar 4 tombol sejajar rapi
        keluar_kartu.place(x=515, y=74, width=485, height=186)
        self.in_keluar.place(x=18, y=34, width=449, height=34)

        for lbl in [w for w in keluar_kartu.winfo_children() if isinstance(w, tk.Label)][1:]:
            lbl.place_forget()

        btn_keluar = [w for w in keluar_kartu.winfo_children() if isinstance(w, tk.Button)]
        if len(btn_keluar) >= 2:
            btn_keluar[0].place(x=18, y=78, width=218, height=40)    # SPEND -
            btn_keluar[1].place(x=249, y=78, width=218, height=40)   # EMERGENCY

        b_makan = buat_tombol(keluar_kartu, 18, 128, 218, 40, "PAKAI MAKAN (AMAN HP)",
                              lambda: self.aksi_budget("makan"), W["biru"], W["gelap"], 11)
        b_atk = buat_tombol(keluar_kartu, 249, 128, 218, 40, "PAKAI ATK (AMAN HP)",
                            lambda: self.aksi_budget("atk"), W["biru"], W["gelap"], 11)
        self.dikunci += [b_makan, b_atk]

    def aksi_budget(self, kantong):
        self.data.antrean.clear()
        if self.data.pakai_budget(self.in_keluar.get(), kantong):
            self.in_keluar.delete(0, "end")
        self.halaman_ke = 0
        self.app.perbarui_tampilan(segera=True)


class SaveQuestAppBudget(SaveQuestAppQuest):
    def __init__(self, root, data=None):
        super().__init__(root, data or DataPenggunaBudget())
        wadah = self.halaman["home"].master
        for nama, cls in [("home", HalamanHomeBudget), ("transaksi", HalamanTransaksiBudget)]:
            self.halaman[nama].destroy()
            self.halaman[nama] = cls(wadah, self)
            self.halaman[nama].place(x=0, y=0, relwidth=1, relheight=1)
        self.buka(self.aktif)
        self.perbarui_tampilan()

def main():
    root = tk.Tk()
    SaveQuestAppBudget(root)
    root.mainloop()


if __name__ == "__main__":
    main()