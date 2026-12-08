// ============================================================================
// SUITE ID     : AUTO-FIRDANFARMA-DESKTOP-MOD5
// APLIKASI     : Apotek Firdan Farma (Desktop C# WinForms + SQLite Offline)
// TOOL         : FlaUI.UIA3 + NUnit (.NET Test Runner)
//
// TUJUAN
//   Mengotomasi pengujian End-to-End (E2E) pada 4 alur kritikal aplikasi
//   Apotek Firdan Farma (3 jalur positif + 1 jalur validasi negatif) dengan
//   isolasi database SQLite bersih dan bukti screenshot otomatis.
//
// PRASYARAT
//   1. Project utama ApotekFirdanFarma sudah dibuild:
//      bin\Debug\net48\ApotekFirdanFarma.exe
//   2. Database baseline bersih tersedia di:
//      ApotekFirdanFarma.UITests\TestData\clean_firdan_farma.db
//   3. Layar desktop aktif (tidak terkunci) saat eksekusi UI Automation.
//
// DAFTAR SKENARIO & DATA UJI
//   - TC-01 (MANUAL_TESTS.md #1):
//     Aktor: Super Admin | Data Uji: username="alfian", password="alfian"
//     Ekspektasi: MainForm terbuka pada halaman "Beranda", menampilkan role
//     "SUPER_ADMIN", dan menu eksklusif admin ("Pengguna", "Stok Opname", "Backup").
//   - TC-02 (MANUAL_TESTS.md #4):
//     Aktor: Super Admin | Data Uji: obat="ADEMSARI" (SISA awal 10), mode=Tunggal,
//     qty=5, batch="BATCH-UI-01"
//     Ekspektasi: Dialog sukses tampil; setelah kembali ke tab Obat, stok
//     ADEMSARI berubah menjadi MSK=5 dan SISA=15.
//   - TC-03 (MANUAL_TESTS.md #4 & #6, MODUL_3_PRELAB.md TC-EP-02):
//     Aktor: Kasir/Super Admin | Data Uji: obat="ADEMSARI" (harga Rp 4.000, stok 10),
//     qty=5 (subtotal Rp 20.000), diskon=2000, metode=TUNAI, bayar=20000
//     Ekspektasi: Total akhir Rp 18.000, kembalian Rp 2.000, kode transaksi T1,
//     keranjang kosong (Rp 0), dan stok jual ADEMSARI berkurang menjadi 5 SACH.
//   - TC-04 (MODUL_3_PRELAB.md TC-EP-04 / OUT-07 — Jalur Negatif):
//     Aktor: Kasir/Super Admin | Data Uji: obat="ADEMSARI", qty=5 (subtotal Rp 20.000),
//     diskon=0, metode=TUNAI, bayar=10000 (kurang Rp 10.000)
//     Ekspektasi: Label kembalian tampil "Kurang Rp 10.000", klik Simpan ditolak
//     dengan peringatan "Uang bayar kurang dari total belanja.", keranjang tetap
//     Rp 20.000, dan stok ADEMSARI tidak berkurang (tetap 10 SACH).
//
// CARA JALANKAN
//   dotnet test ApotekFirdanFarma.UITests\ApotekFirdanFarma.UITests.csproj --logger "console;verbosity=detailed"
// ============================================================================

using System;
using System.Linq;
using FlaUI.Core.AutomationElements;
using FlaUI.Core.Definitions;
using FlaUI.Core.Tools;
using NUnit.Framework;

