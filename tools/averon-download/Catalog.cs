using System;
using System.IO;
using System.Net;
using System.Linq;
using System.Globalization;
using System.Runtime.Serialization.Json;
using System.Text.RegularExpressions;

internal sealed class BuildInfo {
    public readonly long Run, Artifact, Length;
    public readonly string Digest;
    public readonly DateTime Date;
    public BuildInfo(long run, long artifact, long length, string digest, DateTime date) {
        Run = run; Artifact = artifact; Length = length; Digest = digest; Date = date;
    }
    public string Link { get { return "https://nightly.link/fffermse/ApplecY/actions/artifacts/" + Artifact + ".zip"; } }
    public string Image { get { return "Averon-" + Run + ".iso"; } }
    // A rerun may replace the archive while keeping the same workflow run ID.
    public string Part { get { return "Averon-" + Run + (Artifact == 17376021705L ? "" : "-" + Artifact) + ".zip.part"; } }
    public long Required { get { return Length * 2 + 800000000L; } }
    public override string ToString() {
        return string.Format("{0:dd.MM.yyyy  HH:mm}     •     {1:0.00} ГБ     •     № {2}", Date.ToLocalTime(), Length/1e9, Run);
    }
}

public static class Catalog {
    public const string VersionNumber = "2.1";
    public const string Files = "https://raw.githubusercontent.com/fffermse/ApplecY/codex/native-desktop/tools/averon-download/";
    const string Api = "https://api.github.com/repos/fffermse/ApplecY/actions/";
    const long Repo = 1485647554;

    public class Runs { public Run[] workflow_runs { get; set; } }
    public class Run {
        public long id { get; set; }
        public string conclusion { get; set; }
        public string status { get; set; }
        public string head_sha { get; set; }
        public string head_branch { get; set; }
        public string path { get; set; }
    }
    public class Artifacts { public Artifact[] artifacts { get; set; } }
    public class Artifact {
        public string name { get; set; }
        public long id { get; set; }
        public long size_in_bytes { get; set; }
        public bool? expired { get; set; }
        public string created_at { get; set; }
        public string digest { get; set; }
        public Origin workflow_run { get; set; }
    }
    public class Origin : Run {
        public long repository_id { get; set; }
        public long head_repository_id { get; set; }
    }

    static HttpWebResponse Get(string url) {
        var req = (HttpWebRequest)WebRequest.Create(url);
        req.UserAgent = "Averon-Download/" + VersionNumber;
        req.Headers[HttpRequestHeader.CacheControl] = "no-cache";
        req.AutomaticDecompression = DecompressionMethods.GZip;
        req.Timeout = req.ReadWriteTimeout = 15000;
        req.AllowAutoRedirect = false;
        return (HttpWebResponse)req.GetResponse();
    }
    public static bool HasUpdate() {
        using (var response = Get(Files + "version.txt"))
        using (var reader = new StreamReader(response.GetResponseStream()))
            return new Version(reader.ReadToEnd().Trim()) > new Version(VersionNumber);
    }
    public static T Read<T>(Stream stream) {
        return (T)new DataContractJsonSerializer(typeof(T)).ReadObject(stream);
    }
    static T Fetch<T>(string path) {
        using (var response = Get(Api + path))
            return Read<T>(response.GetResponseStream());
    }
    internal static BuildInfo[] Load() {
        var artifacts = Fetch<Artifacts>("artifacts?name=Averon-Live-ISO&per_page=100");
        var runs = Fetch<Runs>("workflows/build-applecy-os.yml/runs?status=success&per_page=100");
        return Select(artifacts, runs);
    }
    internal static BuildInfo[] Select(Artifacts archives, Runs runs) {
        var builds = new System.Collections.Generic.List<BuildInfo>();
        foreach (var a in archives.artifacts) {
            var origin = a.workflow_run;
            DateTime created;
            if (origin == null || origin.repository_id != Repo || origin.head_repository_id != Repo ||
                (origin.head_branch != "main" && origin.head_branch != "codex/native-desktop") ||
                a.name != "Averon-Live-ISO" || a.expired != false || a.id <= 0 || origin.id <= 0 ||
                a.size_in_bytes <= 0 || a.size_in_bytes > 100000000000L ||
                !Regex.IsMatch(a.digest ?? "", @"\Asha256:[0-9a-f]{64}\z") ||
                !DateTime.TryParse(a.created_at, CultureInfo.InvariantCulture, DateTimeStyles.AdjustToUniversal, out created))
                continue;
            if (runs.workflow_runs.Any(r => r.id == origin.id && r.status == "completed" &&
                r.conclusion == "success" && r.path == ".github/workflows/build-applecy-os.yml" &&
                r.head_sha != null && r.head_sha == origin.head_sha && r.head_branch == origin.head_branch))
                builds.Add(new BuildInfo(origin.id, a.id, a.size_in_bytes, a.digest.Substring(7), created));
        }
        return builds.OrderByDescending(b => b.Date).ThenByDescending(b => b.Artifact)
                     .GroupBy(b => b.Run).Select(g => g.First()).ToArray();
    }
}
