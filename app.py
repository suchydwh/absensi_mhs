import streamlit as st
import mysql.connector
import os
import uuid
import datetime
import pandas as pd
import time

# ---------- Konfigurasi ----------
# Try to get database config from Streamlit secrets, fallback to local config
try:
    DB_CONFIG = {
        "host": st.secrets["db"]["host"],
        "user": st.secrets["db"]["user"],
        "password": st.secrets["db"]["password"],
        "database": st.secrets["db"]["database"]
    }
except:
    # Fallback to local configuration
    DB_CONFIG = {
        "host": "localhost",
        "user": "root",          # ganti dengan user MySQL kamu
        "password": "",          # ganti dengan password MySQL kamu
        "database": "absensimhs_db"
    }

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# ---------- Database helpers ----------
def get_connection():
    try:
        return mysql.connector.connect(**DB_CONFIG)
    except mysql.connector.Error as e:
        # Don't show error message here, just return None
        return None

def init_db():
    try:
        conn = get_connection()
        if conn is None:
            return False
        cur = conn.cursor()
    except Exception as e:
        return False
    
    # tabel mahasiswa
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS mahasiswa (
            nim VARCHAR(20) PRIMARY KEY,
            nama VARCHAR(255) NOT NULL,
            jurusan VARCHAR(100) NOT NULL,
            password VARCHAR(100) NOT NULL
        )
        """
    )
    
    # tabel absensi
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS attendance (
            id VARCHAR(36) PRIMARY KEY,
            nim VARCHAR(20),
            nama VARCHAR(255),
            jurusan VARCHAR(100),
            timestamp VARCHAR(50),
            photo_path TEXT,
            status VARCHAR(20),
            late_status VARCHAR(20),
            FOREIGN KEY (nim) REFERENCES mahasiswa(nim)
        )
        """
    )
    
    # tabel admin
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS admins (
            username VARCHAR(50) PRIMARY KEY,
            password VARCHAR(100)
        )
        """
    )
    
    # tabel pengaturan jam
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS jam_settings (
            id INT AUTO_INCREMENT PRIMARY KEY,
            jam_masuk TIME NOT NULL,
            jam_pulang TIME NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    
    # tambahkan admin default jika belum ada
    cur.execute("SELECT COUNT(*) FROM admins")
    if cur.fetchone()[0] == 0:
        cur.execute(
            "INSERT INTO admins (username, password) VALUES (%s, %s)",
            ("admin", "admin123"),
        )
    
    # tambahkan pengaturan jam default jika belum ada
    cur.execute("SELECT COUNT(*) FROM jam_settings")
    if cur.fetchone()[0] == 0:
        cur.execute(
            "INSERT INTO jam_settings (jam_masuk, jam_pulang) VALUES (%s, %s)",
            ("08:00:00", "17:00:00"),
        )
    
    # tambahkan data mahasiswa contoh jika belum ada
    cur.execute("SELECT COUNT(*) FROM mahasiswa")
    if cur.fetchone()[0] == 0:
        sample_students = [
            ("1234567890", "Ahmad Rizki", "Teknik Informatika", "mahasiswa123"),
            ("1234567891", "Siti Nurhaliza", "Sistem Informasi", "mahasiswa123"),
            ("1234567892", "Budi Santoso", "Teknik Komputer", "mahasiswa123"),
        ]
        cur.executemany(
            "INSERT INTO mahasiswa (nim, nama, jurusan, password) VALUES (%s, %s, %s, %s)",
            sample_students
        )
    
    conn.commit()
    # Pastikan skema attendance sudah terbaru
    try:
        cur.execute("SHOW COLUMNS FROM attendance")
        existing_columns = {row[0] for row in cur.fetchall()}
        missing_alters = []
        if 'nim' not in existing_columns:
            missing_alters.append("ADD COLUMN nim VARCHAR(20) NULL")
        if 'nama' not in existing_columns:
            # beberapa instalasi lama memakai kolom 'name'
            missing_alters.append("ADD COLUMN nama VARCHAR(255) NULL")
        if 'jurusan' not in existing_columns:
            missing_alters.append("ADD COLUMN jurusan VARCHAR(100) NULL")
        if 'status' not in existing_columns:
            missing_alters.append("ADD COLUMN status VARCHAR(20) NULL")
        if 'late_status' not in existing_columns:
            missing_alters.append("ADD COLUMN late_status VARCHAR(20) NULL")
        if missing_alters:
            alter_sql = "ALTER TABLE attendance " + ", ".join(missing_alters)
            cur.execute(alter_sql)
            conn.commit()
        # migrasi ringan: jika ada kolom lama 'name' dan 'nama' masih null, isi dari 'name'
        if 'name' in existing_columns and 'nama' in existing_columns:
            cur.execute("UPDATE attendance SET nama = COALESCE(nama, name)")
            conn.commit()
        # Pastikan kolom 'name' memiliki default value jika masih ada
        if 'name' in existing_columns:
            try:
                cur.execute("ALTER TABLE attendance MODIFY COLUMN name VARCHAR(255) DEFAULT ''")
                conn.commit()
            except Exception:
                pass
    except Exception:
        pass
    finally:
        cur.close()
        conn.close()
    return True

def insert_record(record_id, nim, nama, jurusan, timestamp, photo_path, status, late_status):
    conn = get_connection()
    if conn is None:
        return False
    cur = conn.cursor()
    try:
        # Coba insert dengan schema baru
        cur.execute(
            "INSERT INTO attendance (id, nim, nama, jurusan, timestamp, photo_path, status, late_status) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
            (record_id, nim, nama, jurusan, timestamp, photo_path, status, late_status),
        )
    except mysql.connector.Error as e:
        # Fallback untuk schema lama
        if "Field 'name' doesn't have a default value" in str(e) or "Unknown column" in str(e):
            cur.execute(
                "INSERT INTO attendance (id, name, timestamp, photo_path) VALUES (%s, %s, %s, %s)",
                (record_id, nama, timestamp, photo_path),
            )
        else:
            raise e
    conn.commit()
    cur.close()
    conn.close()
    return True

def fetch_all_records():
    conn = get_connection()
    if conn is None:
        # Demo data when database is not available
        demo_data = [
            ("demo1", "1234567890", "Ahmad Rizki", "Teknik Informatika", "2024-01-15 08:30:00", "demo_photo1.jpg", "Masuk", "Tidak Terlambat"),
            ("demo2", "1234567891", "Siti Nurhaliza", "Sistem Informasi", "2024-01-15 08:45:00", "demo_photo2.jpg", "Masuk", "Terlambat"),
            ("demo3", "1234567892", "Budi Santoso", "Teknik Komputer", "2024-01-15 17:00:00", "demo_photo3.jpg", "Pulang", "Tidak Terlambat"),
        ]
        return pd.DataFrame(demo_data, columns=["id", "nim", "nama", "jurusan", "timestamp", "photo_path", "status", "late_status"])
    cur = conn.cursor()
    try:
        cur.execute("SELECT id, nim, nama, jurusan, timestamp, photo_path, status, late_status FROM attendance ORDER BY timestamp DESC")
        rows = cur.fetchall()
        df = pd.DataFrame(rows, columns=["id", "nim", "nama", "jurusan", "timestamp", "photo_path", "status", "late_status"])
    except mysql.connector.Error as e:
        # fallback untuk skema lama: id, name, timestamp, photo_path
        cur.execute("SELECT id, name, timestamp, photo_path FROM attendance ORDER BY timestamp DESC")
        rows = cur.fetchall()
        # petakan ke kolom baru dengan nilai default None
        df = pd.DataFrame([
            (r[0], None, r[1], None, str(r[2]), r[3], None, None)
            for r in rows
        ], columns=["id", "nim", "nama", "jurusan", "timestamp", "photo_path", "status", "late_status"])
    finally:
        cur.close()
        conn.close()
    return df

def delete_record(record_id):
    conn = get_connection()
    if conn is None:
        return False
    cur = conn.cursor()
    cur.execute("DELETE FROM attendance WHERE id=%s", (record_id,))
    conn.commit()
    cur.close()
    conn.close()
    return True

def validate_admin(username, password):
    conn = get_connection()
    if conn is None:
        # Demo mode - allow login with demo credentials
        if username == "admin" and password == "admin123":
            return True
        return False
    cur = conn.cursor()
    cur.execute("SELECT * FROM admins WHERE username=%s AND password=%s", (username, password))
    result = cur.fetchone()
    cur.close()
    conn.close()
    return result is not None

def validate_mahasiswa(nim, password):
    conn = get_connection()
    if conn is None:
        # Demo mode - allow login with demo credentials
        demo_students = {
            "1234567890": ("1234567890", "Ahmad Rizki", "Teknik Informatika"),
            "1234567891": ("1234567891", "Siti Nurhaliza", "Sistem Informasi"),
            "1234567892": ("1234567892", "Budi Santoso", "Teknik Komputer"),
        }
        if nim in demo_students and password == "mahasiswa123":
            return demo_students[nim]
        return None
    cur = conn.cursor()
    cur.execute("SELECT nim, nama, jurusan FROM mahasiswa WHERE nim=%s AND password=%s", (nim, password))
    result = cur.fetchone()
    cur.close()
    conn.close()
    return result

def get_mahasiswa_by_nim(nim):
    conn = get_connection()
    if conn is None:
        return None
    cur = conn.cursor()
    cur.execute("SELECT nim, nama, jurusan FROM mahasiswa WHERE nim=%s", (nim,))
    result = cur.fetchone()
    cur.close()
    conn.close()
    return result

def get_jam_settings():
    conn = get_connection()
    if conn is None:
        return ("08:00:00", "17:00:00")  # Default values
    cur = conn.cursor()
    cur.execute("SELECT jam_masuk, jam_pulang FROM jam_settings ORDER BY created_at DESC LIMIT 1")
    result = cur.fetchone()
    cur.close()
    conn.close()
    return result if result else ("08:00:00", "17:00:00")

def update_jam_settings(jam_masuk, jam_pulang):
    conn = get_connection()
    if conn is None:
        return False
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO jam_settings (jam_masuk, jam_pulang) VALUES (%s, %s)",
        (jam_masuk, jam_pulang)
    )
    conn.commit()
    cur.close()
    conn.close()
    return True

def get_all_mahasiswa():
    conn = get_connection()
    if conn is None:
        # Demo data when database is not available
        demo_students = [
            ("1234567890", "Ahmad Rizki", "Teknik Informatika"),
            ("1234567891", "Siti Nurhaliza", "Sistem Informasi"),
            ("1234567892", "Budi Santoso", "Teknik Komputer"),
        ]
        return pd.DataFrame(demo_students, columns=["nim", "nama", "jurusan"])
    cur = conn.cursor()
    cur.execute("SELECT nim, nama, jurusan FROM mahasiswa ORDER BY nama")
    rows = cur.fetchall()
    df = pd.DataFrame(rows, columns=["nim", "nama", "jurusan"])
    cur.close()
    conn.close()
    return df

def add_mahasiswa(nim, nama, jurusan, password):
    conn = get_connection()
    if conn is None:
        return False
    cur = conn.cursor()
    try:
        cur.execute(
            "INSERT INTO mahasiswa (nim, nama, jurusan, password) VALUES (%s, %s, %s, %s)",
            (nim, nama, jurusan, password)
        )
        conn.commit()
        return True
    except mysql.connector.IntegrityError:
        return False
    finally:
        cur.close()
        conn.close()

def delete_mahasiswa(nim):
    conn = get_connection()
    if conn is None:
        return False
    cur = conn.cursor()
    cur.execute("DELETE FROM mahasiswa WHERE nim=%s", (nim,))
    conn.commit()
    cur.close()
    conn.close()
    return True

# ---------- Utilities ----------
def save_photo(uploaded_file, folder=UPLOAD_DIR):
    img_bytes = uploaded_file.getvalue()
    ext = "jpg"
    fname = f"{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}.{ext}"
    path = os.path.join(folder, fname)
    with open(path, "wb") as f:
        f.write(img_bytes)
    return path

def get_current_time():
    return datetime.datetime.now().strftime("%H:%M:%S")

def get_current_datetime():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def determine_attendance_status(current_time, jam_masuk, jam_pulang):
    """Menentukan status absensi berdasarkan jam masuk/pulang"""
    current = datetime.datetime.strptime(current_time, "%H:%M:%S").time()
    
    # Pastikan jam_masuk dan jam_pulang adalah string
    if isinstance(jam_masuk, str):
        masuk = datetime.datetime.strptime(jam_masuk, "%H:%M:%S").time()
    elif hasattr(jam_masuk, 'total_seconds'):
        # Jika berupa timedelta, konversi ke time
        total_seconds = int(jam_masuk.total_seconds())
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        seconds = total_seconds % 60
        masuk = datetime.time(hours, minutes, seconds)
    else:
        masuk = datetime.time(8, 0)

    if isinstance(jam_pulang, str):
        pulang = datetime.datetime.strptime(jam_pulang, "%H:%M:%S").time()
    elif hasattr(jam_pulang, 'total_seconds'):
        # Jika berupa timedelta, konversi ke time
        total_seconds = int(jam_pulang.total_seconds())
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        seconds = total_seconds % 60
        pulang = datetime.time(hours, minutes, seconds)
    else:
        pulang = datetime.time(17, 0)
    
    if current <= masuk:
        return "Masuk"
    elif current >= pulang:
        return "Pulang"
    else:
        return "Masuk"  # Default untuk jam kerja

def determine_late_status(current_time, jam_masuk):
    """Menentukan status terlambat atau tidak"""
    current = datetime.datetime.strptime(current_time, "%H:%M:%S").time()
    
    # Pastikan jam_masuk adalah string
    if isinstance(jam_masuk, str):
        masuk = datetime.datetime.strptime(jam_masuk, "%H:%M:%S").time()
    elif hasattr(jam_masuk, 'total_seconds'):
        # Jika berupa timedelta, konversi ke time
        total_seconds = int(jam_masuk.total_seconds())
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        seconds = total_seconds % 60
        masuk = datetime.time(hours, minutes, seconds)
    else:
        masuk = datetime.time(8, 0)
    
    if current > masuk:
        return "Terlambat"
    else:
        return "Tidak Terlambat"

# ---------- Init ----------
st.set_page_config(page_title="Sistem Absensi Mahasiswa", layout="wide")

# Initialize database with error handling (non-blocking)
try:
    db_available = init_db()
except Exception as e:
    db_available = False

# Show single clean message about database status
if not db_available:
    st.info("ℹ️ **Mode Demo**: Database tidak tersedia. Aplikasi berjalan dengan data demo.")

# ---------- Session state ----------
if "role" not in st.session_state:
    st.session_state.role = None  # None / "mahasiswa" / "admin"
if "user_info" not in st.session_state:
    st.session_state.user_info = {}

# ---------- Login Page ----------
if st.session_state.role is None:
    # Header dengan gradient
    st.markdown("""
    <div style="text-align: center; padding: 40px 20px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); border-radius: 20px; margin-bottom: 30px; color: white;">
        <h1 style="margin: 0; font-size: 2.5em; font-weight: bold;">🎓 Sistem Absensi Mahasiswa</h1>
        <p style="margin: 10px 0 0 0; font-size: 1.2em; opacity: 0.9;">Digital Attendance Management System</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Login form dengan tab terpisah
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        st.markdown("""
        <div style="background: white; padding: 30px; border-radius: 15px; box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1); border: 1px solid #e0e0e0;">
        """, unsafe_allow_html=True)
        
        # Tab untuk login mahasiswa dan admin
        tab1, tab2 = st.tabs(["👨‍🎓 Login Mahasiswa", "👨‍💼 Login Admin"])
        
        with tab1:
            st.markdown("### 🔐 Login Mahasiswa")
            st.markdown("---")
            
            with st.form("mahasiswa_login_form"):
                nim = st.text_input("NIM", placeholder="Masukkan NIM Anda", help="Contoh: 1234567890")
                password = st.text_input("Password", type="password", placeholder="Masukkan password")
                
                st.markdown("<br>", unsafe_allow_html=True)
                
                login_button = st.form_submit_button("🚀 Masuk sebagai Mahasiswa", type="primary", use_container_width=True)
                
                if login_button:
                    if nim.strip() and password.strip():
                        user_info = validate_mahasiswa(nim.strip(), password)
                        if user_info:
                            st.session_state.role = "mahasiswa"
                            st.session_state.user_info = {
                                "nim": user_info[0],
                                "nama": user_info[1],
                                "jurusan": user_info[2]
                            }
                            st.success(f"Selamat datang, {user_info[1]}!")
                            st.rerun()
                        else:
                            st.error("❌ NIM atau password salah.")
                    else:
                        st.warning("⚠️ NIM dan password harus diisi.")
        
        with tab2:
            st.markdown("### 🔐 Login Admin")
            st.markdown("---")
            
            with st.form("admin_login_form"):
                username = st.text_input("Username", placeholder="Masukkan username", help="Username untuk admin")
                password = st.text_input("Password", type="password", placeholder="Masukkan password")
                
                st.markdown("<br>", unsafe_allow_html=True)
                
                login_button = st.form_submit_button("🚀 Masuk sebagai Admin", type="primary", use_container_width=True)
                
                if login_button:
                    if username.strip() and password.strip():
                        if validate_admin(username.strip(), password.strip()):
                            st.session_state.role = "admin"
                            st.session_state.user_info = {"username": username.strip()}
                            st.success("✅ Login berhasil sebagai Admin.")
                            st.rerun()
                        else:
                            st.error("❌ Username/password salah.")
                    else:
                        st.warning("⚠️ Username dan password harus diisi.")
        
        st.markdown("</div>", unsafe_allow_html=True)
    
    # Footer info
    if not db_available:
        st.markdown("""
        <div style="text-align: center; margin-top: 30px; padding: 20px; background: #e8f4fd; border-radius: 10px; border-left: 4px solid #1f77b4;">
            <h4 style="color: #1f77b4; margin: 0 0 10px 0;">🔧 Mode Demo - Kredensial untuk Testing</h4>
            <p style="margin: 5px 0; color: #333;"><strong>Admin:</strong> username: <code>admin</code> | password: <code>admin123</code></p>
            <p style="margin: 5px 0; color: #333;"><strong>Mahasiswa:</strong> NIM: <code>1234567890</code> | password: <code>mahasiswa123</code></p>
            <p style="margin: 5px 0; color: #333;">NIM lain: <code>1234567891</code>, <code>1234567892</code> | password: <code>mahasiswa123</code></p>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <div style="text-align: center; margin-top: 30px; color: #666; font-size: 0.9em;">
            <p>💡 <strong>Tips:</strong> Pastikan Anda menggunakan kredensial yang benar untuk mengakses sistem</p>
        </div>
        """, unsafe_allow_html=True)