namespace ApotekFirdanFarma.UITests
{
    [TestFixture]
    [Apartment(System.Threading.ApartmentState.STA)]
    public class FirdanFarmaE2ETests : UiTestBase
    {
        [Test, Order(1)]
        public void TC_01_01_Login_SuperAdmin_Berhasil_Masuk_Dan_Menu_RBAC_Tampil()
        {
            // Act: Login sebagai SUPER_ADMIN (alfian / alfian)
            var mainWindow = LoginAs("alfian", "alfian");

            // Assert: Judul halaman Beranda, identitas SUPER_ADMIN, dan menu khusus admin terlihat
            var pageTitle = WaitForElement(mainWindow, "LblPageTitle");
            var currentUser = WaitForElement(mainWindow, "LblCurrentUser");
            var menuPengguna = WaitForElement(mainWindow, "BtnMenuPengguna");
            var menuStokOpname = WaitForElement(mainWindow, "BtnMenuStokOpname");
            var menuBackup = WaitForElement(mainWindow, "BtnMenuBackup");

            Assert.Multiple(() =>
            {
                Assert.That(mainWindow.Title, Does.Contain("Firdan Farma"), "Judul jendela utama harus memuat nama aplikasi.");
                Assert.That(pageTitle.Name, Is.EqualTo("Beranda"), "Halaman awal setelah login harus Beranda.");
                Assert.That(currentUser.Name, Does.Contain("Alfian"), "Nama tampilan pengguna harus Alfian.");
                Assert.That(currentUser.Name, Does.Contain("SUPER_ADMIN"), "Role pengguna harus SUPER_ADMIN.");
                Assert.That(menuPengguna.IsOffscreen, Is.False, "Menu Pengguna wajib tampil untuk SUPER_ADMIN.");
                Assert.That(menuStokOpname.IsOffscreen, Is.False, "Menu Stok Opname wajib tampil untuk SUPER_ADMIN.");
                Assert.That(menuBackup.IsOffscreen, Is.False, "Menu Backup wajib tampil untuk SUPER_ADMIN.");
            });

            CaptureScreenshot("TC-01_Feature.png", mainWindow);
        }

        [Test, Order(2)]
        public void TC_02_02_StokMasuk_Mode_Tunggal_Menambah_Stok_Obat()
        {
            // Arrange: Login lalu navigasi ke menu Obat
            var mainWindow = LoginAs("alfian", "alfian");
            WaitForElement(mainWindow, "BtnMenuObat").AsButton().Invoke();

            var pageTitle = WaitForElement(mainWindow, "LblPageTitle");
            Retry.WhileFalse(() => pageTitle.Name == "Obat", DefaultTimeout, RetryInterval);

            // Act: Buka form Stok Masuk -> pilih mode Tunggal -> pilih ADEMSARI -> isi Qty=5 & Batch
            InvokeButtonAsync(WaitForElement(mainWindow, "BtnMedicineStockIn").AsButton());
            var stockInWindow = WaitForWindowByAutomationId("StockInForm");

            WaitForElement(stockInWindow, "BtnPurchaseModeSingle").AsButton().Invoke();
            SetTextBox(stockInWindow, "TxtPurchaseMedicineSearch", "ADEMSARI");

            var selectedInfo = WaitForElement(stockInWindow, "LblPurchaseSelectedMedicineInfo");
            var medicineSelected = Retry.WhileFalse(
                () => selectedInfo.Name.Contains("ADEMSARI") && selectedInfo.Name.Contains("10 SACH"),
                DefaultTimeout,
                RetryInterval).Result;
            Assert.That(medicineSelected, Is.True, $"Info obat ADEMSARI stok awal 10 tidak muncul. Aktual: '{selectedInfo.Name}'");

            SetNumericUpDown(stockInWindow, "NumPurchaseQty", "5");
            SetTextBox(stockInWindow, "TxtPurchaseBatch", "BATCH-UI-01");

            InvokeButtonAsync(WaitForElement(stockInWindow, "BtnPurchaseSave").AsButton());

            // Konfirmasi penyimpanan stok masuk
            var confirmDialog = WaitForDialog(stockInWindow, "Konfirmasi");
            var confirmText = ReadMessageBoxText(confirmDialog);
            Assert.That(confirmText, Does.Contain("Jumlah item: 1"), "Dialog konfirmasi harus menampilkan 1 item.");
            ClickMessageBoxButton(confirmDialog, "Yes");

            // Validasi dialog berhasil
            var successDialog = WaitForDialog(stockInWindow, "Berhasil");
            var successText = ReadMessageBoxText(successDialog);
            Assert.That(successText, Does.Contain("Stok masuk berhasil disimpan"), "Pesan berhasil stok masuk harus tampil.");
            CaptureScreenshot("TC-02_Feature_Dialog.png", successDialog);
            ClickMessageBoxButton(successDialog, "OK");

            // Tutup form Stok Masuk agar MedicinePanel melakukan Reload()
            stockInWindow.Close();
            Retry.WhileFalse(() => stockInWindow.IsAvailable == false, TimeSpan.FromSeconds(5), RetryInterval);

            // Assert: Cari ADEMSARI di GridMedicines dan pastikan MSK = 5, SISA = 15
            SetTextBox(mainWindow, "TxtMedicineSearch", "ADEMSARI");
            var grid = WaitForElement(mainWindow, "GridMedicines").AsDataGridView();

            string actualName = null;
            string actualMsk = null;
            string actualSisa = null;

            var updated = Retry.WhileFalse(() =>
            {
                try
                {
                    var rows = grid.Rows;
                    if (rows == null || rows.Length == 0) return false;
                    var cells = rows[0].Cells;
                    actualName = FindCellValue(cells, "Nama Barang");
                    actualMsk = FindCellValue(cells, "MSK");
                    actualSisa = FindCellValue(cells, "SISA");
                    return actualName == "ADEMSARI" && actualMsk == "5" && actualSisa == "15";
                }
                catch
                {
                    return false;
                }
            }, DefaultTimeout, RetryInterval).Result;

            CaptureScreenshot("TC-02_Feature.png", mainWindow);

            Assert.Multiple(() =>
            {
                Assert.That(updated, Is.True, $"Stok ADEMSARI di grid belum terbarui. Aktual: Nama='{actualName}', MSK='{actualMsk}', SISA='{actualSisa}'.");
                Assert.That(actualName, Is.EqualTo("ADEMSARI"));
                Assert.That(actualMsk, Is.EqualTo("5"));
                Assert.That(actualSisa, Is.EqualTo("15"));
            });
        }

