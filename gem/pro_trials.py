# -*- coding: utf-8 -*-
"""
Alat Aktivasi Stack Free Trial Google AI Pro
--------------------------------------------------
1. Memindai semua SKU free trial Google AI Pro yang diketahui
2. Hanya mempertahankan paket trial asli "hari ini Rp 0 / US$0.00"
3. Mengurutkan berdasarkan durasi trial (terpendek di depan, terpanjang di belakang)
4. Memasukkan semuanya sekaligus ke satu kasir Play; klik Langganan untuk mengaktifkan semua

Pemakaian:
    python pro_trials.py                     # Pindai + buka kasir
    python pro_trials.py --scan              # Hanya pindai, jangan buka kasir
    python pro_trials.py --serial 127.0.0.1:16384 --scan
    python pro_trials.py --list-devices      # Daftar perangkat online
"""

import argparse
import importlib
import os
import re
import subprocess
import sys
import zipfile


# ---------------------------------------------------------------------------
# Daftar kandidat SKU
# ---------------------------------------------------------------------------
CANDIDATE_SKUS = [
    "g1.2tb.ai.18months_eft",
    "g1.2tb.ai.15months_eft",
    "g1.2tb.ai.12months_eft",
    "g1.2tb.ai.9months_eft",
    "g1.2tb.ai.6months_eft",
    "g1.2tb.ai.4months_eft",
    "g1.2tb.ai.3months_eft",
    "g1.2tb.ai.2months_eft",
    "g1.2tb.ai.1month_eft",
    "g1.2tb.ai.subs_variant",
    "g1.5tb.ai.12months_eft",
    "g1.5tb.ai.6months_eft",
    "g1.30tb.ai.12months_eft",
    "g1.play.2tb.ai",
    "g1.play.2tb.ai.student",
    "g1.play.ai",
    "g1.ai.2tb.12months_eft",
    "g1.ai.5tb.12months_eft",
    "g1.gemini.2tb.12months_eft",
]


# ---------------------------------------------------------------------------
# Konversi periode -> bulan
# ---------------------------------------------------------------------------
_PERIOD_RE = re.compile(r"P(?:(\d+)Y)?(?:(\d+)M)?(?:(\d+)W)?(?:(\d+)D)?")


def configure_console():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def period_to_months(period):
    if not period:
        return 0.0
    m = _PERIOD_RE.fullmatch(str(period).strip())
    if not m:
        return 0.0
    years = int(m.group(1) or 0)
    months = int(m.group(2) or 0)
    weeks = int(m.group(3) or 0)
    days = int(m.group(4) or 0)
    return years * 12 + months + weeks * 7 / 30.0 + days / 30.0