# ---------- Mahasiswa Page ----------
elif st.session_state.role == "mahasiswa":
    user_info = st.session_state.user_info
    
    # Sidebar
    st.sidebar.title(f"👋 Halo, {user_info['nama']}")
    st.sidebar.markdown(f"**NIM:** {user_info['nim']}")
    st.sidebar.markdown(f"**Jurusan:** {user_info['jurusan']}")
    st.sidebar.markdown("---")
    
    menu = st.sidebar.radio("Menu", ["🏠 Dashboard", "📸 Absensi", "📊 Riwayat Absensi", "🚪 Logout"])
    
    if menu == "🏠 Dashboard":
        st.title("📊 Dashboard Mahasiswa")
        
        # Real-time clock
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            current_time = get_current_time()
            current_date = datetime.datetime.now().strftime("%A, %d %B %Y")
            st.markdown(f"""
            <div style="text-align: center; padding: 20px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); border-radius: 15px; margin: 20px 0; color: white;">
                <h1 style="margin: 0; font-size: 3em;">🕐 {current_time}</h1>
                <p style="margin: 10px 0 0 0; font-size: 1.2em;">{current_date}</p>
            </div>
            """, unsafe_allow_html=True)
        
        # Jam masuk/pulang info
        jam_settings = get_jam_settings()
        if jam_settings:
            col1, col2 = st.columns(2)
            with col1:
                st.info(f"⏰ **Jam Masuk:** {jam_settings[0]}")
            with col2:
                st.info(f"⏰ **Jam Pulang:** {jam_settings[1]}")
        
        # Status absensi hari ini
        st.subheader("📈 Status Absensi Hari Ini")
        today = datetime.datetime.now().strftime("%Y-%m-%d")
        df_today = fetch_all_records()
        # Pastikan kolom timestamp bertipe string sebelum .str
        if not df_today['timestamp'].dtype == object:
            df_today['timestamp'] = df_today['timestamp'].astype(str)
        df_today = df_today[df_today['timestamp'].str.contains(today, na=False)]
        df_user_today = df_today[df_today['nim'] == user_info['nim']]
        
        if not df_user_today.empty:
            st.success("✅ Anda sudah melakukan absensi hari ini")
            for _, row in df_user_today.iterrows():
                late_status = row.get('late_status', 'Tidak Terlambat')
                if late_status == "Terlambat":
                    st.warning(f"⚠️ **{row['status']}** - {late_status} pada {row['timestamp']}")
                else:
                    st.info(f"✅ **{row['status']}** - {late_status} pada {row['timestamp']}")
        else:
            st.warning("⚠️ Anda belum melakukan absensi hari ini")

    elif menu == "📸 Absensi":
        st.title("📸 Absensi Foto")
        
        # Real-time clock
        current_time = get_current_time()
        st.markdown(f"**Waktu saat ini:** {current_time}")
        
        # Jam masuk/pulang info
        jam_settings = get_jam_settings()
        if jam_settings:
            st.info(f"⏰ **Jam Masuk:** {jam_settings[0]} | **Jam Pulang:** {jam_settings[1]}")
        
        photo = st.camera_input("Ambil Foto untuk Absensi")
        
        if st.button("📸 Absen Sekarang", type="primary"):
            if photo is None:
                st.warning("Ambil foto terlebih dahulu.")
            else:
                photo_path = save_photo(photo)
                record_id = str(uuid.uuid4())
                timestamp = get_current_datetime()
                
                # Tentukan status absensi
                status = "Masuk"  # Default
                late_status = "Tidak Terlambat"  # Default
                if jam_settings:
                    status = determine_attendance_status(current_time, jam_settings[0], jam_settings[1])
                    late_status = determine_late_status(current_time, jam_settings[0])
                
                # Insert ke database (or show demo message)
                if db_available:
                    success = insert_record(
                        record_id, 
                        user_info['nim'], 
                        user_info['nama'], 
                        user_info['jurusan'], 
                        timestamp, 
                        photo_path, 
                        status,
                        late_status
                    )
                    if success:
                        # Tampilkan status dengan warna yang sesuai
                        if late_status == "Terlambat":
                            st.warning(f"⚠️ Absensi {status} - {late_status} berhasil tersimpan pada {timestamp}")
                        else:
                            st.success(f"✅ Absensi {status} - {late_status} berhasil tersimpan pada {timestamp}")
                    else:
                        st.error("❌ Gagal menyimpan absensi ke database!")
                else:
                    # Demo mode - just show success message
                    if late_status == "Terlambat":
                        st.warning(f"⚠️ Absensi {status} - {late_status} berhasil tersimpan pada {timestamp} (Demo Mode)")
                    else:
                        st.success(f"✅ Absensi {status} - {late_status} berhasil tersimpan pada {timestamp} (Demo Mode)")
                
                st.image(photo, caption="Foto tersimpan", use_column_width=True)

    elif menu == "📊 Riwayat Absensi":
        st.title("📊 Riwayat Absensi Saya")
        
        df = fetch_all_records()
        df_user = df[df['nim'] == user_info['nim']]
        
        if df_user.empty:
            st.info("Belum ada riwayat absensi.")
        else:
            # Tampilkan data dengan late_status
            display_df = df_user[["timestamp", "status", "late_status", "photo_path"]].copy()
            # Ganti nama kolom untuk tampilan yang lebih baik
            display_df.columns = ["Waktu", "Status", "Ketepatan Waktu", "Foto"]
            st.dataframe(
                display_df, 
                height=400,
                use_container_width=True
            )
            
            # Download CSV
            csv = df_user.to_csv(index=False)
            st.download_button(
                "📥 Download Riwayat CSV", 
                data=csv, 
                file_name=f"riwayat_absensi_{user_info['nim']}.csv", 
                mime="text/csv"
            )

    elif menu == "🚪 Logout":
        st.session_state.role = None
        st.session_state.user_info = {}
        st.rerun()

