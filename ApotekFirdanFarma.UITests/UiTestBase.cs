using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Imaging;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using FlaUI.Core;
using FlaUI.Core.AutomationElements;
using FlaUI.Core.Capturing;
using FlaUI.Core.Conditions;
using FlaUI.Core.Definitions;
using FlaUI.Core.Input;
using FlaUI.Core.Tools;
using FlaUI.Core.WindowsAPI;
using FlaUI.UIA3;
using NUnit.Framework;
using NUnit.Framework.Interfaces;

namespace ApotekFirdanFarma.UITests
{
    public abstract class UiTestBase
    {
        protected static readonly TimeSpan DefaultTimeout = TimeSpan.FromSeconds(10);
        protected static readonly TimeSpan RetryInterval = TimeSpan.FromMilliseconds(150);

        private const uint PW_RENDERFULLCONTENT = 0x00000002;
        private const uint WM_KILLFOCUS = 0x0008;
        private const uint WM_KEYDOWN = 0x0100;
        private const uint WM_KEYUP = 0x0101;
        private const uint WM_LBUTTONDOWN = 0x0201;
        private const uint WM_LBUTTONUP = 0x0202;
        private const uint BM_CLICK = 0x00F5;
        private const int VK_TAB = 0x09;
        private const int MK_LBUTTON = 0x0001;

        [DllImport("user32.dll", SetLastError = true)]
        private static extern bool PrintWindow(IntPtr hwnd, IntPtr hdcBlt, uint nFlags);

        [DllImport("user32.dll", SetLastError = true)]
        private static extern bool GetWindowRect(IntPtr hwnd, out RECT lpRect);

        [DllImport("user32.dll", SetLastError = true)]
        private static extern bool PostMessage(IntPtr hWnd, uint msg, IntPtr wParam, IntPtr lParam);

        [StructLayout(LayoutKind.Sequential)]
        private struct RECT
        {
            public int Left;
            public int Top;
            public int Right;
            public int Bottom;
        }

        protected Application App { get; private set; }
        protected UIA3Automation Automation { get; private set; }
        protected ConditionFactory Cf => Automation.ConditionFactory;
        protected string EvidenceDirectory { get; private set; }
        protected string CurrentTestId { get; private set; }
        protected string ActiveTestDataDir { get; private set; }

        private static string RepoRoot
        {
            get
            {
                var dir = new DirectoryInfo(TestContext.CurrentContext.TestDirectory);
                while (dir != null && !File.Exists(Path.Combine(dir.FullName, "ApotekFirdanFarma.csproj")))
                {
                    dir = dir.Parent;
                }

                if (dir == null)
                {
                    throw new DirectoryNotFoundException("Tidak dapat menemukan root repository (ApotekFirdanFarma.csproj).");
                }

                return dir.FullName;
            }
        }

        private static string AppExePath => Path.Combine(RepoRoot, "bin", "Debug", "net48", "ApotekFirdanFarma.exe");
        private static string CleanDbSourcePath => Path.Combine(RepoRoot, "ApotekFirdanFarma.UITests", "TestData", "clean_firdan_farma.db");

        [SetUp]
        public void BaseSetUp()
        {
            CurrentTestId = ExtractTestId(TestContext.CurrentContext.Test.Name);
            EvidenceDirectory = Path.Combine(RepoRoot, "ApotekFirdanFarma.UITests", "Evidence");
            Directory.CreateDirectory(EvidenceDirectory);

            Assert.That(File.Exists(AppExePath), Is.True, $"Executable tidak ditemukan: {AppExePath}. Build project utama terlebih dahulu.");
            Assert.That(File.Exists(CleanDbSourcePath), Is.True, $"Database bersih tidak ditemukan: {CleanDbSourcePath}.");

            // Clean State & Isolation:
            // Reset database SQLite pada direktori kerja terisolasi dengan menyalin clean_firdan_farma.db sebelum tiap tes.
            ActiveTestDataDir = Path.Combine(RepoRoot, "ApotekFirdanFarma.UITests", "TestRunData", CurrentTestId);
            if (Directory.Exists(ActiveTestDataDir))
            {
                Directory.Delete(ActiveTestDataDir, true);
            }
            Directory.CreateDirectory(ActiveTestDataDir);

            var activeDbPath = Path.Combine(ActiveTestDataDir, "firdan_farma.db");
            File.Copy(CleanDbSourcePath, activeDbPath, overwrite: true);

            Automation = new UIA3Automation();

            var psi = new ProcessStartInfo(AppExePath)
            {
                WorkingDirectory = Path.GetDirectoryName(AppExePath),
                UseShellExecute = false
            };
            psi.EnvironmentVariables["FIRDAN_FARMA_DATA_DIR"] = ActiveTestDataDir;

            App = Application.Launch(psi);
            Wait.UntilInputIsProcessed(TimeSpan.FromMilliseconds(200));
        }

