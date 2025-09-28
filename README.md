# 🎓 Sistem Absensi Mahasiswa

Aplikasi absensi berbasis web menggunakan Streamlit dengan fitur pengenalan user, jam real-time, dan pengaturan jam masuk/pulang.

## ✨ Fitur Utama

### 👨‍🎓 Untuk Mahasiswa
- **Login dengan NIM dan Password** - Sistem autentikasi yang aman
- **Dashboard Personal** - Menampilkan informasi mahasiswa (NIM, Nama, Jurusan)
- **Jam Real-time** - Jam dan tanggal yang update secara real-time
- **Absensi Foto** - Mengambil foto untuk absensi dengan status otomatis (Masuk/Pulang)
- **Riwayat Absensi** - Melihat riwayat absensi pribadi
- **Download CSV** - Export riwayat absensi dalam format CSV

### 👨‍💼 Untuk Admin
- **Dashboard Admin** - Statistik lengkap sistem absensi
- **Kelola Data Absensi** - Melihat, preview, dan menghapus data absensi
- **Kelola Mahasiswa** - Menambah dan menghapus data mahasiswa
- **Pengaturan Jam** - Mengatur jam masuk dan jam pulang
- **Export Data** - Download data absensi dalam format CSV

## 🚀 Cara Menjalankan

1. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Setup Database MySQL**
   - Buat database `absensimhs_db`
   - Import file `absensimhs_db.sql` atau biarkan aplikasi membuat tabel otomatis

3. **Konfigurasi Database**
   Edit konfigurasi database di `app.py`:
   ```python
   DB_CONFIG = {
       "host": "localhost",
       "user": "root",          # ganti dengan user MySQL kamu
       "password": "",          # ganti dengan password MySQL kamu
       "database": "absensimhs_db"
   }
   ```

4. **Jalankan Aplikasi**
   ```bash
   streamlit run app.py
   ```

## 👤 Akun Default

### Admin
- **Username:** admin
- **Password:** admin123

### Mahasiswa (Data Contoh)
- **NIM:** 1234567890 | **Password:** mahasiswa123 | **Nama:** Ahmad Rizki | **Jurusan:** Teknik Informatika
- **NIM:** 1234567891 | **Password:** mahasiswa123 | **Nama:** Siti Nurhaliza | **Jurusan:** Sistem Informasi
- **NIM:** 1234567892 | **Password:** mahasiswa123 | **Nama:** Budi Santoso | **Jurusan:** Teknik Komputer

## 🗄️ Struktur Database

### Tabel `mahasiswa`
- `nim` (VARCHAR) - Primary Key
- `nama` (VARCHAR) - Nama lengkap mahasiswa
- `jurusan` (VARCHAR) - Jurusan mahasiswa
- `password` (VARCHAR) - Password untuk login

### Tabel `attendance`
- `id` (VARCHAR) - Primary Key
- `nim` (VARCHAR) - Foreign Key ke tabel mahasiswa
- `nama` (VARCHAR) - Nama mahasiswa
- `jurusan` (VARCHAR) - Jurusan mahasiswa
- `timestamp` (VARCHAR) - Waktu absensi
- `photo_path` (TEXT) - Path foto absensi
- `status` (VARCHAR) - Status absensi (Masuk/Pulang)

### Tabel `jam_settings`
- `id` (INT) - Primary Key, Auto Increment
- `jam_masuk` (TIME) - Jam masuk yang ditetapkan
- `jam_pulang` (TIME) - Jam pulang yang ditetapkan
- `created_at` (TIMESTAMP) - Waktu pembuatan pengaturan

### Tabel `admins`
- `username` (VARCHAR) - Primary Key
- `password` (VARCHAR) - Password admin

## 🔧 Fitur Teknis

- **Real-time Clock** - Jam yang update setiap detik
- **Status Absensi Otomatis** - Sistem menentukan status Masuk/Pulang berdasarkan jam
- **Foto Absensi** - Foto disimpan dengan nama unik berdasarkan timestamp
- **Responsive Design** - Interface yang responsif dan user-friendly
- **Data Validation** - Validasi input dan penanganan error
- **CSV Export** - Export data dalam format yang mudah dibaca

## 📱 Cara Penggunaan

1. **Login sebagai Mahasiswa:**
   - Masukkan NIM dan password
   - Akses dashboard untuk melihat informasi pribadi
   - Gunakan menu "Absensi" untuk melakukan absensi
   - Lihat riwayat absensi di menu "Riwayat Absensi"

2. **Login sebagai Admin:**
   - Masukkan username dan password admin
   - Kelola data mahasiswa di menu "Kelola Mahasiswa"
   - Atur jam masuk/pulang di menu "Pengaturan Jam"
   - Monitor data absensi di menu "Data Absensi"

## 🛠️ Teknologi yang Digunakan

- **Streamlit** - Framework web app Python
- **MySQL** - Database management system
- **Pandas** - Data manipulation dan analysis
- **Pillow** - Image processing
- **Python** - Programming language

## 📝 Catatan

- Pastikan MySQL server berjalan sebelum menjalankan aplikasi
- Folder `uploads` akan dibuat otomatis untuk menyimpan foto absensi
- Aplikasi akan membuat tabel database otomatis jika belum ada
- Data mahasiswa contoh akan ditambahkan otomatis saat pertama kali dijalankan
