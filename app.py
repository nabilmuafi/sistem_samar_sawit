import streamlit as st
import pandas as pd
from sawit_fuzzy import periksa

st.set_page_config(page_title='Deteksi Panen Sawit', page_icon='🌴')
st.title('Deteksi Waktu Panen Kelapa Sawit')
st.caption('Alat bantu pembeli TBS. Keputusan akhir tetap pada pengguna.')

col1, col2, col3 = st.columns(3)
with col1:
    waktu = st.number_input('Waktu sejak panen (hari)', min_value=0.0, max_value=30.0, value=14.0, step=1.0)
with col2:
    warna = st.slider('Warna buah merah (%)', min_value=0, max_value=100, value=60)
with col3:
    brondolan = st.number_input('Jumlah brondolan (butir)', min_value=0.0, max_value=20.0, value=6.0, step=1.0)

if st.button('Periksa', type='primary'):
    h = periksa(waktu, warna, brondolan)
    if h['skor'] is None:
        st.warning('Tidak ada aturan yang terpicu. Rujuk ke pakar atau periksa ulang masukan.')
    else:
        a, b = st.columns(2)
        a.metric('Skor kesiapan panen', f"{h['skor']:.2f} / 100")
        if h['status'] == 'Siap Panen':
            b.success(f"Status: {h['status']}")
        else:
            b.error(f"Status: {h['status']}")

        st.subheader('Derajat keanggotaan masukan')
        rows = []
        for var, label in [('waktu', 'Waktu'), ('warna', 'Warna'), ('brondolan', 'Brondolan')]:
            for himp, mu in h['fuzzifikasi'][var].items():
                rows.append({'Variabel': label, 'Himpunan': himp, 'μ': round(mu, 3)})
        st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)

        st.subheader('Aturan yang terpicu')
        if h['aturan_terpicu']:
            st.dataframe(pd.DataFrame([{
                'Aturan': r['id'],
                'Waktu': r['waktu'], 'Warna': r['warna'], 'Brondolan': r['brondolan'],
                'α (MIN)': round(r['alpha'], 3), 'Keluaran': r['keluaran'],
            } for r in h['aturan_terpicu']]), hide_index=True, use_container_width=True)
        else:
            st.info('Tidak ada aturan yang terpicu.')

        st.subheader('Kurva keluaran gabungan')
        chart = pd.DataFrame({'Belum Panen': h['mu_belum'], 'Siap Panen': h['mu_siap']}, index=h['z'])
        st.line_chart(chart)
        st.caption('Sumbu horizontal: skor 0–100. Centroid kurva gabungan adalah skor di atas.')