        [TearDown]
        public void BaseTearDown()
        {
            try
            {
                var outcome = TestContext.CurrentContext.Result.Outcome.Status == TestStatus.Passed ? "Pass" : "Fail";
                var statusFile = $"{CurrentTestId}_{outcome}.png";
                var activeWindow = GetAppWindows().FirstOrDefault();
                CaptureScreenshot(statusFile, activeWindow);
            }
            catch (Exception ex)
            {
                TestContext.Progress.WriteLine($"[WARN] Gagal mengambil screenshot TearDown: {ex.Message}");
            }
            finally
            {
                CloseApplicationCleanly();
                Automation?.Dispose();
                Automation = null;
            }
        }

        protected List<Window> GetAppWindows()
        {
            var result = new List<Window>();
            if (App == null || Automation == null || App.HasExited) return result;

            try
            {
                var topLevel = Automation.GetDesktop()
                    .FindAllChildren(Cf.ByProcessId(App.ProcessId))
                    .Select(e => e.AsWindow())
                    .Where(w => w != null)
                    .ToList();

                foreach (var w in topLevel)
                {
                    result.Add(w);
                    try
                    {
                        foreach (var modal in w.ModalWindows)
                        {
                            if (modal != null && !result.Any(x => x.Properties.NativeWindowHandle.ValueOrDefault == modal.Properties.NativeWindowHandle.ValueOrDefault))
                            {
                                result.Add(modal);
                            }
                        }
                    }
                    catch
                    {
                        // Abaikan jika modal sudah tertutup saat enumerasi
                    }
                }
            }
            catch
            {
                // Abaikan transient UIA error saat window berpindah
            }

            return result;
        }

        protected void CaptureScreenshot(string fileName, AutomationElement targetElement = null)
        {
            var fullPath = Path.Combine(EvidenceDirectory, fileName);

            var hwnd = IntPtr.Zero;
            if (targetElement != null)
            {
                try { hwnd = targetElement.Properties.NativeWindowHandle.ValueOrDefault; }
                catch { hwnd = IntPtr.Zero; }
            }

            if (hwnd == IntPtr.Zero)
            {
                var top = GetAppWindows().FirstOrDefault();
                if (top != null)
                {
                    try { hwnd = top.Properties.NativeWindowHandle.ValueOrDefault; }
                    catch { hwnd = IntPtr.Zero; }
                }
            }

            if (hwnd != IntPtr.Zero && TryCaptureWindowWithPrintWindow(hwnd, fullPath))
            {
                TestContext.AddTestAttachment(fullPath, fileName);
                return;
            }

            using var image = targetElement != null
                ? Capture.Element(targetElement)
                : Capture.Screen();
            image.ToFile(fullPath);
            TestContext.AddTestAttachment(fullPath, fileName);
        }

        private static bool TryCaptureWindowWithPrintWindow(IntPtr hwnd, string fullPath)
        {
            if (!GetWindowRect(hwnd, out var rect)) return false;
            var width = rect.Right - rect.Left;
            var height = rect.Bottom - rect.Top;
            if (width <= 0 || height <= 0) return false;

            using var bmp = new Bitmap(width, height, PixelFormat.Format32bppArgb);
            using (var gfx = Graphics.FromImage(bmp))
            {
                var hdc = gfx.GetHdc();
                try
                {
                    var ok = PrintWindow(hwnd, hdc, PW_RENDERFULLCONTENT);
                    if (!ok) ok = PrintWindow(hwnd, hdc, 0);
                    if (!ok) return false;
                }
                finally
                {
                    gfx.ReleaseHdc(hdc);
                }
            }

            bmp.Save(fullPath, ImageFormat.Png);
            return true;
        }

