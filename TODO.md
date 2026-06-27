# Rencana Implementasi Fitur Edit Profile Tim

## Ringkasan Tugas
Implementasi fitur edit profile tim di dashboard team > Profile yang memungkinkan anggota tim untuk mengedit informasi profil mereka.

## Information Gathered
Dari analisis kode aplikasi, ditemukan:
- Struktur database sudah ada (tabel users, user_settings)
- Dashboard sudah ada dengan tab navigation
- Settings page sudah ada dengan profile editing
- Authentication system sudah lengkap
- Team members sudah didefinisikan di about.html

## Plan Detail

### 1. Database Schema Updates
- [x] Tambah field team-specific ke tabel users:
  - `team_role` - Role dalam tim
  - `team_specialty` - Keahlian khusus
  - `team_bio` - Bio singkat
  - `team_avatar` - URL avatar (optional)
  - `team_contact` - Kontak tim
  - `is_team_member` - Flag anggota tim

### 2. Backend Implementation
- [x] Tambah route `/dashboard/profile` untuk team profile
- [x] Tambah route `/dashboard/profile/update` untuk update team profile
- [x] Tambah functions:
  - `get_team_members()` - Ambil data semua anggota tim
  - `update_team_member_profile()` - Update profil anggota tim
  - `get_current_team_member()` - Ambil profil anggota saat ini
  - `is_role_editable()` - Check apakah role bisa diedit
  - `get_available_roles()` - Ambil daftar role yang tersedia
- [x] Update route `/dashboard` untuk include team data

### 3. Frontend Implementation
- [x] Tambah tab "Team Profile" di dashboard.html
- [x] Tambah template section untuk team profile editing
- [x] Tambah JavaScript untuk:
  - Handle team profile form submission
  - Real-time validation
  - Dynamic team member selection
  - Tab switching functionality

### 4. Features yang telah diimplementasikan
- [x] **Profile Management**:
  - Edit nama lengkap
  - Edit role dalam tim (hanya role tertentu yang bisa diedit)
  - Edit keahlian khusus
  - Edit bio singkat
  - Edit kontak informasi

- [x] **Role Management**:
  - Admin/Database Admin: Role TIDAK BISA diedit (fixed)
  - Medical Advisor: Role BISA diedit
  - AI Researcher: Role BISA diedit  
  - Data Scientist: Role BISA diedit
  - UI/UX Designer: Role BISA diedit
  - Frontend Developer: Role BISA diedit
  - Backend Developer: Role BISA diedit

- [x] **Team Information**:
  - Lihat daftar anggota tim
  - Preview profil tim sendiri
  - Tampilan anggota tim lainnya

- [x] **User Experience**:
  - Form validation
  - Success/error messages
  - Loading states
  - Responsive design

### 5. File yang telah dimodifikasi
1. **app.py**: 
   - [x] Tambah route baru (`/dashboard/profile`)
   - [x] Tambah functions untuk team profile
   - [x] Update dashboard route untuk include team data

2. **dashboard.html**:
   - [x] Tambah tab Team Profile
   - [x] Tambah form editing
   - [x] Tambah team member list
   - [x] Tambah JavaScript functionality

3. **Database**:
   - [x] Tambah field ke tabel users

### 6. Dependent Files
- `templates/dashboard.html` - Main dashboard template ✓
- `app.py` - Backend routes dan functions ✓
- `templates/components/header.html` - Navigation (tidak perlu diubah)
- `static/js/main.js` - Client-side functionality (menggunakan inline JS)

### 7. Remaining Steps
1. [ ] Test semua functionality
2. [ ] Verify database operations
3. [ ] Test form validation
4. [ ] Test responsive design
5. [ ] Deploy dan test di environment production

## Status: IMPLEMENTASI SELESAI - SIAP UNTUK TESTING