def months_label(months):
    if months <= 0:
        return "?"
    if abs(months - round(months)) < 0.01:
        n = int(round(months))
        if n % 12 == 0 and n >= 12:
            return "%d bulan (%d tahun)" % (n, n // 12)
        return "%d bulan" % n
    return "%.1f bulan" % months


# ---------------------------------------------------------------------------
# Perangkat ADB
# ---------------------------------------------------------------------------
def adb_path():
    candidates = [
        os.environ.get("ADB_PATH", ""),
        r"C:\Program Files\Netease\MuMuPlayer\nx_main\adb.exe",
        r"C:\Program Files\Netease\MuMuPlayer\nx_device\12.0\shell\adb.exe",
        r"C:\Program Files\Netease\MuMuPlayer\nx_device\15.0\shell\adb.exe",
        r"C:\Program Files\Netease\MuMuPlayer-12.0\shell\adb.exe",
        r"C:\Program Files\Netease\MuMuPlayerGlobal-12.0\shell\adb.exe",
        r"C:\Users\%s\AppData\Local\Android\Sdk\platform-tools\adb.exe" % os.environ.get("USERNAME", ""),
        "adb.exe",
        "adb",
    ]
    for p in candidates:
        if not p:
            continue
        if p not in ("adb", "adb.exe") and not os.path.exists(p):
            continue
        try:
            subprocess.run([p, "version"], capture_output=True, timeout=8, check=True)
            return p
        except Exception:
            continue
    return "adb"


def list_devices():
    """Mengembalikan daftar perangkat yang sedang online."""
    adb = adb_path()
    try:
        for port in ("16384", "16416", "16448", "7555", "62001", "21503"):
            subprocess.run([adb, "connect", "127.0.0.1:%s" % port],
                           capture_output=True, timeout=8)
    except Exception:
        pass
    try:
        out = subprocess.run([adb, "devices"], capture_output=True, text=True,
                             timeout=15, encoding="utf-8", errors="replace").stdout
    except Exception:
        return []
    devices = []
    for line in out.splitlines()[1:]:
        line = line.strip()
        if not line or "\t" not in line:
            continue
        serial, state = line.split("\t", 1)
        if state.strip() == "device":
            devices.append(serial.strip())
    return devices


def choose_serial(explicit):
    """Memilih perangkat secara otomatis (prioritaskan 127.0.0.1:* bila tersedia)."""
    devices = list_devices()
    if explicit:
        if explicit not in devices:
            print("[!] Perangkat %s tidak online, yang online: %s" % (explicit, devices or "(tidak ada)"))
            adb = adb_path()
            subprocess.run([adb, "connect", explicit], capture_output=True, timeout=10)
            devices = list_devices()
            if explicit not in devices:
                return None, devices
        return explicit, devices
    if not devices:
        return None, devices
    tcp_devices = [d for d in devices if d.startswith("127.0.0.1:")]
    chosen = tcp_devices[0] if tcp_devices else devices[0]
    if len(devices) > 1:
        print("[!] Terdeteksi %d endpoint (%s), otomatis memakai: %s" % (len(devices), ", ".join(devices), chosen))
    return chosen, devices


# ---------------------------------------------------------------------------
# Memuat bridge library (dan memaksa serial perangkat terpilih)
# ---------------------------------------------------------------------------
HERE = os.path.dirname(os.path.abspath(__file__))
LIB_DIRS = [os.path.join(HERE, "_plan_a_lib"), HERE]


def ensure_frida_installed():
    """Pastikan frida 16.x terpasang; pasang otomatis lewat pip bila belum ada atau versi beda."""
    def current_frida():
        try:
            import frida
            importlib.reload(frida)
            return getattr(frida, "__version__", "")
        except Exception:
            return ""

    version = current_frida()
    if version and version.split(".")[0] == "16":
        print("[OK] frida %s siap" % version)
        return True

    if version:
        print("[!] frida %s terpasang, tapi butuh versi 16.x; menyelaraskan otomatis..." % version)
    else:
        print("[!] frida belum terpasang; memasang frida>=16,<17 otomatis...")

    mirrors = [
        ([], "PyPI default"),
        (["-i", "https://pypi.tuna.tsinghua.edu.cn/simple"], "mirror Tsinghua"),
        (["-i", "https://mirrors.aliyun.com/pypi/simple/"], "mirror Aliyun"),
    ]
    for extra, label in mirrors:
        print("    pip install frida>=16,<17 (%s)..." % label, flush=True)
        proc = subprocess.run(
            [sys.executable, "-m", "pip", "install", "--disable-pip-version-check"] + extra + ["frida>=16,<17"],
            timeout=1800,
        )
        if proc.returncode == 0:
            importlib.invalidate_caches()
            version = current_frida()
            if version and version.split(".")[0] == "16":
                print("[OK] frida %s berhasil dipasang" % version)
                return True

    print("[X] Gagal memasang frida>=16,<17 otomatis. Jalankan manual: pip install \"frida>=16,<17\"")
    return False


def check_local_prerequisites():
    """Cek Python, frida 16.x, modul Billing, dan adb sebelum menyentuh emulator."""
    print("=== Pemeriksaan Syarat Lingkungan ===")
    if sys.version_info < (3, 9):
        print("[X] Python %d.%d terlalu lama (butuh 3.9+)" % sys.version_info[:2])
        return False
    print("[OK] Python %d.%d.%d" % sys.version_info[:3])

    if not ensure_frida_installed():
        return False

    module_apk = os.path.join(HERE, "_plan_a_lib", "modules", "module_910.apk")
    if not os.path.isfile(module_apk):
        print("[X] Modul Billing tidak ditemukan: %s" % module_apk)
        return False
    try:
        with zipfile.ZipFile(module_apk) as zf:
            bad = zf.testzip()
        if bad:
            print("[X] File di dalam module_910.apk rusak: %s" % bad)
            return False
    except Exception as exc:
        print("[X] Gagal membaca module_910.apk: %s" % exc)
        return False
    print("[OK] module_910.apk utuh")

    adb = adb_path()
    try:
        subprocess.run([adb, "version"], capture_output=True, timeout=8, check=True)
    except Exception:
        print("[X] adb.exe tidak ditemukan; pasang Android platform-tools atau pastikan MuMu terpasang")
        return False
    print("[OK] adb: %s" % adb)
    return True


def check_device_prerequisites(serial):
    """Cek akses ROOT, Play Store, dan Google One di perangkat terpilih."""
    adb = adb_path()
    def sh_dev(*cmd_args, timeout=20):
        res = subprocess.run([adb, "-s", serial] + list(cmd_args), capture_output=True, timeout=timeout)
        return res.stdout.decode("utf-8", "ignore").strip()

    uid = sh_dev("shell", "id")
    if "uid=0" not in uid:
        try:
            subprocess.run([adb, "-s", serial, "root"], capture_output=True, timeout=15)
        except Exception:
            pass
        uid = sh_dev("shell", "id")
    if "uid=0" not in uid:
        uid = sh_dev("shell", "su -c id")
    if "uid=0" not in uid:
        print("[X] Perangkat %s belum ROOT. Aktifkan ROOT di pengaturan MuMu lalu restart." % serial)
        return False
    print("[OK] ROOT aktif (%s)" % serial)

    pkgs = sh_dev("shell", "pm list packages", timeout=30)
    if "com.android.vending" not in pkgs:
        print("[X] Play Store (com.android.vending) tidak terpasang di emulator.")
        return False
    print("[OK] Play Store terpasang")

    if "com.google.android.apps.subscriptions.red" not in pkgs:
        print("[X] Google One (com.google.android.apps.subscriptions.red) belum terpasang. Pasang dari Play Store dulu.")
        return False
    print("[OK] Google One terpasang\n")
    return True


def load_bridge(serial):
    for p in LIB_DIRS:
        if os.path.isdir(p) and p not in sys.path:
            sys.path.insert(0, p)

    try:
        import multiline_ultra as M
    except Exception as exc:
        print("[X] Gagal mengimpor library billing bridge: %s" % exc)
        print("    Pastikan folder _plan_a_lib berada sejajar dengan skrip ini.")
        raise SystemExit(1)

    try:
        import plan_a_device as device
    except Exception as exc:
        print("[X] Gagal mengimpor modul perangkat: %s" % exc)
        raise SystemExit(1)

    device.SERIAL = serial
    device.pick_device = lambda: None
    return M


# ---------------------------------------------------------------------------
# Pemindaian SKU
# ---------------------------------------------------------------------------
def scan_trials(bridge, candidates):
    print("[1/3] Memeriksa %d kandidat SKU ..." % len(candidates))
    try:
        offers = bridge.query(candidates)
    except Exception as exc:
        print("      [X] Kueri gagal: %s" % exc)
        print("          Penyebab umum: jaringan putus, Play Store belum siap, frida lepas")
        return None
    print("      Diterima %d offer" % len(offers))

    trials = []
    seen = set()
    for row in offers:
        prod = row.get("product")
        token = row.get("token")
        if not prod or not token or prod in seen:
            continue
        phases = row.get("phases")
        if not isinstance(phases, list) or not phases:
            continue
        head = phases[0]
        try:
            micros = int(head.get("micros") or -1)
        except (TypeError, ValueError):
            continue
        if micros != 0:
            continue
        period = head.get("period")
        months = period_to_months(period)
        if months <= 0:
            continue
        seen.add(prod)
        trials.append({
            "product": prod,
            "offerId": row.get("id") or "(base)",
            "token": token,
            "period": period,
            "months": months,
        })

    trials.sort(key=lambda x: x["months"])
    return trials


def print_trials(trials):
    if not trials:
        print("      [X] Tidak ada free trial yang tersedia")
        return
    print("\n[2/3] Free trial yang tersedia (diurutkan berdasarkan durasi, terpanjang di akhir):")
    print("      %-3s %-32s %-16s %s" % ("#", "SKU", "Offer", "Durasi"))
    print("      " + "-" * 70)
    for i, t in enumerate(trials, 1):
        print("      %-3d %-32s %-16s %s"
              % (i, t["product"], t["offerId"], months_label(t["months"])))
    print("      " + "-" * 70)
    span = trials[-1]["months"]
    print("      Total %d paket, terpanjang %s, terpendek %s"
          % (len(trials), months_label(span), months_label(trials[0]["months"])))
    print("      Masa aktif bertahan sekitar %s (mengikuti yang terpanjang, bukan dijumlahkan)" % months_label(span))


# ---------------------------------------------------------------------------
# Membuka kasir Play
# ---------------------------------------------------------------------------
def launch_stack(bridge, trials):
    if not trials:
        print("[X] Tidak ada trial yang bisa diaktifkan")
        return False
    items = [{"product": t["product"], "offerToken": t["token"], "keep": False}
             for t in trials]
    msg = {
        "action": "launch",
        "stage": "stack-trials",
        "oldToken": "",
        "items": items,
        "expectedProducts": [t["product"] for t in trials],
    }
    print("\n[3/3] Membuka kasir Play untuk %d trial sekaligus ..." % len(items))
    try:
        bridge.launch(msg)
    except Exception as exc:
        print("      [X] Gagal membuka kasir: %s" % exc)
        print("          Penyebab umum: jaringan putus, pesanan sebelumnya masih diproses, cache Play bermasalah")
        return False
    print("      [OK] Kasir Play berhasil dibuka")
    return True


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def main():
    configure_console()
    ap = argparse.ArgumentParser(description="Aktivasi stack free trial Google AI Pro")
    ap.add_argument("--serial", default=None, help="serial perangkat adb, mis. 127.0.0.1:16384")
    ap.add_argument("--scan", action="store_true", help="hanya pindai, tidak membuka kasir")
    ap.add_argument("--check", action="store_true", help="hanya cek & pasang syarat lingkungan tanpa memindai SKU")
    ap.add_argument("--list-devices", action="store_true", help="tampilkan daftar perangkat online")
    ap.add_argument("--skus", default=None, help="daftar SKU kustom, pisahkan dengan koma")
    ap.add_argument("--keep-network", action="store_true",
                    default=os.environ.get("PLAN_A_KEEP_NETWORK", "") == "1",
                    help="jangan matikan proxy/Clash di emulator")
    args = ap.parse_args()

    if args.list_devices:
        devs = list_devices()
        if devs:
            print("Perangkat online:")
            for d in devs:
                print("  " + d)
        else:
            print("Tidak ada perangkat online")
        return 0

    if not check_local_prerequisites():
        return 1

    serial, devices = choose_serial(args.serial)
    if not serial:
        print("[X] Tidak ada perangkat online. Jalankan emulator dulu dan aktifkan ADB debugging.")
        return 1

    if not check_device_prerequisites(serial):
        return 1

    if args.check:
        print("[OK] Semua syarat lingkungan dan perangkat siap.")
        return 0

    print("Perangkat: %s\n" % serial)

    candidates = CANDIDATE_SKUS
    if args.skus:
        candidates = [s.strip() for s in args.skus.split(",") if s.strip()]

    M = load_bridge(serial)
    try:
        with M.FridaBridge(keep_network=args.keep_network) as bridge:
            trials = scan_trials(bridge, candidates)
            if trials is None:
                return 1
            print_trials(trials)
            if args.scan:
                print("\n(Mode --scan, kasir tidak dibuka)")
                return 0
            if not trials:
                return 1
            ok = launch_stack(bridge, trials)
            if ok:
                print("""
---------------------------------------------------------------
Periksa di layar kasir emulator:

  * Judul "Google AI Pro (5 TB) + N lainnya"
  * Tagihan hari ini harus Rp 0 / US$0.00
  * Tulisan "dan N lainnya" artinya tampilan dilipat, bukan terlewat

Jika sudah benar:
  1. Ketuk [Langganan / Subscribe]
  2. Muncul halaman konfirmasi akhir (durasi tiap paket + "Batalkan sebelum XX")
  3. Ketuk [Langganan / Subscribe] sekali lagi
  4. Tunggu "Sedang memproses" selesai — JANGAN putus internet selama ~15 detik ini

[!] Putus internet saat proses konfirmasi 15 detik akan membatalkan pesanan dan harus ulang dari awal.
---------------------------------------------------------------""")
            return 0 if ok else 1
    except Exception as exc:
        print("\n[X] Terjadi error: %s" % exc)
        print("    Jika masalah koneksi frida, buka ulang Google One di emulator lalu coba lagi.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