        protected void InvokeButtonAsync(Button button, bool useBmClick = false)
        {
            // Pada WinForms, UIA InvokePattern (COM RPC) memblokir UIA provider apabila
            // handler tombol membuka modal Form.ShowDialog() atau MessageBox.Show().
            // Mengirim pesan klik via Win32 PostMessage bersifat non-blocking sehingga
            // dialog modal langsung terbaca oleh UIA3 tanpa deadlock.
            var hwnd = button.Properties.NativeWindowHandle.ValueOrDefault;
            if (hwnd != IntPtr.Zero)
            {
                if (useBmClick)
                {
                    PostMessage(hwnd, BM_CLICK, IntPtr.Zero, IntPtr.Zero);
                }
                else
                {
                    var lParam = (IntPtr)((5 << 16) | 5); // koordinat lokal (5, 5) di dalam tombol
                    PostMessage(hwnd, WM_LBUTTONDOWN, (IntPtr)MK_LBUTTON, lParam);
                    PostMessage(hwnd, WM_LBUTTONUP, IntPtr.Zero, lParam);
                }
                Wait.UntilInputIsProcessed(TimeSpan.FromMilliseconds(150));
                return;
            }

            button.Invoke();
            Wait.UntilInputIsProcessed(TimeSpan.FromMilliseconds(150));
        }

        protected Window WaitForWindowByAutomationId(string automationId, TimeSpan? timeout = null)
        {
            var result = Retry.WhileNull(
                () => GetAppWindows().FirstOrDefault(w =>
                    string.Equals(w.AutomationId, automationId, StringComparison.OrdinalIgnoreCase)),
                timeout ?? DefaultTimeout,
                RetryInterval);

            Assert.That(result.Result, Is.Not.Null, $"Window dengan AutomationId '{automationId}' tidak muncul dalam batas waktu.");
            Wait.UntilResponsive(result.Result, timeout ?? DefaultTimeout);
            return result.Result;
        }

        protected Window WaitForDialog(Window parentWindow, string expectedTitle, TimeSpan? timeout = null)
        {
            var result = Retry.WhileNull(
                () =>
                {
                    try
                    {
                        if (parentWindow != null)
                        {
                            var modal = parentWindow.ModalWindows.FirstOrDefault(m =>
                                string.Equals(m.Title, expectedTitle, StringComparison.OrdinalIgnoreCase));
                            if (modal != null) return modal;
                        }
                    }
                    catch
                    {
                        // Lanjut cek top-level windows milik proses aplikasi
                    }

                    return GetAppWindows().FirstOrDefault(w =>
                        string.Equals(w.Title, expectedTitle, StringComparison.OrdinalIgnoreCase));
                },
                timeout ?? DefaultTimeout,
                RetryInterval);

            Assert.That(result.Result, Is.Not.Null, $"Dialog dengan judul '{expectedTitle}' tidak muncul.");
            Wait.UntilResponsive(result.Result, timeout ?? DefaultTimeout);
            return result.Result;
        }

        protected AutomationElement WaitForElement(AutomationElement root, string automationId, TimeSpan? timeout = null)
        {
            var result = Retry.WhileNull(
                () =>
                {
                    try
                    {
                        return root.FindFirstDescendant(Cf.ByAutomationId(automationId));
                    }
                    catch
                    {
                        return null;
                    }
                },
                timeout ?? DefaultTimeout,
                RetryInterval);

            Assert.That(result.Result, Is.Not.Null, $"Kontrol dengan AutomationId '{automationId}' tidak ditemukan.");
            return result.Result;
        }

        protected void SetTextBox(AutomationElement root, string automationId, string value)
        {
            var el = WaitForElement(root, automationId);
            Wait.UntilResponsive(el, DefaultTimeout);
            var tb = el.AsTextBox();
            if (tb.Patterns.Value.IsSupported)
            {
                tb.Patterns.Value.Pattern.SetValue(value);
            }
            else
            {
                tb.Focus();
                tb.Enter(value);
            }
            Wait.UntilInputIsProcessed(TimeSpan.FromMilliseconds(100));
        }