        [Test, Order(3)]
        public void TC_03_03_Penjualan_Kasir_Tunai_Dengan_Diskon_Dan_Kembalian()
        {
            // Arrange: Login lalu navigasi ke menu Penjualan
            var mainWindow = LoginAs("alfian", "alfian");
            WaitForElement(mainWindow, "BtnMenuPenjualan").AsButton().Invoke();

            var pageTitle = WaitForElement(mainWindow, "LblPageTitle");
            Retry.WhileFalse(() => pageTitle.Name == "Penjualan", DefaultTimeout, RetryInterval);

            // Act: Cari ADEMSARI, masukkan Qty = 5 ke keranjang (5 x Rp 4.000 = Rp 20.000)
            SetTextBox(mainWindow, "TxtSaleSearch", "ADEMSARI");
            var detailLabel = WaitForElement(mainWindow, "LblSaleSelectedMedicine");
            var foundMedicine = Retry.WhileFalse(
                () => detailLabel.Name.Contains("Nama: ADEMSARI") && detailLabel.Name.Contains("Stok jual: 10 SACH"),
                DefaultTimeout,
                RetryInterval).Result;
            Assert.That(foundMedicine, Is.True, $"Detail obat ADEMSARI stok 10 tidak muncul. Aktual: '{detailLabel.Name}'");

            SetNumericUpDown(mainWindow, "NumSaleQty", "5");
            WaitForElement(mainWindow, "BtnSaleAddToCart").AsButton().Invoke();

            var grandTotalLabel = WaitForElement(mainWindow, "LblSaleGrandTotal");
            var cartUpdated = Retry.WhileFalse(() => grandTotalLabel.Name == "Rp 20.000", DefaultTimeout, RetryInterval).Result;
            Assert.That(cartUpdated, Is.True, $"Total belanja keranjang harus Rp 20.000. Aktual: '{grandTotalLabel.Name}'");

            // Buka CheckoutDialog -> isi Diskon = 2000, Uang Bayar = 20000
            InvokeButtonAsync(WaitForElement(mainWindow, "BtnSaleCheckout").AsButton());
            var checkoutDialog = WaitForDialog(mainWindow, "Checkout Transaksi");

            SetNumericUpDown(checkoutDialog, "NumCheckoutDiscount", "2000");
            SetNumericUpDown(checkoutDialog, "NumCheckoutCashPaid", "20000");

            var checkoutTotal = WaitForElement(checkoutDialog, "LblCheckoutGrandTotal");
            var checkoutChange = WaitForElement(checkoutDialog, "LblCheckoutChange");

            var totalsReady = Retry.WhileFalse(
                () => checkoutTotal.Name == "Rp 18.000" && checkoutChange.Name == "Rp 2.000",
                DefaultTimeout,
                RetryInterval).Result;

            Assert.Multiple(() =>
            {
                Assert.That(totalsReady, Is.True, "Perhitungan Total Akhir & Kembalian di CheckoutDialog belum sesuai.");
                Assert.That(checkoutTotal.Name, Is.EqualTo("Rp 18.000"), "Total Akhir harus Rp 18.000 (20.000 - 2.000).");
                Assert.That(checkoutChange.Name, Is.EqualTo("Rp 2.000"), "Kembalian harus Rp 2.000 (20.000 - 18.000).");
            });

            CaptureScreenshot("TC-03_Feature_Checkout.png", checkoutDialog);
            InvokeButtonAsync(WaitForElement(checkoutDialog, "BtnCheckoutSave").AsButton());

            // Assert dialog Transaksi Berhasil (Kode T1, Total Rp 18.000, Bayar Rp 20.000, Kembali Rp 2.000)
            var successDialog = WaitForDialog(mainWindow, "Transaksi Berhasil");
            var successText = ReadMessageBoxText(successDialog);
            CaptureScreenshot("TC-03_Feature_Success.png", successDialog);

            Assert.Multiple(() =>
            {
                Assert.That(successText, Does.Contain("Kode: T1"), "Kode transaksi tunai pertama periode harus T1.");
                Assert.That(successText, Does.Contain("Total: Rp 18.000"), "Total pada dialog sukses harus Rp 18.000.");
                Assert.That(successText, Does.Contain("Bayar: Rp 20.000"), "Uang bayar pada dialog sukses harus Rp 20.000.");
                Assert.That(successText, Does.Contain("Kembali: Rp 2.000"), "Kembalian pada dialog sukses harus Rp 2.000.");
            });
            ClickMessageBoxButton(successDialog, "OK");

            // Tutup konfirmasi cetak struk dengan "No" agar tidak memanggil printer fisik
            var printDialog = WaitForDialog(mainWindow, "Struk");
            ClickMessageBoxButton(printDialog, "No");

            // Assert state akhir di SalePanel: keranjang kosong (Rp 0) dan stok ADEMSARI berkurang dari 10 -> 5
            var stockReduced = Retry.WhileFalse(
                () => grandTotalLabel.Name == "Rp 0" && detailLabel.Name.Contains("Stok jual: 5 SACH"),
                DefaultTimeout,
                RetryInterval).Result;

            CaptureScreenshot("TC-03_Feature.png", mainWindow);

            Assert.Multiple(() =>
            {
                Assert.That(stockReduced, Is.True, $"State akhir pasca-checkout tidak sesuai. GrandTotal='{grandTotalLabel.Name}', Detail='{detailLabel.Name}'");
                Assert.That(grandTotalLabel.Name, Is.EqualTo("Rp 0"), "Keranjang belanja harus direset ke Rp 0.");
                Assert.That(detailLabel.Name, Does.Contain("Stok jual: 5 SACH"), "Stok jual ADEMSARI harus berkurang dari 10 menjadi 5 SACH.");
            });
        }

