// Averon Live USB image downloader. Windows 10/11, .NET Framework 4.7+.
using System;
using System.IO;
using System.IO.Compression;
using System.Net;
using System.Security.Cryptography;
using System.Threading;
using System.Threading.Tasks;
using System.Diagnostics;
using System.Text.RegularExpressions;

internal sealed class Download {
    readonly BuildInfo build;
    long Length { get { return build.Length; } }
    const int Chunk = 2 * 1024 * 1024;
    readonly byte[] buffer = new byte[128 * 1024];
    readonly CancellationToken token;
    readonly Action<string,long,long> report;
    readonly Stopwatch clock = Stopwatch.StartNew();
    long last = -300;
    Uri signed;
    public Download(BuildInfo build, CancellationToken token, Action<string,long,long> report) {
        this.build = build;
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
        req.UserAgent = "Averon-Download/" + Catalog.VersionNumber;
        req.Timeout = req.ReadWriteTimeout = 25000;
        req.Headers[HttpRequestHeader.CacheControl] = "no-cache";
        return req;
    }
    Uri Resolve() {
        var req = Request(build.Link);
        using (token.Register(req.Abort))
        using (var response = (HttpWebResponse)req.GetResponse()) {
            Uri uri;
            if (!Uri.TryCreate(response.Headers["Location"], UriKind.Absolute, out uri)
                    || uri.Scheme != "https" || !uri.Host.EndsWith(".blob.core.windows.net", StringComparison.OrdinalIgnoreCase))
                throw new InvalidDataException("Ссылка на сборку недоступна. Проверьте срок хранения на GitHub.");
            return uri;
        }
    }
    readonly object linkLock = new object(), progressLock = new object();
    long received;
    public int Connections = 4;
    void Fetch(long first, byte[] block, ref int filled, CancellationToken stop) {
        Uri url;
        lock (linkLock) {
            stop.ThrowIfCancellationRequested();
            url = signed ?? (signed = Resolve());
        }
        long end = first + block.Length - 1;
        var req = Request(url.AbsoluteUri);
        req.ServicePoint.ConnectionLimit = Math.Max(Connections, req.ServicePoint.ConnectionLimit);
        req.AddRange(first + filled, end);
        using (stop.Register(req.Abort))
        using (var response = (HttpWebResponse)req.GetResponse())
        using (Stream input = response.GetResponseStream()) {
            string range = "bytes " + (first + filled) + "-" + end + "/" + Length;
            if ((int)response.StatusCode != 206 || response.Headers["Content-Range"] != range)
                throw new InvalidDataException("Сервер не подтвердил нужную часть архива. Докачка остановлена.");
            while (filled < block.Length) {
                stop.ThrowIfCancellationRequested();
                int n;
                try { n = input.Read(block, filled, block.Length - filled); }
                catch (IOException) { throw new WebException(); }
                if (n == 0) throw new WebException();
                filled += n;
                lock (progressLock) Progress("Скачиваем Averon", received += n, Length);
            }
        }
    }
    void Fill(long first, byte[] block, CancellationToken stop) {
        int failures = 0, filled = 0;
        while (filled < block.Length) {
            stop.ThrowIfCancellationRequested();
            int previous = filled;
            try { Fetch(first, block, ref filled, stop); }
            catch (WebException e) {
                using (var response = e.Response as HttpWebResponse) {
                    if (response != null && (int)response.StatusCode == 404)
                        throw new InvalidDataException("Сборка больше не доступна на GitHub.");
                }
                stop.ThrowIfCancellationRequested();
                lock (linkLock) signed = null;
                if (filled > previous) failures = 0;
                if (++failures > 8) throw new IOException("Нет соединения. Прогресс сохранён. Нажмите «Продолжить» позже.");
                lock (progressLock) report("Повтор подключения " + failures + " из 8", received, Length);
                stop.WaitHandle.WaitOne(1000 * Math.Min(20, failures * 2));
            }
        }
    }
    void Resume(FileStream file) {
        if (Connections < 1 || Connections > 8) throw new ArgumentOutOfRangeException("Connections");
        received = file.Position;
        if (received == Length) return;
        long origin = received;
        int blocks = (int)((Length - origin + Chunk - 1) / Chunk);
        // Keep requesting ranges past a slow one, up to 48 MiB in total.
        // Only the contiguous prefix is committed to the resumable file.
        int capacity = Math.Min(blocks, Connections * 3);
        var slots = new byte[capacity][];
        var ready = new bool[capacity];
        int next = 0, head = 0;
        var workers = new Task[Math.Min(Connections, blocks)];
        Exception failure = null;
        using (var group = CancellationTokenSource.CreateLinkedTokenSource(token)) {
            Action worker = () => {
                try {
                    while (true) {
                        int index;
                        lock (slots) {
                            while (next < blocks && next - head == capacity && !group.IsCancellationRequested)
                                Monitor.Wait(slots, 250);
                            if (next == blocks || group.IsCancellationRequested) return;
                            index = next++;
                        }
                        int slot = index % capacity;
                        long start = origin + (long)index * Chunk;
                        int size = (int)Math.Min(Chunk, Length - start);
                        if (slots[slot] == null || slots[slot].Length != size) slots[slot] = new byte[size];
                        Fill(start, slots[slot], group.Token);
                        lock (slots) {
                            if (failure != null) return;
                            ready[slot] = true;
                            while (head < next && ready[head % capacity]) {
                                int pos = head % capacity;
                                file.Write(slots[pos], 0, slots[pos].Length);
                                ready[pos] = false;
                                head++;
                            }
                            Monitor.PulseAll(slots);
                        }
                    }
                } catch (Exception ex) {
                    lock (slots) {
                        if (failure == null) failure = ex;
                        Monitor.PulseAll(slots);
                    }
                    group.Cancel();
                }
            };
            for (int i=0; i<workers.Length; i++)
                workers[i] = Task.Factory.StartNew(worker, CancellationToken.None,
                    TaskCreationOptions.LongRunning, TaskScheduler.Default);
            Task.WaitAll(workers);
            token.ThrowIfCancellationRequested();
            if (failure != null) throw failure;
            file.Flush();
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
            // sha256sum runs in the project root. upload-artifact strips release/.
            // Read only the archive entry; the output name always comes from BuildInfo.
            ZipArchiveEntry item = null;
            string expected = null;
            using (var reader = new StreamReader(sums.Open())) {
                string line;
                while ((line = reader.ReadLine()) != null) {
                    var m = Regex.Match(line, @"^([a-fA-F0-9]{64})[ \t]+\*?(?:\./)?(?:release/)?([^/\\]+\.iso)$");
                    if (!m.Success) continue;
                    string name = m.Groups[2].Value;
                    var candidate = archive.GetEntry(name) ?? archive.GetEntry("release/" + name);
                    if (candidate == null) continue;
                    if (item != null) throw new InvalidDataException("В архиве несколько образов ISO.");
                    item = candidate;
                    expected = m.Groups[1].Value.ToLowerInvariant();
                }
            }
            if (item == null) throw new InvalidDataException("Не найден ISO из SHA256SUMS. Архив сохранён.");
            string temp = output + "." + Guid.NewGuid().ToString("N") + ".tmp";
            try {
                using (var input = item.Open())
                using (var file = new FileStream(temp, FileMode.CreateNew, FileAccess.Write, FileShare.None)) {
                    if (CopyAndHash(input, file, item.Length, "Извлекаем и проверяем ISO") != expected)
                        throw new InvalidDataException("Контрольная сумма ISO не совпала.");
                }
                File.Move(temp, output);
            } finally { if (File.Exists(temp)) File.Delete(temp); }
        }
    }
    public void Run(string folder, string source) {
        Directory.CreateDirectory(folder);
        string part = Path.Combine(folder, build.Part), output = Path.Combine(folder, build.Image);
        if (File.Exists(output)) throw new IOException("ISO уже существует. Выберите другую папку.");
        bool verified = false;
        using (var file = new FileStream(part, FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.None)) {
            if (file.Length == 0 && source != null) Import(source, file);
            file.Position = file.Length;
            if (file.Length < Length) report("Подключаемся к хранилищу GitHub", file.Length, Length);
            if (file.Length > Length) throw new InvalidDataException("Файл докачки слишком большой.");
            Resume(file);
            file.Position = 0;
            if (CopyAndHash(file, null, Length, "Проверяем архив GitHub") == build.Digest) {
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
