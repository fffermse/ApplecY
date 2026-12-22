using System;
using System.IO;
using System.Threading;
using System.IO.Compression;
using System.Security.Cryptography;

class Tests {
    static void Check(bool ok) {
        if (!ok) throw new Exception("Test failed");
    }
    static string Hash(byte[] bytes) {
        using (var h = SHA256.Create()) return BitConverter.ToString(h.ComputeHash(bytes)).Replace("-", "").ToLowerInvariant();
    }
    static void Main(string[] args) {
        var artifacts = Catalog.Read<Catalog.Artifacts>(File.OpenRead(args[0]));
        var runs = Catalog.Read<Catalog.Runs>(File.OpenRead(args[1]));
        var list = Catalog.Select(artifacts,runs);
        Check(list.Length > 0);
        Console.WriteLine(list.Length + " available, latest: " + list[0]);
        var a = Array.Find(artifacts.artifacts, x => x.id == list[0].Artifact);
        var r = Array.Find(runs.workflow_runs, x => x.id == list[0].Run);
        artifacts.artifacts = new[]{a};
        r.conclusion = "failure";
        Check(Catalog.Select(artifacts,runs).Length == 0);
        r.conclusion = "success";
        a.expired = true;
        Check(Catalog.Select(artifacts,runs).Length == 0);
        a.expired = false;
        a.workflow_run.head_repository_id = 1;
        Check(Catalog.Select(artifacts,runs).Length == 0);

        var bytes = new byte[]{1,2,3,4};
        var folder = Path.Combine(Path.GetTempPath(),Guid.NewGuid().ToString());
        Directory.CreateDirectory(folder);
        var zip = Path.Combine(folder,"test.zip");
        using (var file = File.Create(zip))
        using (var z = new ZipArchive(file,ZipArchiveMode.Create)) {
            using (var w = new StreamWriter(z.CreateEntry("SHA256SUMS").Open()))
                w.WriteLine(Hash(bytes)+"  test.iso");
            using (var w = z.CreateEntry("test.iso").Open()) w.Write(bytes,0,bytes.Length);
        }
        var data = File.ReadAllBytes(zip);
        var build = new BuildInfo(123,456,data.Length,Hash(data),DateTime.UtcNow);
        var legacy = new BuildInfo(50648201864,17376021705,1,"",DateTime.UtcNow);
        Check(legacy.Part == "Averon-50648201864.zip.part");
        var job = new Download(build,CancellationToken.None,(s,n,t)=>{});
        data[4] ^= 1;
        File.WriteAllBytes(Path.Combine(folder,build.Part),data);
        try { job.Run(folder,null); throw new Exception("Accepted damaged archive"); }
        catch (InvalidDataException) { Check(!File.Exists(Path.Combine(folder,build.Image))); }
        File.Copy(zip,Path.Combine(folder,build.Part));
        new Download(new BuildInfo(123,456,data.Length,build.Digest,build.Date),CancellationToken.None,(s,n,t)=>{}).Run(folder,null);
        Check(Hash(File.ReadAllBytes(Path.Combine(folder,build.Image))) == Hash(bytes));
        Console.WriteLine("OK");
    }
}
