// Averon Live USB image downloader. Windows 10/11, .NET Framework 4.7+.
using System;
using System.IO;
using System.IO.Compression;
using System.Net;
using System.Security.Cryptography;
using System.Threading;
using System.Diagnostics;
using System.Text.RegularExpressions;

internal sealed class Download {
    public const string Build = "50648201864";
    public const long Length = 3035003378L;
    public const string Digest = "f1a1e832a6980a8ae971f30ba44641dd98ef42b551a109a58e11b1193a1e37c5";
    const string Link = "https://nightly.link/fffermse/ApplecY/actions/artifacts/17376021705.zip";
    const int Chunk = 16 * 1024 * 1024;
    public const string Image = "Averon-" + Build + ".iso";
    public const string Part = "Averon-" + Build + ".zip.part";
    readonly byte[] buffer = new byte[128 * 1024];
    readonly CancellationToken token;
    readonly Action<string,long,long> report;
    readonly Stopwatch clock = Stopwatch.StartNew();
    long last = -300;
    Uri signed;
    public Download(CancellationToken token, Action<string,long,long> report) {
        this.token = token;
        this.report = report;
    }
    void Progress(string label, long done, long total) {
        if (clock.ElapsedMilliseconds - last < 240 && done > 0 && done < total) return;
        last = clock.ElapsedMilliseconds;
        report(label, done, total);
    }
    static HttpWebRequest Request(string url) {
        var req = (HttpWebRequest)WebRequest.Create(url);
        req.AllowAutoRedirect = false;
        req.UserAgent = "Averon-Download/1.0";
        req.Timeout = req.ReadWriteTimeout = 25000;
        req.Headers[HttpRequestHeader.CacheControl] = "no-cache";
        return req;
    }
    Uri Resolve() {
        var req = Request(Link);
        using (token.Register(req.Abort))
        using (var response = (HttpWebResponse)req.GetResponse()) {
            Uri uri;
            if (!Uri.TryCreate(response.Headers["Location"], UriKind.Absolute, out uri)
                    || uri.Scheme != "https" || !uri.Host.EndsWith(".blob.core.windows.net", StringComparison.OrdinalIgnoreCase))
                throw new InvalidDataException("Ссылка на сборку недоступна. Проверьте срок хранения на GitHub.");
            return uri;
        }
    }
    void Fetch(FileStream file) {
        if (signed == null) signed = Resolve();
        long first = file.Position, end = Math.Min(Length, first + Chunk) - 1;
        var req = Request(signed.AbsoluteUri);
        req.AddRange(first, end);
        using (token.Register(req.Abort))
        using (var response = (HttpWebResponse)req.GetResponse())
        using (Stream input = response.GetResponseStream()) {
            string range = "bytes " + first + "-" + end + "/" + Length;
            if ((int)response.StatusCode != 206 || response.Headers["Content-Range"] != range)
                throw new InvalidDataException("Сервер не подтвердил нужную часть архива. Докачка остановлена.");
            while (file.Position <= end) {
                token.ThrowIfCancellationRequested();
                int n;
                try { n = input.Read(buffer, 0, (int)Math.Min(buffer.Length, end+1-file.Position)); }
                catch (IOException) { throw new WebException(); }
                if (n == 0) throw new WebException();
                file.Write(buffer, 0, n);
                Progress("Скачиваем Averon", file.Position, Length);
            }
            file.Flush();
        }
    }
    void Resume(FileStream file) {
        int failures = 0;
        while (file.Position < Length) {
            token.ThrowIfCancellationRequested();
            long previous = file.Position;
            try { Fetch(file); failures = 0; }
            catch (WebException e) {
                using (var response = e.Response as HttpWebResponse) {
                    if (response != null && (int)response.StatusCode == 404)
                        throw new InvalidDataException("Сборка больше не доступна на GitHub.");
                }
                signed = null;
                token.ThrowIfCancellationRequested();
                if (file.Position > previous) failures = 0;
                if (++failures > 8) throw new IOException("Нет соединения. Прогресс сохранён. Нажмите «Продолжить» позже.");
                report("Нет связи. Повтор " + failures + " из 8", file.Position, Length);
                token.WaitHandle.WaitOne(1000 * Math.Min(20, failures * 2));
            }
        }
    }
    // Chromium can preallocate the whole ZIP. Stop before a sparse gap.
    void Import(string path, FileStream dest) {
        using (var source = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete)) {
            long available = source.Length;
            if (available < 4 || available > Length || source.ReadByte()!=80 || source.ReadByte()!=75
                    || source.ReadByte()!=3 || source.ReadByte()!=4)
                throw new InvalidDataException("Нужен ZIP этой сборки или его начало из браузера.");
            source.Position = 0;
            int n;
            while ((n = source.Read(buffer, 0, (int)Math.Min(buffer.Length, available - source.Position))) > 0) {
                token.ThrowIfCancellationRequested();
                if (n == buffer.Length && Array.FindIndex(buffer, b => b != 0) == -1) {
                    dest.SetLength(Math.Max(0, dest.Position - buffer.Length));
                    dest.Position = dest.Length;
                    break;
                }
                dest.Write(buffer, 0, n);
                Progress("Копируем начало архива", dest.Position, available);
            }
        }
    }
    string CopyAndHash(Stream input, Stream target, long size, string label) {
        using (var hash = SHA256.Create()) {
            long done = 0;
            int n;
            while ((n = input.Read(buffer, 0, buffer.Length)) > 0) {
                token.ThrowIfCancellationRequested();
                if (done+n > size) throw new InvalidDataException("Неверная длина файла.");
                if (target != null) target.Write(buffer, 0, n);
                hash.TransformBlock(buffer, 0, n, null, 0);
                Progress(label, done+=n, size);
            }
            if (done != size) throw new InvalidDataException("Файл неполный.");
            hash.TransformFinalBlock(buffer, 0, 0);
            return BitConverter.ToString(hash.Hash).Replace("-", "").ToLowerInvariant();
        }
    }
    void Extract(Stream zip, string output) {
        zip.Position = 0;
        using (var archive = new ZipArchive(zip, ZipArchiveMode.Read, true)) {
            var sums = archive.GetEntry("SHA256SUMS");
            if (sums == null) throw new InvalidDataException("Нет файла контрольных сумм.");
            string line;
            using (var reader = new StreamReader(sums.Open())) line = reader.ReadLine() ?? "";
            var m = Regex.Match(line, @"^([a-f0-9]{64}) +\*?([^/\\]+\.iso)$");
            var item = m.Success ? archive.GetEntry(m.Groups[2].Value) : null;
            if (item == null) throw new InvalidDataException("Не найден ISO в архиве.");
            string temp = output + "." + Guid.NewGuid().ToString("N") + ".tmp";
            try {
                using (var input = item.Open())
                using (var file = new FileStream(temp, FileMode.CreateNew, FileAccess.Write, FileShare.None)) {
                    if (CopyAndHash(input, file, item.Length, "Извлекаем и проверяем ISO") != m.Groups[1].Value)
                        throw new InvalidDataException("Контрольная сумма ISO не совпала.");
                }
                File.Move(temp, output);
            } finally { if (File.Exists(temp)) File.Delete(temp); }
        }
    }
    public void Run(string folder, string source) {
        Directory.CreateDirectory(folder);
        string part = Path.Combine(folder, Part), output = Path.Combine(folder, Image);
        if (File.Exists(output)) throw new IOException("ISO уже существует. Выберите другую папку.");
        bool verified = false;
        using (var file = new FileStream(part, FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.None)) {
            if (file.Length == 0 && source != null) Import(source, file);
            file.Position = file.Length;
            report("Подключаемся к хранилищу GitHub", file.Length, Length);
            if (file.Length > Length) throw new InvalidDataException("Файл докачки слишком большой.");
            Resume(file);
            file.Position = 0;
            if (CopyAndHash(file, null, Length, "Проверяем архив GitHub") == Digest) {
                Extract(file, output);
                verified = true;
            }
        }
        if (verified) {
            // Retain a reusable ZIP beside the ISO, without overwriting an existing archive.
            string zip = Path.ChangeExtension(part, null);
            if (!File.Exists(zip)) File.Move(part, zip);
            return;
        }
        File.Move(part, part + ".invalid-" + Guid.NewGuid().ToString("N"));
        throw new InvalidDataException("Не совпала сумма ZIP. Файл отложен. Начните заново без импорта.");
    }
}
