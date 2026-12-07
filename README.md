# Analisis Jaringan Sosial (SNA): Peta Kolaborasi YouTuber Gaming Indonesia

Dashboard interaktif Streamlit untuk memetakan kolaborasi dan sirkel pertemanan 50 YouTuber Gaming Indonesia (`YTCONNECT.xlsx`) menggunakan analisis graf NetworkX, algoritma komunitas Louvain berbobot vs Girvan-Newman, lima metrik sentralitas, simulasi rute kenalan tercepat Dijkstra, pembuktian *Small-World Network*, dan uji ketahanan ekosistem.

## Tim Penulis (Program Studi Sains Data S1 - Universitas Nusa Mandiri)
1. **Kevin Yehezkiel Marcus** (15240004)
2. **Guntur Surawijaya** (15240006)
3. **Dini Fitriyah Herti** (15240007)
4. **Rayhan Konan Ferdion** (15240008)

## Menjalankan Secara Lokal / Cloud
- Main entrypoint: `app.py`
- Dependensi: `requirements.txt`
- Sinkronisasi Google Drive opsional: set secret/env `GDRIVE_FILE_ID` ke link atau ID file `YTCONNECT.xlsx` yang dibagikan publik (*Viewer*).
