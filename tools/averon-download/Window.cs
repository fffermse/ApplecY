using System;
using System.IO;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Diagnostics;
using System.Windows.Forms;
using System.Threading;
using System.Threading.Tasks;
using System.Net;
using System.Reflection;

class Window : Form {
    readonly ComboBox builds = new ComboBox();
    readonly Button refresh = new Button();
    readonly LinkLabel update = new LinkLabel();
    BuildInfo selected;
    string customFolder;
    readonly ComboBox channels = new ComboBox();
    readonly TextBox path = new TextBox();
    readonly Button choose = new Button(), start = new Button(), import = new Button();
    readonly Label state = new Label(), count = new Label();
    readonly ProgressBar bar = new ProgressBar();
    readonly Image mark;
    CancellationTokenSource active;
    bool complete, closing;
    string source;
    readonly Stopwatch clock = Stopwatch.StartNew();
    long lastTime, lastSize;
    string rate = "";
    double speed;
    [STAThread] static void Main() {
        ServicePointManager.SecurityProtocol = SecurityProtocolType.Tls12;
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        Application.Run(new Window());
    }
    void Place(Control control, string text, int x, int y, int w, int h) {
        control.Text = text;
        control.SetBounds(x,y,w,h);
        Controls.Add(control);
    }
    public Window() {
        Text = "Averon Download " + Catalog.VersionNumber + "  •  Загрузка образа";
        StartPosition = FormStartPosition.CenterScreen;
        FormBorderStyle = FormBorderStyle.FixedSingle;
        MaximizeBox = false;
        Font = new Font("Segoe UI", 10);
        ForeColor = Color.FromArgb(21,62,92);
        BackColor = Color.FromArgb(244,251,255);
        DoubleBuffered = true;
        AutoScaleDimensions = new SizeF(96,96);
        AutoScaleMode = AutoScaleMode.Dpi;
        ClientSize = new Size(578,438);
        mark = Image.FromStream(Assembly.GetExecutingAssembly().GetManifestResourceStream("mark.png"));
        Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        Place(new Label(),"Сборка  ·  дата и размер архива",24,108,285,23);
        Place(update,"",314,108,240,23);
        update.TextAlign = ContentAlignment.TopRight;
        update.Click += delegate {
            try { Process.Start(Catalog.Files + "Averon-Download.zip"); }
            catch { MessageBox.Show(Catalog.Files + "Averon-Download.zip"); }
        };
        builds.DropDownStyle = ComboBoxStyle.DropDownList;
        Place(builds,"",24,135,419,29);
        Place(refresh,"Обновить",451,132,103,31);
        builds.SelectedIndexChanged += delegate {
            selected = builds.SelectedItem as BuildInfo;
            if (selected == null) return;
            path.Text = customFolder ?? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile),
                "Downloads", "Averon-" + selected.Run);
            source = null;
            complete = false;
            RefreshStatus();
            Invalidate();
        };
        refresh.Click += delegate { LoadCatalog(); };
        Place(new Label(),"Папка для ISO",24,186,200,23);
        path.ReadOnly = true;
        path.TabStop = false;
        path.BackColor = Color.White;
        Place(path,"",24,211,419,29);
        Place(choose,"Обзор…",451,208,103,31);
        Place(state,"",24,257,530,25);
        Place(bar,"",24,285,530,16);
        bar.Maximum = 1000;
        Place(count,"",24,310,530,43);
        count.ForeColor = Color.FromArgb(49,92,121);
        Place(import,"Продолжить из файла…",24,372,214,41);
        channels.DropDownStyle=ComboBoxStyle.DropDownList;
        channels.Items.AddRange(new object[]{"1 поток","4 потока","8 потоков"});
        Place(channels,"",248,379,103,30);
        channels.SelectedIndex=1;
        Place(start,"Скачать ISO",361,372,193,41);
        start.BackColor = Color.FromArgb(198,238,167);
        start.Font = new Font(Font,FontStyle.Bold);
        choose.Click += delegate {
            using (var d = new FolderBrowserDialog { Description = "Папка для образа Averon" }) {
                if (d.ShowDialog() == DialogResult.OK) { path.Text=customFolder=d.SelectedPath; complete=false; source=null; RefreshStatus(); }
            }
        };
        import.Click += delegate {
            using (var d = new OpenFileDialog { Filter = "Архив или часть загрузки|*.zip;*.crdownload;*.part|Все файлы|*.*",
                       Title = "Выберите остановленную загрузку Averon из этой сборки" }) {
                if (d.ShowDialog() == DialogResult.OK) { source=d.FileName; Begin(); }
            }
        };
        start.Click += delegate {
            if (complete) { Process.Start("explorer.exe", "/select,\"" + Path.Combine(path.Text, selected.Image) + "\""); }
            else if (active == null) Begin();
            else { start.Enabled=false; active.Cancel(); state.Text="Сохраняем прогресс…"; }
        };
        FormClosing += (s,e) => { if (active != null) { closing = true; active.Cancel(); e.Cancel = true; } };
        builds.Enabled=choose.Enabled=import.Enabled=start.Enabled=false;
        Shown += delegate { LoadCatalog(); };
    }
    async void LoadCatalog() {
        refresh.Enabled=builds.Enabled=choose.Enabled=import.Enabled=start.Enabled=false;
        state.Text="Проверяем сборки на GitHub…";
        count.Text="";
        bar.Style=ProgressBarStyle.Marquee;
        CheckUpdate();
        try {
            var list = await Task.Run(() => Catalog.Load());
            if (IsDisposed) return;
            if (list.Length == 0) throw new InvalidDataException("Нет доступных проверенных сборок.");
            builds.Items.Clear();
            builds.Items.AddRange(list);
            builds.SelectedIndex=0;
        } catch (Exception ex) {
            if (IsDisposed) return;
            if (selected != null) {
                complete=false;
                RefreshStatus();
                count.Text="Список не обновился. Показаны ранее полученные данные.";
            } else {
                state.Text="Не удалось получить список сборок";
                var web=ex as WebException;
                using (var response=web == null ? null : web.Response as HttpWebResponse) {
                    count.Text=ex is InvalidDataException ? ex.Message :
                        response != null && ((int)response.StatusCode==403 || (int)response.StatusCode==429)
                        ? "GitHub ограничил запросы. Повторите попытку позже."
                        : "Проверьте доступ к api.github.com и нажмите «Обновить».";
                }
            }
        } finally {
            if (!IsDisposed) {
                bar.Style=ProgressBarStyle.Blocks;
                refresh.Enabled=true;
                builds.Enabled=choose.Enabled=start.Enabled=selected != null;
            }
        }
    }
    async void CheckUpdate() {
        try {
            bool newer = await Task.Run(() => Catalog.HasUpdate());
            if (!IsDisposed) update.Text=newer ? "Новая версия загрузчика" : "";
        } catch { /* Optional version check must not block ISO downloads. */ }
    }
    protected override void OnPaintBackground(PaintEventArgs e) {
        base.OnPaintBackground(e);
        var g=e.Graphics;
        g.SmoothingMode=SmoothingMode.AntiAlias;
        float scale=ClientSize.Width/578f;
        g.ScaleTransform(scale,scale);
        using (var sky=new LinearGradientBrush(new Rectangle(0,0,578,96),Color.FromArgb(5,72,151),Color.FromArgb(1,182,214),12f))
            g.FillRectangle(sky,0,0,578,96);
        g.SetClip(new Rectangle(0,0,578,96));
        using (var edge=new Pen(Color.FromArgb(80,255,255,255),1.2f))
        using (var foam=new SolidBrush(Color.FromArgb(25,255,255,255))) {
            for(int i=0;i<5;i++) g.DrawBezier(edge,260,116+i*3,440,16+i*9,440,118,595,16+i*4);
            foreach(Rectangle r in new[]{new Rectangle(487,-42,102,102),new Rectangle(445,24,28,28),
                        new Rectangle(505,66,47,47),new Rectangle(465,60,10,10)}) {
                g.FillEllipse(foam,r); g.DrawEllipse(edge,r);
            }
            g.FillEllipse(Brushes.White,19,10,76,76);
        }
        if (mark != null) g.DrawImage(mark,20,11,74,74);
        using(var title=new Font("Segoe UI",27,FontStyle.Bold|FontStyle.Italic,GraphicsUnit.Pixel))
        using(var sub=new Font("Segoe UI",14,FontStyle.Regular,GraphicsUnit.Pixel)) {
            g.DrawString("Averon",title,Brushes.White,108,15);
            g.DrawString("Live USB    •    64 бита    •    "+(selected == null ? "" : selected.Run.ToString()),sub,Brushes.White,110,55);
        }
        g.ResetClip(); g.ResetTransform();
    }
    void RefreshStatus() {
        string part=Path.Combine(path.Text,selected.Part);
        long old=File.Exists(part)?new FileInfo(part).Length:0;
        import.Enabled=old==0;
        start.Text=old==selected.Length?"Извлечь ISO":old>0?"Продолжить":"Скачать ISO";
        state.Text=old==selected.Length?"Архив скачан. Осталось проверить и извлечь ISO.":old>0?"Сохранено "+(old/1e9).ToString("0.00")+" ГБ":builds.SelectedIndex==0?"Последняя доступная сборка":"Выбрана предыдущая сборка";
        count.Text=old==selected.Length?"Повторная загрузка не нужна. Файл .zip.part будет проверен.":"Для загрузки и распаковки оставьте "+Math.Ceiling(selected.Required/1e9)+" ГБ свободного места.\nЗапись на флешку выполняется отдельно.";
        bar.Value=(int)(Math.Min(old,selected.Length)*1000/selected.Length);
    }
    void UpdateStatus(string stage,long done,long total) {
        if (active==null || active.IsCancellationRequested) return;
        if (stage!=state.Text) { rate=""; speed=0; lastSize=done; lastTime=clock.ElapsedMilliseconds; }
        long ms=clock.ElapsedMilliseconds-lastTime;
        if(ms>=1000) {
            double sample=(done-lastSize)/1000d/ms;
            double weight=1-Math.Exp(-ms/5000d);
            speed=speed==0 ? sample : speed + weight*(sample-speed);
            rate=string.Format("     •     {0:0.00} МБ/с",speed);
            if (speed>0 && stage=="Скачиваем Averon") {
                double seconds=(total-done)/1e6/speed;
                if (seconds < 86400) rate += "     •     осталось ≈ " + TimeSpan.FromSeconds(seconds).ToString(@"hh\:mm\:ss");
            }
            lastSize=done; lastTime=clock.ElapsedMilliseconds;
        }
        state.Text=stage;
        bar.Value=total==0?0:(int)(done*1000/total);
        count.Text=string.Format("{0:0.0}%     •     {1:0.00} из {2:0.00} ГБ{3}",bar.Value/10d,done/1e9,total/1e9,rate);
    }
    async void Begin() {
        active=new CancellationTokenSource();
        refresh.Enabled=builds.Enabled=channels.Enabled=choose.Enabled=import.Enabled=false;
        start.Text="Пауза";
        string folder=path.Text;
        var job=new Download(selected,active.Token,(msg,n,size)=>BeginInvoke(new Action(()=>UpdateStatus(msg,n,size))));
        job.Connections = new int[]{1,4,8}[channels.SelectedIndex];
        try {
            await Task.Run(()=> {
                // Check local Windows drives only. Some network shares cannot report free space.
                string root = Path.GetPathRoot(folder);
                if (root.Length >= 2 && root[1] == ':') {
                    var drive = new DriveInfo(root);
                    string file = Path.Combine(folder, selected.Part);
                    long have = File.Exists(file) ? new FileInfo(file).Length : 0;
                    if (drive.AvailableFreeSpace < selected.Required - Math.Min(have, selected.Length))
                        throw new IOException("Недостаточно места. Выберите папку на диске с "+Math.Ceiling(selected.Required/1e9)+" ГБ свободного места.");
                }
                job.Run(folder,source);
            });
            complete=true;
            bar.Value=1000;
            state.Text="Готово! Образ проверен по SHA-256.";
            count.Text="Выберите «"+selected.Image+"» в Rufus.";
            start.Text="Показать ISO";
        } catch(Exception ex) {
            channels.Enabled=choose.Enabled=true;
            RefreshStatus();
            if (active.IsCancellationRequested) state.Text="Пауза. Нажмите «Продолжить», когда будете готовы.";
            else {
                state.Text="Не удалось завершить загрузку";
                count.Text=ex is WebException?"Проверьте подключение к интернету.":ex.Message;
            }
        } finally {
            source=null;
            active.Dispose(); active=null;
            builds.Enabled=refresh.Enabled=channels.Enabled=choose.Enabled=start.Enabled=true;
            if(closing) Close();
        }
    }
}
