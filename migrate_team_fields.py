#!/usr/bin/env python3
"""
Script untuk menambah field team-specific ke tabel users
"""

import sqlite3
import os
import sys

def migrate_database():
    """Menambah field team-specific ke database"""
    
    # Path ke database
    db_path = os.path.join(os.path.dirname(__file__), 'instance', 'lung_cancer.db')
    
    if not os.path.exists(db_path):
        # Buat directory instance jika belum ada
        instance_dir = os.path.dirname(db_path)
        os.makedirs(instance_dir, exist_ok=True)
        print(f"Database path: {db_path}")
    
    try:
        # Connect ke database
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Cek apakah tabel users sudah ada
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users';")
        table_exists = cursor.fetchone()
        
        if not table_exists:
            print("Tabel users belum ada. Membuat tabel baru...")
            cursor.execute('''
                CREATE TABLE users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    full_name TEXT,
                    is_admin BOOLEAN DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    team_role TEXT,
                    team_specialty TEXT,
                    team_bio TEXT,
                    team_avatar TEXT,
                    team_contact TEXT,
                    is_team_member BOOLEAN DEFAULT 1
                )
            ''')
        else:
            print("Tabel users sudah ada. Menambah field team-specific...")
            
            # Cek field yang sudah ada
            cursor.execute("PRAGMA table_info(users);")
            columns = [row[1] for row in cursor.fetchall()]
            
            # Daftar field yang perlu ditambahkan
            team_fields = [
                ('team_role', 'TEXT'),
                ('team_specialty', 'TEXT'),
                ('team_bio', 'TEXT'),
                ('team_avatar', 'TEXT'),
                ('team_contact', 'TEXT'),
                ('is_team_member', 'BOOLEAN DEFAULT 1')
            ]
            
            # Tambah field yang belum ada
            for field_name, field_type in team_fields:
                if field_name not in columns:
                    try:
                        cursor.execute(f"ALTER TABLE users ADD COLUMN {field_name} {field_type};")
                        print(f"✓ Field '{field_name}' berhasil ditambahkan")
                    except sqlite3.Error as e:
                        print(f"✗ Error menambah field '{field_name}': {e}")
                else:
                    print(f"- Field '{field_name}' sudah ada")
        
        # Commit changes
        conn.commit()
        print("\n✓ Migration selesai!")
        
        # Cek struktur tabel akhir
        cursor.execute("PRAGMA table_info(users);")
        final_columns = cursor.fetchall()
        print("\nStruktur tabel users setelah migration:")
        print("-" * 50)
        for col in final_columns:
            print(f"{col[1]:<20} {col[2]:<15} {'NOT NULL' if col[3] else 'NULL':<10} {'DEFAULT ' + str(col[4]) if col[4] else ''}")
        
        conn.close()
        return True
        
    except sqlite3.Error as e:
        print(f"✗ Error database: {e}")
        return False
    except Exception as e:
        print(f"✗ Error: {e}")
        return False

def create_sample_data():
    """Membuat data sample untuk testing"""
    
    db_path = os.path.join(os.path.dirname(__file__), 'instance', 'lung_cancer.db')
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Update user admin dengan data team
        cursor.execute('''
            UPDATE users 
            SET team_role = 'System Administrator',
                team_specialty = 'System Management, Database Administration',
                team_bio = 'Administrator sistem dengan pengalaman lebih dari 5 tahun dalam mengelola infrastruktur IT dan database.',
                team_contact = 'Email: admin@lungcancerai.com, Discord: @admin123'
            WHERE username = 'admin'
        ''')
        
        # Insert sample team members
        sample_members = [
            ('dr. smith', 'dr.smith@lungcancerai.com', 'Dr. Smith', 'Medical Advisor', 'Pulmonology, Oncology, Clinical Research', 'Dokter spesialis paru dengan pengalaman 10 tahun dalam diagnosa dini kanker.'),
            ('jane.ai', 'jane.ai@lungcancerai.com', 'Jane AI Researcher', 'AI Researcher', 'Machine Learning, Deep Learning, Computer Vision', 'Peneliti AI dengan fokus pada computer vision untuk medical imaging.'),
            ('bob.data', 'bob.data@lungcancerai.com', 'Bob Data Scientist', 'Data Scientist', 'Statistical Analysis, Data Mining, Predictive Modeling', 'Ahli data science dengan sertifikasi dalam predictive analytics.'),
            ('alice.ui', 'alice.ui@lungcancerai.com', 'Alice UI/UX Designer', 'UI/UX Designer', 'User Experience Design, Interface Design, Prototyping', 'Designer berpengalaman dalam membuat interface yang user-friendly.'),
        ]
        
        for username, email, full_name, role, specialty, bio in sample_members:
            try:
                cursor.execute('''
                    INSERT OR REPLACE INTO users 
                    (username, email, password_hash, full_name, team_role, team_specialty, team_bio, is_team_member)
                    VALUES (?, ?, ?, ?, ?, ?, ?, 1)
                ''', (username, email, 'hashed_password_placeholder', full_name, role, specialty, bio))
            except sqlite3.IntegrityError:
                # Update existing user
                cursor.execute('''
                    UPDATE users 
                    SET team_role = ?, team_specialty = ?, team_bio = ?, is_team_member = 1
                    WHERE username = ?
                ''', (role, specialty, bio, username))
        
        conn.commit()
        print("✓ Sample data berhasil dibuat!")
        
        # Tampilkan statistik
        cursor.execute("SELECT COUNT(*) FROM users WHERE is_team_member = 1;")
        member_count = cursor.fetchone()[0]
        print(f"Total anggota tim: {member_count}")
        
        conn.close()
        return True
        
    except Exception as e:
        print(f"✗ Error membuat sample data: {e}")
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("LUNG CANCER AI - DATABASE MIGRATION")
    print("=" * 60)
    
    # Jalankan migration
    if migrate_database():
        print("\n" + "=" * 60)
        print("MEMBUAT SAMPLE DATA...")
        print("=" * 60)
        create_sample_data()
        
        print("\n" + "=" * 60)
        print("MIGRATION SELESAI!")
        print("=" * 60)
        print("Silakan restart aplikasi untuk melihat perubahan.")
    else:
        print("\n" + "=" * 60)
        print("MIGRATION GAGAL!")
        print("=" * 60)
        sys.exit(1)
