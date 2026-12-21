<p align="center"><img src="web/icon192.png" alt="PhoneBridge" width="88"></p>
<h1 align="center">PhoneBridge</h1>
<p align="center"><strong>Keep files on your Windows PC. Open them from your phone.</strong></p>
<p align="center"><a href="README.md">English</a> · <a href="README.kk.md">Қазақша</a> · <a href="README.ru.md">Русский</a></p>
<p align="center">Windows x64 &nbsp; · &nbsp; Python 3.12 &nbsp; · &nbsp; PySide6 + FastAPI &nbsp; · &nbsp; <a href="LICENSE">MIT</a></p>

---

Send a video to your laptop, browse an album from your phone or save a folder before a flight. PhoneBridge runs on Windows and opens in your mobile browser. Local transfers need no cloud account.

> **Which version should I use?** This guide covers the code on `main` (1.2.1 with additional fixes). The [Windows releases](https://github.com/Shapi07/PhoneBridge/releases) are older. Run from source for folder downloads, Tailscale support and deletion protection.

## Choose how to connect

| Where you are | What you need | What you can open |
| --- | --- | --- |
| At home | Both devices on the same trusted Wi-Fi | Shared files or the full library, depending on approval |
| Away on 4G or 5G | [Tailscale](https://tailscale.com/download) connected on both devices | The same library while the PC is awake |
| PC asleep or off | A folder saved to the phone beforehand | Copies in the same browser profile |

## Run on Windows

Install Python 3.12 x64 with the Windows launcher, Git and Node.js with npm. Open PowerShell in a folder where you keep projects.

```powershell
git clone https://github.com/Shapi07/PhoneBridge.git
cd PhoneBridge
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm.cmd install --prefix .tools --ignore-scripts --no-audit --no-fund @ffprobe-installer/win32-x64@5.1.0
.\.venv\Scripts\python.exe main.py
```

### Pair your phone

1. Open **Settings → Network**. Pick your Wi-Fi address or **Tailscale · 4G/5G**. Keep HTTPS on and select **Apply and restart server**.
2. Choose **Export certificate**. Transfer only the public `.cer` to your phone. Compare its SHA-256 fingerprint with the one shown on the PC before trusting it. Each address has its own certificate. Never share `private.pem`.
3. Scan the current QR code on **Dashboard**. Open the link in the browser you plan to keep using.
4. On the PC, open **Devices**. **Allow** enables uploads, text and explicitly shared downloads. **Allow storage** also lets the browser browse and download the entire selected library.

> On iPhone, [install the profile](https://support.apple.com/en-us/102400), then [enable certificate trust](https://support.apple.com/en-us/102390). Remove the profile when you stop using PhoneBridge. Do not publish QR codes or PINs, or forward port 8765 on your router.

### Keep a folder for later

In **My Storage**, open a folder and choose **Save folder offline**. This includes subfolders even when filters are active. Keep the page open until the checkmark appears. Reopen **On this phone** at the same address in the same browser. Save the folder again to include new files.

## Where your files live

| Location | Purpose |
| --- | --- |
| `%USERPROFILE%\Downloads\PhoneBridge Storage` | Default library. You can pick a different folder in Settings. |
| `%LOCALAPPDATA%\PhoneBridge\Recovery` | Automatic local copies and previous versions. Use **Recycle Bin → Open automatic backups**. |
| `%LOCALAPPDATA%\PhoneBridge\.private` | Optional encrypted vault with a separate password. Keep an independent backup. |
| Browser storage | Offline copies. Anyone using that profile can read them. Clearing site data can erase them. |

While PhoneBridge is open, it checks the library every 15 seconds when the previous scan has finished. It blocks ordinary Explorer deletion of files it has locked. Use the desktop app to rename, move or recycle them. The bin keeps items for at least 30 days. Closing the app releases the locks. Copies on the same disk cannot protect against disk failure.

Use **Devices → Forget device** to revoke a remembered browser. This does not erase downloads or offline copies. Keep an eye on disk usage as backup versions accumulate.

## Test and build

Run `.\.venv\Scripts\python.exe -m pytest -q`. To package an x64 installer and ZIP, put Python 3.12 on PATH, install the .NET Framework 4.x C# compiler and run `.\build.bat`. Look in `dist/1.2.1`. Keep the portable EXE and its `_internal` folder together.

## Contribute

[Report an issue](https://github.com/Shapi07/PhoneBridge/issues) with your Windows version, phone browser and steps to reproduce. Remove private file names, device addresses and pairing details. For pull requests, include a regression test and update both language guides.

Original PhoneBridge code is available under the [MIT License](LICENSE). See [third-party notices](THIRD_PARTY.md) before redistributing a build.