# ---------- Admin Page ----------
elif st.session_state.role == "admin":
    st.sidebar.title("👨‍💼 Admin Panel")
    menu = st.sidebar.radio("Menu", [
        "🏠 Dashboard", 
        "📊 Data Absensi", 
        "👥 Kelola Mahasiswa", 
        "⏰ Pengaturan Jam", 
        "🚪 Logout"
    ])

    if menu == "🏠 Dashboard":
        st.title("📊 Dashboard Admin")
        
        # Real-time clock
        current_time = get_current_time()
        current_date = datetime.datetime.now().strftime("%A, %d %B %Y")
        st.markdown(f"""
        <div style="text-align: center; padding: 20px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); border-radius: 15px; margin: 20px 0; color: white;">
            <h1 style="margin: 0; font-size: 3em;">🕐 {current_time}</h1>
            <p style="margin: 10px 0 0 0; font-size: 1.2em;">{current_date}</p>
        </div>
        """, unsafe_allow_html=True)
        
        # Statistik
        df = fetch_all_records()
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Total Absensi", len(df))
        with col2:
            # Pastikan timestamp string sebelum filter hari ini
            df_tmp = df.copy()
            if not df_tmp['timestamp'].dtype == object:
                df_tmp['timestamp'] = df_tmp['timestamp'].astype(str)
            st.metric("Absensi Hari Ini", len(df_tmp[df_tmp['timestamp'].str.contains(datetime.datetime.now().strftime("%Y-%m-%d"), na=False)]))
        with col3:
            st.metric("Total Mahasiswa", len(get_all_mahasiswa()))
        with col4:
            masuk_count = len(df[df['status'] == 'Masuk'])
            st.metric("Absensi Masuk", masuk_count)

    elif menu == "📊 Data Absensi":
        st.title("📊 Data Absensi")
        
        df = fetch_all_records()
        if df.empty:
            st.info("Belum ada data absensi.")
        else:
            st.dataframe(df, height=400, use_container_width=True)

            st.markdown("### Preview / Hapus Data")
            sel = st.selectbox("Pilih ID record", options=df["id"].tolist())
            row = df[df["id"] == sel].iloc[0]
            
            col1, col2 = st.columns([1, 1])
            with col1:
                if row["photo_path"] and os.path.exists(row["photo_path"]):
                    st.image(row["photo_path"], caption=f"{row['nama']} — {row['timestamp']}")
            with col2:
                st.write(f"**NIM:** {row['nim']}")
                st.write(f"**Nama:** {row['nama']}")
                st.write(f"**Jurusan:** {row['jurusan']}")
                st.write(f"**Waktu:** {row['timestamp']}")
                st.write(f"**Status:** {row['status']}")
                late_status = row.get('late_status', 'Tidak Terlambat')
                if late_status == "Terlambat":
                    st.write(f"**Ketepatan Waktu:** ⚠️ {late_status}")
                else:
                    st.write(f"**Ketepatan Waktu:** ✅ {late_status}")
            
            if st.button("🗑️ Hapus record ini", type="secondary"):
                delete_record(sel)
                st.success("Record berhasil dihapus.")
                st.rerun()

            # Ekspor CSV
            csv = df.to_csv(index=False)
            st.download_button("📥 Download CSV", data=csv, file_name="absensi.csv", mime="text/csv")

    elif menu == "👥 Kelola Mahasiswa":
        st.title("👥 Kelola Data Mahasiswa")
        
        tab1, tab2 = st.tabs(["📋 Daftar Mahasiswa", "➕ Tambah Mahasiswa"])
        
        with tab1:
            df_mahasiswa = get_all_mahasiswa()
            if df_mahasiswa.empty:
                st.info("Belum ada data mahasiswa.")
            else:
                st.dataframe(df_mahasiswa, height=400, use_container_width=True)
                
                # Hapus mahasiswa
                st.markdown("### Hapus Mahasiswa")
                nim_to_delete = st.selectbox("Pilih NIM untuk dihapus", options=df_mahasiswa["nim"].tolist())
                if st.button("🗑️ Hapus Mahasiswa", type="secondary"):
                    delete_mahasiswa(nim_to_delete)
                    st.success("Mahasiswa berhasil dihapus.")
                    st.rerun()
        
        with tab2:
            st.markdown("### Tambah Mahasiswa Baru")
            with st.form("add_mahasiswa"):
                nim = st.text_input("NIM", placeholder="Masukkan NIM")
                nama = st.text_input("Nama", placeholder="Masukkan nama lengkap")
                jurusan = st.text_input("Jurusan", placeholder="Masukkan jurusan")
                password = st.text_input("Password", type="password", placeholder="Masukkan password")
                
                submitted = st.form_submit_button("➕ Tambah Mahasiswa", type="primary")
                
                if submitted:
                    if nim and nama and jurusan and password:
                        if add_mahasiswa(nim, nama, jurusan, password):
                            st.success("Mahasiswa berhasil ditambahkan.")
                            st.rerun()
                        else:
                            st.error("NIM sudah ada. Gunakan NIM yang berbeda.")
                    else:
                        st.warning("Semua field harus diisi.")

    elif menu == "⏰ Pengaturan Jam":
        st.title("⏰ Pengaturan Jam Masuk & Pulang")
        
        jam_settings = get_jam_settings()
        
        with st.form("jam_settings"):
            col1, col2 = st.columns(2)
            
            with col1:
                # Perbaiki parsing jam_masuk
                if jam_settings and isinstance(jam_settings[0], str):
                    jam_masuk_value = datetime.datetime.strptime(jam_settings[0], "%H:%M:%S").time()
                elif jam_settings and hasattr(jam_settings[0], 'total_seconds'):
                    # Jika berupa timedelta, konversi ke time
                    total_seconds = int(jam_settings[0].total_seconds())
                    hours = total_seconds // 3600
                    minutes = (total_seconds % 3600) // 60
                    seconds = total_seconds % 60
                    jam_masuk_value = datetime.time(hours, minutes, seconds)
                else:
                    jam_masuk_value = datetime.time(8, 0)
                
                jam_masuk = st.time_input("Jam Masuk", value=jam_masuk_value)
            
            with col2:
                # Perbaiki parsing jam_pulang
                if jam_settings and isinstance(jam_settings[1], str):
                    jam_pulang_value = datetime.datetime.strptime(jam_settings[1], "%H:%M:%S").time()
                elif jam_settings and hasattr(jam_settings[1], 'total_seconds'):
                    # Jika berupa timedelta, konversi ke time
                    total_seconds = int(jam_settings[1].total_seconds())
                    hours = total_seconds // 3600
                    minutes = (total_seconds % 3600) // 60
                    seconds = total_seconds % 60
                    jam_pulang_value = datetime.time(hours, minutes, seconds)
                else:
                    jam_pulang_value = datetime.time(17, 0)
                
                jam_pulang = st.time_input("Jam Pulang", value=jam_pulang_value)
            
            submitted = st.form_submit_button("💾 Simpan Pengaturan", type="primary")
            
            if submitted:
                update_jam_settings(
                    jam_masuk.strftime("%H:%M:%S"),
                    jam_pulang.strftime("%H:%M:%S")
                )
                st.success("Pengaturan jam berhasil disimpan.")
                st.rerun()
        
        # Tampilkan pengaturan saat ini
        if jam_settings:
            st.info(f"**Pengaturan saat ini:** Masuk {jam_settings[0]} | Pulang {jam_settings[1]}")

    elif menu == "🚪 Logout":
        st.session_state.role = None
        st.session_state.user_info = {}
        st.rerun()