        [Test, Order(4)]
        public void TC_04_04_Penjualan_Kasir_Uang_Bayar_Kurang_Ditolak()
        {
            // Arrange: Login lalu navigasi ke menu Penjualan & tambahkan ADEMSARI Qty = 5 (Rp 20.000)
            var mainWindow = LoginAs("alfian", "alfian");
            WaitForElement(mainWindow, "BtnMenuPenjualan").AsButton().Invoke();

            var pageTitle = WaitForElement(mainWindow, "LblPageTitle");
            Retry.WhileFalse(() => pageTitle.Name == "Penjualan", DefaultTimeout, RetryInterval);

            SetTextBox(mainWindow, "TxtSaleSearch", "ADEMSARI");
            var detailLabel = WaitForElement(mainWindow, "LblSaleSelectedMedicine");
            Retry.WhileFalse(() => detailLabel.Name.Contains("Stok jual: 10 SACH"), DefaultTimeout, RetryInterval);

            SetNumericUpDown(mainWindow, "NumSaleQty", "5");
            WaitForElement(mainWindow, "BtnSaleAddToCart").AsButton().Invoke();

            var grandTotalLabel = WaitForElement(mainWindow, "LblSaleGrandTotal");
            Retry.WhileFalse(() => grandTotalLabel.Name == "Rp 20.000", DefaultTimeout, RetryInterval);

            // Act: Buka CheckoutDialog -> input Uang Bayar = 10000 (kurang Rp 10.000 dari Rp 20.000)
            InvokeButtonAsync(WaitForElement(mainWindow, "BtnSaleCheckout").AsButton());
            var checkoutDialog = WaitForDialog(mainWindow, "Checkout Transaksi");

            SetNumericUpDown(checkoutDialog, "NumCheckoutCashPaid", "10000");

            var checkoutChange = WaitForElement(checkoutDialog, "LblCheckoutChange");
            var shortfallShown = Retry.WhileFalse(
                () => checkoutChange.Name == "Kurang Rp 10.000",
                DefaultTimeout,
                RetryInterval).Result;
            Assert.That(shortfallShown, Is.True, $"Indikator kurang bayar harus 'Kurang Rp 10.000'. Aktual: '{checkoutChange.Name}'");

            InvokeButtonAsync(WaitForElement(checkoutDialog, "BtnCheckoutSave").AsButton());

            // Assert: Sistem menolak transaksi dengan dialog peringatan
            var warningDialog = WaitForDialog(mainWindow, "Checkout Penjualan");
            var warningText = ReadMessageBoxText(warningDialog);
            CaptureScreenshot("TC-04_Feature_Warning.png", warningDialog);

            Assert.That(warningText, Does.Contain("Uang bayar kurang dari total belanja"),
                $"Pesan penolakan tidak sesuai. Aktual: '{warningText}'");
            ClickMessageBoxButton(warningDialog, "OK");

            // Assert: Keranjang belanja tetap Rp 20.000 dan stok ADEMSARI tidak berkurang (tetap 10 SACH)
            CaptureScreenshot("TC-04_Feature.png", mainWindow);
            Assert.Multiple(() =>
            {
                Assert.That(grandTotalLabel.Name, Is.EqualTo("Rp 20.000"), "Keranjang tidak boleh terhapus saat checkout ditolak.");
                Assert.That(detailLabel.Name, Does.Contain("Stok jual: 10 SACH"), "Stok ADEMSARI tidak boleh berkurang saat transaksi ditolak.");
            });
        }

        private static string FindCellValue(DataGridViewCell[] cells, string columnHeader)
        {
            var match = cells.FirstOrDefault(c =>
                c.Name != null && c.Name.StartsWith(columnHeader + " ", StringComparison.OrdinalIgnoreCase));
            return match?.Value;
        }
    }
}