        protected void SetNumericUpDown(AutomationElement root, string automationId, string value)
        {
            var spinner = WaitForElement(root, automationId);

            if (spinner.Patterns.RangeValue.IsSupported && double.TryParse(value, out var numericValue))
            {
                spinner.Patterns.RangeValue.Pattern.SetValue(numericValue);
                Wait.UntilInputIsProcessed(TimeSpan.FromMilliseconds(150));
                return;
            }

            var edit = Retry.WhileNull(
                () => spinner.FindFirstDescendant(Cf.ByControlType(ControlType.Edit)),
                DefaultTimeout,
                RetryInterval).Result;

            Assert.That(edit, Is.Not.Null, $"Inner Edit pada NumericUpDown '{automationId}' tidak ditemukan.");

            if (edit.Patterns.Value.IsSupported)
            {
                edit.Patterns.Value.Pattern.SetValue(value);
                var editHwnd = edit.Properties.NativeWindowHandle.ValueOrDefault;
                if (editHwnd != IntPtr.Zero)
                {
                    // Kirim WM_KILLFOCUS + TAB (bukan Enter) agar WinForms NumericUpDown memvalidasi
                    // nilai & memicu ValueChanged tanpa tidak sengaja memicu Form.AcceptButton.
                    PostMessage(editHwnd, WM_KILLFOCUS, IntPtr.Zero, IntPtr.Zero);
                    PostMessage(editHwnd, WM_KEYDOWN, (IntPtr)VK_TAB, IntPtr.Zero);
                    PostMessage(editHwnd, WM_KEYUP, (IntPtr)VK_TAB, IntPtr.Zero);
                }
                Wait.UntilInputIsProcessed(TimeSpan.FromMilliseconds(150));
                return;
            }

            edit.Focus();
            Wait.UntilInputIsProcessed(TimeSpan.FromMilliseconds(100));
            using (Keyboard.Pressing(VirtualKeyShort.CONTROL))
            {
                Keyboard.Type(VirtualKeyShort.KEY_A);
            }
            Keyboard.Type(value);
            Keyboard.Type(VirtualKeyShort.TAB);
            Wait.UntilInputIsProcessed(TimeSpan.FromMilliseconds(150));
        }

        protected string ReadMessageBoxText(Window dialog)
        {
            // Win32 MessageBox menyimpan pesan utama pada kontrol Static dengan AutomationId "65535"
            var staticText = dialog.FindFirstDescendant(Cf.ByAutomationId("65535"))
                ?? dialog.FindAllDescendants(Cf.ByControlType(ControlType.Text))
                    .OrderByDescending(t => (t.Name ?? string.Empty).Length)
                    .FirstOrDefault();

            return staticText?.Name ?? string.Empty;
        }

        protected void ClickMessageBoxButton(Window dialog, string preferredButton)
        {
            // Mapping AutomationId standar Win32 MessageBox (independen dari bahasa OS):
            // OK = "2" (atau "1" pada OKCancel), Yes = "6", No = "7"
            var candidateIds = preferredButton.ToUpperInvariant() switch
            {
                "YES" => new[] { "6" },
                "NO" => new[] { "7" },
                "OK" => new[] { "2", "1" },
                _ => Array.Empty<string>()
            };

            var candidateNames = preferredButton.ToUpperInvariant() switch
            {
                "YES" => new[] { "Yes", "Ya" },
                "NO" => new[] { "No", "Tidak" },
                "OK" => new[] { "OK" },
                _ => new[] { preferredButton }
            };

            Button btn = null;
            foreach (var id in candidateIds)
            {
                btn = dialog.FindFirstDescendant(Cf.ByControlType(ControlType.Button).And(Cf.ByAutomationId(id)))?.AsButton();
                if (btn != null) break;
            }

            if (btn == null)
            {
                foreach (var name in candidateNames)
                {
                    btn = dialog.FindFirstDescendant(Cf.ByControlType(ControlType.Button).And(Cf.ByName(name)))?.AsButton();
                    if (btn != null) break;
                }
            }

            Assert.That(btn, Is.Not.Null, $"Tombol '{preferredButton}' pada dialog '{dialog.Title}' tidak ditemukan.");
            InvokeButtonAsync(btn, useBmClick: true);
        }

        protected Window LoginAs(string username, string password)
        {
            var loginWindow = WaitForWindowByAutomationId("LoginForm");
            SetTextBox(loginWindow, "TxtLoginUsername", username);
            SetTextBox(loginWindow, "TxtLoginPassword", password);
            InvokeButtonAsync(WaitForElement(loginWindow, "BtnLoginSubmit").AsButton(), useBmClick: true);

            return WaitForWindowByAutomationId("MainForm");
        }

        private void CloseApplicationCleanly()
        {
            if (App == null) return;

            try
            {
                if (!App.HasExited)
                {
                    App.Close();
                    var exited = Retry.WhileFalse(() => App.HasExited, TimeSpan.FromSeconds(3), RetryInterval).Result;
                    if (!exited)
                    {
                        App.Kill();
                    }
                }
            }
            catch
            {
                try
                {
                    if (!App.HasExited) App.Kill();
                }
                catch
                {
                    // Ignore cleanup error if process already terminated
                }
            }
            finally
            {
                App.Dispose();
                App = null;
            }
        }

        private static string ExtractTestId(string testName)
        {
            // Mengubah nama metode "TC_01_01_..." menjadi "TC-01"
            var parts = testName.Split('_');
            if (parts.Length >= 2 && parts[0].Equals("TC", StringComparison.OrdinalIgnoreCase))
            {
                return $"TC-{parts[1]}";
            }
            return testName;
        }
    }
}
