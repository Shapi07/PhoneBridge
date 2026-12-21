using System;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Security.Cryptography;
using System.Windows.Forms;
using System.Diagnostics;
using System.Globalization;
[assembly: AssemblyTitle("PhoneBridge Setup")]
[assembly: AssemblyVersion("1.2.1.0")]
class Setup {
    const string Title = "PhoneBridge 1.2.1";
    static string Text(string en,string ru,string kk) {
        string lang=CultureInfo.CurrentUICulture.TwoLetterISOLanguageName;
        return lang=="ru"?ru:lang=="kk"?kk:en;
    }
    static void Extract(string stage) {
        using (var resource=Assembly.GetExecutingAssembly().GetManifestResourceStream("payload.zip"))
        using (var sha=SHA256.Create()) {
            string actual=BitConverter.ToString(sha.ComputeHash(resource)).Replace("-","");
            if(actual!=Payload.Hash)throw new InvalidDataException("SHA-256");
            resource.Position=0;
            using(var archive=new ZipArchive(resource,ZipArchiveMode.Read)) {
                foreach(var item in archive.Entries) {
                    if(!item.FullName.StartsWith("PhoneBridge/",StringComparison.Ordinal))throw new InvalidDataException();
                    string path=Path.GetFullPath(Path.Combine(stage,item.FullName.Substring(12)));
                    if(!path.StartsWith(stage+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase))throw new InvalidDataException();
                    Directory.CreateDirectory(Path.GetDirectoryName(path));
                    using(var src=item.Open())
                    using(var dst=new FileStream(path,FileMode.CreateNew,FileAccess.Write))src.CopyTo(dst);
                }
            }
        }
        if(!File.Exists(Path.Combine(stage,"PhoneBridge.exe")))throw new InvalidDataException();
    }
    [STAThread] static int Main(string[] args) {
        AppContext.SetSwitch("Switch.System.IO.UseLegacyPathHandling",false);
        AppContext.SetSwitch("Switch.System.IO.BlockLongPaths",false);
        bool test=args.Length==2 && args[0]=="--test-install";
        bool quiet=args.Length==1 && args[0]=="--install-current-user";
        try {
            string home=test?Path.GetFullPath(args[1]):Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"Programs","PhoneBridge");
            string dest=Path.Combine(home,"1.2.1");
            if(!test && !quiet && MessageBox.Show(Text("Install for this user and add a Start menu shortcut?","Установить для текущего пользователя и добавить ярлык в меню «Пуск»?","Осы пайдаланушы үшін орнатып, Бастау мәзіріне таңбаша қосу керек пе?")+"\n\n"+dest,Title,MessageBoxButtons.OKCancel)!=DialogResult.OK)return 0;
            if(Directory.Exists(dest))throw new IOException(Text("Already installed","Уже установлено","Орнатылған")+"\n"+dest);
            string stage=Path.Combine(home,Guid.NewGuid().ToString("N").Substring(0,12));
            Directory.CreateDirectory(stage);
            Extract(stage);
            Directory.Move(stage,dest);
            if(test)return 0;
            string exe=Path.Combine(dest,"PhoneBridge.exe");
            dynamic shell=Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
            dynamic shortcut=shell.CreateShortcut(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs),"PhoneBridge.lnk"));
            shortcut.TargetPath=exe;
            shortcut.WorkingDirectory=dest;
            shortcut.IconLocation=exe+",0";
            shortcut.Save();
            if(!quiet && MessageBox.Show(Text("Launch PhoneBridge?","Запустить PhoneBridge?","PhoneBridge іске қосылсын ба?"),Title,MessageBoxButtons.YesNo)==DialogResult.Yes)Process.Start(exe);
            return 0;
        } catch(Exception e) {
            if(test)Console.Error.WriteLine(e.ToString());
            if(!test && !quiet)MessageBox.Show(e.Message,Title,MessageBoxButtons.OK,MessageBoxIcon.Error);
            return 1;
        }
    }
}
