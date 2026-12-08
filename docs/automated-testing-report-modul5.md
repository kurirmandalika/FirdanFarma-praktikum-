# Dokumen Laporan Pengujian Terotomasi (Automated Testing Report)
## Apotek Firdan Farma — Modul 5 SQA (Desktop E2E UI Testing)

---

## 1. Identitas Pengujian

| Bidang | Detail |
| :--- | :--- |
| **Report ID** | `AUTO-FIRDANFARMA-DESKTOP-MOD5-01` |
| **Nama Aplikasi** | Apotek Firdan Farma (Aplikasi Desktop Kasir & Inventori Apotek Offline) |
| **Platform** | Desktop Windows (C# WinForms, .NET Framework 4.8, SQLite Offline) |
| **Tool Pengujian** | **FlaUI.UIA3** (4.0.0) + **NUnit** (4.2.2) + **NUnit3TestAdapter** (4.6.0) via `dotnet test` |
| **Nama Praktikan** | `<Isi Nama Praktikan / NIM>` |
| **Tanggal Eksekusi** | 2026-12-08 |
| **Versi SUT** | Build Debug lokal (`bin\Debug\net48\ApotekFirdanFarma.exe`) |
| **Tautan Google Drive (dokumen & bukti)** | `<tempel tautan folder Google Drive di sini>` |
| **Tautan Rekaman YouTube (unlisted)** | `<tempel tautan rekaman video YouTube di sini>` |
| **Tautan Repository (kode sumber)** | `<tempel tautan GitHub repository di sini>` |

> **Catatan Pemilihan Tool:** Sesuai ketentuan praktikum untuk proyek desktop Windows (bukan web/mobile), pengujian E2E menggunakan **FlaUI.UIA3** (berbasis Microsoft UI Automation 3) dengan runner **NUnit** melalui `dotnet test`, sehingga seluruh elemen WinForms (`LoginForm`, `MainForm`, `MedicinePanel`, `StockInForm`, `PurchasePanel`, `SalePanel`, `CheckoutDialog`, dan dialog `MessageBox`) diuji secara nyata dari sisi pengguna akhir.

---

## 2. Environment dan Kesiapan

| Komponen | Versi atau Nilai | Status | Bukti atau Catatan |
| :--- | :--- | :---: | :--- |
| **Sistem Operasi** | Windows 11 64-bit | Siap | Desktop aktif untuk eksekusi UI Automation |
| **.NET SDK** | .NET SDK 10.0.400 | Siap | Diverifikasi dengan `dotnet --list-sdks` |
| **Target Framework SUT** | `.NET Framework 4.8` (`net48`) | Siap | Build bersih `ApotekFirdanFarma.exe` (0 error, 0 warning) |
| **Target Framework UITests** | `net10.0-windows` | Siap | Project terpisah `ApotekFirdanFarma.UITests` di `ApotekFirdanFarma.sln` |
| **Library Otomasi** | `FlaUI.UIA3 4.0.0`, `NUnit 4.2.2`, `NUnit3TestAdapter 4.6.0`, `Microsoft.NET.Test.Sdk 17.12.0` | Siap | Terinstal via NuGet dan terdeteksi oleh `dotnet test` |
| **Database Baseline Bersih** | `ApotekFirdanFarma.UITests\TestData\clean_firdan_farma.db` (360 KB) | Siap | Dihasilkan langsung oleh `Database.Initialize()` dari seed bawaan `initial_medicines.csv` |
| **Isolasi Database** | Env var opsional `FIRDAN_FARMA_DATA_DIR` pada `Core\AppPaths.cs` | Siap | `[SetUp]` menyalin `clean_firdan_farma.db` ke `TestRunData\<TestID>\firdan_farma.db` sebelum tiap tes; data asli di `%LocalAppData%` aman |

---

## 3. Daftar Skenario yang Diotomasi

Setiap baris mewakili satu *test scenario* (1 aktor, 1 alur, 1 hasil ekspektasi sesuai Modul 5 Bagian 1.2) yang terpetakan langsung ke test basis (`MANUAL_TESTS.md` dan `MODUL_3_PRELAB.md`):

| Test ID | Jalur | Fitur dan Skenario (1 Kalimat) | Referensi Test Basis | Precondition & Data Uji | Expected Result | File Script |
| :---: | :---: | :--- | :--- | :--- | :--- | :--- |
| **TC-01** | Positif | Super Admin memasukkan kredensial valid (`alfian`/`alfian`) pada layar login dan berhasil masuk ke halaman Beranda dengan akses menu RBAC `SUPER_ADMIN`. | `MANUAL_TESTS.md` #1 | Aplikasi terbuka di `LoginForm`, DB bersih; `username=alfian`, `password=alfian` | `MainForm` terbuka, judul halaman `"Beranda"`, identitas memuat `"Alfian"` & `"SUPER_ADMIN"`, tombol `"Pengguna"`, `"Stok Opname"`, `"Backup"` tampil. | `ApotekFirdanFarma.UITests/FirdanFarmaE2ETests.cs` |
| **TC-02** | Positif | Super Admin melakukan `Stok Masuk` mode `Tunggal` pada tab `Obat` untuk `ADEMSARI` sebanyak `5` satuan dengan batch `BATCH-UI-01` sehingga stok `SISA` bertambah menjadi `15`. | `MANUAL_TESTS.md` #4 | Login `alfian`/`alfian`, DB bersih (`ADEMSARI` `AWL=10, MSK=0, SISA=10`); `mode=Tunggal`, `qty=5`, `batch=BATCH-UI-01` | Dialog sukses `"Stok masuk berhasil disimpan"` tampil; setelah form ditutup, baris `ADEMSARI` di grid menampilkan `MSK=5` dan `SISA=15`. | `ApotekFirdanFarma.UITests/FirdanFarmaE2ETests.cs` |
| **TC-03** | Positif | Kasir menambahkan `ADEMSARI` sebanyak `5` satuan (subtotal `Rp 20.000`), memberi diskon `Rp 2.000`, dan membayar tunai `Rp 20.000` hingga transaksi `T1` tersimpan dan stok berkurang menjadi `5`. | `MANUAL_TESTS.md` #4 & #6; `MODUL_3_PRELAB.md` `TC-EP-02` | Login `alfian`/`alfian`, DB bersih (`ADEMSARI` harga `Rp 4.000`, stok `10`); `qty=5`, `diskon=2000`, `metode=TUNAI`, `bayar=20000` | Di checkout: Total Akhir `Rp 18.000`, Kembalian `Rp 2.000`; dialog sukses memuat `Kode: T1`, `Total: Rp 18.000`, `Bayar: Rp 20.000`, `Kembali: Rp 2.000`; keranjang kembali `Rp 0` dan stok jual menjadi `5 SACH`. | `ApotekFirdanFarma.UITests/FirdanFarmaE2ETests.cs` |
| **TC-04** | Negatif | Kasir mencoba menyelesaikan checkout tunai untuk `5` satuan `ADEMSARI` (`Rp 20.000`) dengan uang bayar kurang (`Rp 10.000`) sehingga sistem menolak transaksi tanpa mengurangi stok. | `MODUL_3_PRELAB.md` `TC-EP-04` (`OUT-07`) | Login `alfian`/`alfian`, DB bersih (`ADEMSARI` stok `10`); `qty=5`, `diskon=0`, `metode=TUNAI`, `bayar=10000` | Label kembalian menampilkan `"Kurang Rp 10.000"`; saat klik Simpan muncul dialog `"Uang bayar kurang dari total belanja."`; keranjang tetap `Rp 20.000` dan stok tetap `10 SACH`. | `ApotekFirdanFarma.UITests/FirdanFarmaE2ETests.cs` |

---

## 4. Detail Audit Locator, Script, dan Bukti

### 4.1 Audit Locator (`AutomationId`) pada SUT
Seluruh kontrol penting pada form yang diuji diberi properti `Name` (yang diekspos sebagai `AutomationId` oleh UIA3) tanpa mengubah logika bisnis aplikasi:
- `UI\LoginForm.cs`: `LoginForm`, `TxtLoginUsername`, `TxtLoginPassword`, `BtnLoginSubmit`, `LnkResetPassword`
- `UI\MainForm.cs`: `MainForm`, `LblPageTitle`, `LblReportPeriod`, `LblCurrentUser`, `PnlMainContent`, `BtnMenuBeranda`, `BtnMenuObat`, `BtnMenuPenjualan`, `BtnMenuStokOpname`, `BtnMenuPengguna`, `BtnMenuBackup`, dll.
- `UI\MedicinePanel.cs`: `MedicinePanel`, `TxtMedicineSearch`, `GridMedicines`, `BtnMedicineStockIn`, `StockInForm`
- `UI\PurchasePanel.cs`: `PurchasePanel`, `BtnPurchaseModeSingle`, `BtnPurchaseModeBatch`, `TxtPurchaseMedicineSearch`, `LblPurchaseSelectedMedicineInfo`, `NumPurchaseQty`, `TxtPurchaseBatch`, `BtnPurchaseSave`
- `UI\SalePanel.cs`: `SalePanel`, `TxtSaleSearch`, `LstSaleMedicines`, `LblSaleSelectedMedicine`, `NumSaleQty`, `BtnSaleAddToCart`, `BtnSaleCheckout`, `GridSaleCart`, `LblSaleGrandTotal`, `CheckoutDialog`, `LblCheckoutSubtotal`, `NumCheckoutDiscount`, `LblCheckoutGrandTotal`, `CmbCheckoutPaymentMethod`, `NumCheckoutCashPaid`, `LblCheckoutChange`, `BtnCheckoutSave`, `BtnCheckoutCancel`

### 4.2 Struktur Project Pengujian
- **Solution:** `ApotekFirdanFarma.sln`
- **Base Fixture (Clean State & Helper):** `ApotekFirdanFarma.UITests\UiTestBase.cs`
- **Test Suite E2E:** `ApotekFirdanFarma.UITests\FirdanFarmaE2ETests.cs`
- **Database Bersih:** `ApotekFirdanFarma.UITests\TestData\clean_firdan_farma.db`
- **Folder Bukti Screenshot:** `ApotekFirdanFarma.UITests\Evidence\`

### 4.3 Perintah Eksekusi & Output Terminal Final
```powershell
dotnet test ApotekFirdanFarma.UITests\ApotekFirdanFarma.UITests.csproj --no-build --logger "console;verbosity=detailed"
```

```text
NUnit Adapter 4.6.0.0: Test execution started
Running all tests in D:\DEV\PROJECTS\FirdanFarma-Praktikum\ApotekFirdanFarma.UITests\bin\Debug\net10.0-windows\ApotekFirdanFarma.UITests.dll
   NUnit3TestExecutor discovered 4 of 4 NUnit test cases using Current Discovery mode, Non-Explicit run
  Passed TC_01_01_Login_SuperAdmin_Berhasil_Masuk_Dan_Menu_RBAC_Tampil [9 s]
  Passed TC_02_02_StokMasuk_Mode_Tunggal_Menambah_Stok_Obat [24 s]
  Passed TC_03_03_Penjualan_Kasir_Tunai_Dengan_Diskon_Dan_Kembalian [23 s]
NUnit Adapter 4.6.0.0: Test execution complete
  Passed TC_04_04_Penjualan_Kasir_Uang_Bayar_Kurang_Ditolak [20 s]

Test Run Successful.
Total tests: 4
     Passed: 4
 Total time: 1,3152 Minutes
```

### 4.4 Daftar Bukti Screenshot (`ApotekFirdanFarma.UITests\Evidence\`)
- **TC-01:** `TC-01_Feature.png`, `TC-01_Pass.png`
- **TC-02:** `TC-02_Feature_Dialog.png`, `TC-02_Feature.png`, `TC-02_Pass.png`
- **TC-03:** `TC-03_Feature_Checkout.png`, `TC-03_Feature_Success.png`, `TC-03_Feature.png`, `TC-03_Pass.png`
- **TC-04:** `TC-04_Feature_Warning.png`, `TC-04_Feature.png`, `TC-04_Pass.png`
- **Bukti Kegagalan Run Sebelumnya (Failure Analysis):** `TC-03_Fail_Run1_AcceptButton.png`

---

## 5. Ringkasan Hasil Eksekusi

| Test ID | Nama Test Case | Actual Result | Status | Durasi | Catatan |
| :---: | :--- | :--- | :---: | :---: | :--- |
| **TC-01** | `TC_01_01_Login_SuperAdmin_Berhasil_Masuk_Dan_Menu_RBAC_Tampil` | `MainForm` terbuka di `"Beranda"`, role `"SUPER_ADMIN"` dan menu admin tampil | **Pass** | 9 s | Bukti: `TC-01_Feature.png`, `TC-01_Pass.png` |
| **TC-02** | `TC_02_02_StokMasuk_Mode_Tunggal_Menambah_Stok_Obat` | Dialog berhasil tampil; `ADEMSARI` di grid menjadi `MSK=5`, `SISA=15` | **Pass** | 24 s | Bukti: `TC-02_Feature_Dialog.png`, `TC-02_Feature.png`, `TC-02_Pass.png` |
| **TC-03** | `TC_03_03_Penjualan_Kasir_Tunai_Dengan_Diskon_Dan_Kembalian` | Kode `T1`, Total `Rp 18.000`, Kembali `Rp 2.000`, keranjang `Rp 0`, stok `5 SACH` | **Pass** | 23 s | Bukti: `TC-03_Feature_Checkout.png`, `TC-03_Feature_Success.png`, `TC-03_Feature.png` |
| **TC-04** | `TC_04_04_Penjualan_Kasir_Uang_Bayar_Kurang_Ditolak` | Label `"Kurang Rp 10.000"`, dialog `"Uang bayar kurang dari total belanja."`, stok tetap `10 SACH` | **Pass** | 20 s | Bukti: `TC-04_Feature_Warning.png`, `TC-04_Feature.png`, `TC-04_Pass.png` |

Total durasi eksekusi: **1 menit 19 detik** (`1,3152 Minutes`). **4 dari 4 skenario LULUS (100% Pass)** dan seluruh unit test existing (`ApotekFirdanFarma.Tests`) tetap lulus tanpa regresi.

---

## 6. Analisis Kegagalan dan Perbaikan

Selama pengembangan dan eksekusi suite, terjadi **tiga kegagalan nyata** yang seluruhnya dianalisis hingga akar penyebabnya dan diperbaiki pada script otomasi **tanpa mengubah assertion** maupun logika bisnis SUT:

### 6.1 Kegagalan 1 — Deadlock UIA3 `Invoke()` pada Dialog Modal WinForms (`TC-02`, Run 1)
- **Gejala:** `TC-01` lulus dalam 12 detik, namun `TC-02` menggantung >60 detik saat mengklik tombol `BtnMedicineStockIn`, dan pada Run 1b baik `TC-02` maupun `TC-03` timeout dengan pesan `Window dengan AutomationId 'StockInForm' tidak muncul dalam batas waktu` serta `Dialog dengan judul 'Checkout Transaksi' tidak muncul`.
- **Akar Masalah (Confirmed Cause):** Pada WinForms, `Button.Invoke()` (UIA `InvokePattern` lewat COM RPC) memblokir UIA provider pada UI thread aplikasi selama event handler tombol masih berada di dalam `Form.ShowDialog()` atau `MessageBox.Show()`. Akibatnya, dialog modal sebenarnya sudah terbuka (terlihat dari log `Application failed to exit`), tetapi seluruh query UIA berikutnya (`GetAllTopLevelWindows` / `ModalWindows`) terblokir sampai timeout COM 60 detik.
- **Perbaikan:** Mengganti pemanggilan UIA `Invoke()` untuk tombol pembuka modal menjadi helper `InvokeButtonAsync()` berbasis Win32 `PostMessage` (`WM_LBUTTONDOWN` + `WM_LBUTTONUP` untuk tombol `FlatStyle.Flat`, dan `BM_CLICK` untuk tombol `MessageBox` Win32) yang bersifat *non-blocking*, serta mengenumerasi seluruh jendela proses dari desktop UIA (`Automation.GetDesktop().FindAllChildren(Cf.ByProcessId(App.ProcessId))`).

### 6.2 Kegagalan 2 — Screenshot Hitam dari `Capture.Element` / `BitBlt` (Run 1)
- **Gejala:** File `TC-01_Feature.png` (5,8 KB) dan `TC-02_Fail.png` (6,8 KB) pada run awal tampil hitam penuh.
- **Akar Masalah:** `FlaUI.Core.Capturing.Capture` menggunakan `BitBlt` dari Desktop DC, yang menghasilkan gambar hitam apabila permukaan layar sedang tidak aktif / terkunci atau terhalang komposisi DWM.
- **Perbaikan:** Mengimplementasikan `TryCaptureWindowWithPrintWindow` menggunakan Win32 `PrintWindow(hwnd, hdc, PW_RENDERFULLCONTENT)` pada `UiTestBase.CaptureScreenshot()`, sehingga setiap form WinForms dan dialog `MessageBox` dirender langsung ke PNG secara tajam dan konsisten.

### 6.3 Kegagalan 3 — Input `NumericUpDown` Memicu `Form.AcceptButton` di `CheckoutDialog` (`TC-03` & `TC-04`, Run 2)
- **Gejala:** Setelah perbaikan 6.1 & 6.2, `TC-01` (9 s) dan `TC-02` (25 s) lulus, namun `TC-03` gagal pada baris `SetNumericUpDown(checkoutDialog, "NumCheckoutCashPaid", "20000")` dengan error `Kontrol dengan AutomationId 'NumCheckoutCashPaid' tidak ditemukan`, dan `TC-04` gagal mencari `LblCheckoutChange` (bukti tersimpan di `Evidence/TC-03_Fail_Run1_AcceptButton.png`).
- **Akar Masalah:** `CheckoutDialog` menetapkan `AcceptButton = ok` (`Simpan Transaksi`). Helper `SetNumericUpDown` sebelumnya mengirim `VK_RETURN` (Enter) untuk memicu `ValueChanged`, sehingga setelah mengisi `NumCheckoutDiscount`, tombol `AcceptButton` langsung terpencet dan menutup `CheckoutDialog` sebelum field berikutnya sempat diisi.
- **Perbaikan:** Mengganti pengiriman `VK_RETURN` di `SetNumericUpDown` dengan `WM_KILLFOCUS` diikuti `VK_TAB`, agar WinForms `NumericUpDown` memvalidasi nilai dan memicu `ValueChanged` tanpa pernah memicu `AcceptButton`.
- **Hasil Verifikasi (Run 3):** Seluruh **4 dari 4 test case lulus bersih** dalam 1 menit 19 detik tanpa proses menggantung. **Tidak ditemukan bug pada SUT** (seluruh kegagalan berasal dari teknik interaksi script UI Automation WinForms).

---

## 7. Perbandingan Manual dan Otomatis

| Aspek | Pengujian Manual | Pengujian Terotomasi (FlaUI + NUnit) |
| :--- | :--- | :--- |
| **Waktu eksekusi awal** | ± 5–7 menit untuk menjalankan 4 skenario & reset DB manual | ± 35 menit untuk audit locator, setup project, seed DB, dan debugging interaksi modal WinForms |
| **Waktu rerun (regresi)** | ± 5–7 menit setiap pengulangan | **~1 menit 19 detik** sekali perintah `dotnet test` |
| **Konsistensi & Isolasi** | Rentan lupa reset DB atau salah ketik nominal diskon/bayar | 100% konsisten — `[SetUp]` selalu menyalin `clean_firdan_farma.db` bersih sebelum tiap tes |
| **Bukti Pengujian** | Harus screenshot manual per dialog & catat hasil | Screenshot otomatis (`<TestID>_Feature*.png` & `<TestID>_Pass/Fail.png`) + log durasi per tes |
| **Kebutuhan Pemeliharaan** | Minim, cukup perbarui langkah di dokumen | Perlu pembaruan bila `AutomationId` kontrol, teks pesan validasi, atau alur dialog berubah |

---

## 8. Kesimpulan dan Rekomendasi

Suite pengujian terotomasi berbasis **FlaUI.UIA3** dan **NUnit** pada project `ApotekFirdanFarma.UITests` berhasil memvalidasi 4 alur kritikal aplikasi **Apotek Firdan Farma** (Login RBAC Super Admin, Stok Masuk Mode Tunggal, Penjualan Kasir Tunai dengan Diskon & Kembalian, serta Penolakan Pembayaran Tunai Kurang) dengan hasil **4/4 Pass (100%)** dalam kondisi database terisolasi yang dapat diulang (*repeatable*).

**Rekomendasi & Langkah Selanjutnya:**
1. Tambahkan skenario role `KARYAWAN` (`apotek01`) untuk memverifikasi secara otomatis bahwa menu admin (`Pengguna`, `Stok Opname`, `Backup`) tersembunyi (RBAC negatif).
2. Tambahkan skenario `Stok Masuk` mode `Batch (Faktur)` termasuk validasi penolakan nomor faktur duplikat dan skenario `Pembatalan Transaksi`.
3. **Untuk pengumpulan ILAB Modul 5:** Rekam layar penuh (*end-to-end*) saat menjalankan perintah `dotnet test ApotekFirdanFarma.UITests\ApotekFirdanFarma.UITests.csproj --logger "console;verbosity=detailed"`, unggah ke YouTube (*unlisted*), lalu lengkapi bagian Identitas Pengujian (Nama/NIM, tautan Google Drive, tautan YouTube, tautan Repository) sebelum diunggah ke ILAB paling lambat H-1 Lab Session.
