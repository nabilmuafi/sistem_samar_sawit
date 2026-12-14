"""Mesin logika samar (Mamdani) untuk status panen kelapa sawit.

Masukan : waktu sejak panen (hari), warna buah (% merah), jumlah brondolan (butir)
Keluaran: skor kesiapan panen 0-100 dan status (Belum Panen / Siap Panen)
"""
import numpy as np

# ---------- fungsi keanggotaan (sesuai Bab 4 laporan) ----------
def trap(x, a, b, c, d):
    x = np.asarray(x, dtype=float)
    left = np.where(b > a, (x - a) / max(b - a, 1e-12), 1.0)
    right = np.where(d > c, (d - x) / max(d - c, 1e-12), 1.0)
    return np.clip(np.minimum(np.minimum(left, right), 1.0), 0.0, 1.0)

def tri(x, a, b, c):
    return trap(x, a, b, b, c)

# nilai masukan dan keluaran -> derajat keanggotaan
MASUKAN = {
    'waktu': {
        'Singkat': lambda x: trap(x, 0, 0, 7, 12),
        'Sedang':  lambda x: tri(x, 8, 15, 22),
        'Lama':    lambda x: trap(x, 18, 25, 30, 30),
    },
    'warna': {
        'Hitam':     lambda x: trap(x, 0, 0, 30, 50),
        'Kemerahan': lambda x: tri(x, 30, 50, 70),
        'Merah':     lambda x: trap(x, 50, 70, 100, 100),
    },
    'brondolan': {
        'Sedikit': lambda x: trap(x, 0, 0, 3, 7),
        'Sedang':  lambda x: tri(x, 4, 9, 14),
        'Banyak':  lambda x: trap(x, 10, 15, 20, 20),
    },
}
KELUARAN = {
    'Belum Panen': lambda z: trap(z, 0, 0, 40, 60),
    'Siap Panen':  lambda z: trap(z, 40, 60, 100, 100),
}

# ---------- 27 aturan (urutan R1..R27 sama dengan laporan) ----------
def _keluaran(w, c, b):
    if c == 'Hitam':
        return 'Belum Panen'
    if c == 'Kemerahan':
        return 'Siap Panen' if (w != 'Singkat' and b != 'Sedikit') else 'Belum Panen'
    return 'Belum Panen' if (w == 'Singkat' and b == 'Sedikit') else 'Siap Panen'

ATURAN = []
_n = 1
for c in ['Hitam', 'Kemerahan', 'Merah']:
    for w in ['Singkat', 'Sedang', 'Lama']:
        for b in ['Sedikit', 'Sedang', 'Banyak']:
            ATURAN.append({'id': f'R{_n}', 'waktu': w, 'warna': c, 'brondolan': b,
                           'keluaran': _keluaran(w, c, b)})
            _n += 1

AMBANG_SIAP = 50  # skor >= 50 dinyatakan Siap Panen

def periksa(waktu, warna, brondolan, z_step=0.01):
    """Jalankan inferensi Mamdani. Mengembalikan dict hasil."""
    # 1. fuzzifikasi
    mu = {
        'waktu': {k: float(f(waktu)) for k, f in MASUKAN['waktu'].items()},
        'warna': {k: float(f(warna)) for k, f in MASUKAN['warna'].items()},
        'brondolan': {k: float(f(brondolan)) for k, f in MASUKAN['brondolan'].items()},
    }
    # 2. evaluasi aturan (MIN) dan 3. agregasi (MAX) per keluaran
    z = np.arange(0, 100 + z_step, z_step)
    agregat = {k: np.zeros_like(z) for k in KELUARAN}
    terpicu = []
    for r in ATURAN:
        alpha = min(mu['waktu'][r['waktu']], mu['warna'][r['warna']], mu['brondolan'][r['brondolan']])
        if alpha <= 0:
            continue
        terpicu.append({**r, 'alpha': alpha})
        potong = np.minimum(alpha, KELUARAN[r['keluaran']](z))
        agregat[r['keluaran']] = np.maximum(agregat[r['keluaran']], potong)
    total = np.maximum(agregat['Belum Panen'], agregat['Siap Panen'])
    # 4. defuzzifikasi centroid
    luas = total.sum()
    skor = float((z * total).sum() / luas) if luas > 0 else None
    status = None
    if skor is not None:
        status = 'Siap Panen' if skor >= AMBANG_SIAP else 'Belum Panen'
    return {
        'skor': skor,
        'status': status,
        'fuzzifikasi': mu,
        'aturan_terpicu': terpicu,
        'z': z,
        'mu_total': total,
        'mu_belum': agregat['Belum Panen'],
        'mu_siap': agregat['Siap Panen'],
    }

if __name__ == '__main__':
    # kasus uji K1 di laporan: waktu 14 hari, merah 60%, brondolan 6 butir -> 55,65 Siap Panen
    h = periksa(14, 60, 6)
    print(f"skor={h['skor']:.2f} status={h['status']}")
    for r in h['aturan_terpicu']:
        print(r['id'], round(r['alpha'], 3), r['keluaran'])
