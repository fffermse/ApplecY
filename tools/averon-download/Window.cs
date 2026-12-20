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
        Text = "Averon Download 1.3  •  Загрузка образа";
        StartPosition = FormStartPosition.CenterScreen;
        FormBorderStyle = FormBorderStyle.FixedSingle;
        MaximizeBox = false;
        Font = new Font("Segoe UI", 10);
        ForeColor = Color.FromArgb(21,62,92);
        BackColor = Color.FromArgb(244,251,255);
        DoubleBuffered = true;
        AutoScaleDimensions = new SizeF(96,96);
        AutoScaleMode = AutoScaleMode.Dpi;
        ClientSize = new Size(578,364);
        mark = Image.FromStream(Assembly.GetExecutingAssembly().GetManifestResourceStream("mark.png"));
        Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        Place(new Label(),"Папка для ISO",24,112,200,23);
        path.ReadOnly = true;
        path.TabStop = false;
        path.BackColor = Color.White;
        Place(path,Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile),
                    "Downloads","Averon-" + Download.Build),24,137,419,29);
        Place(choose,"Обзор…",451,134,103,31);
        Place(state,"",24,183,530,25);
        Place(bar,"",24,211,530,16);
        bar.Maximum = 1000;
        Place(count,"",24,236,530,43);
        count.ForeColor = Color.FromArgb(49,92,121);
        Place(import,"Продолжить из файла…",24,298,214,41);
        channels.DropDownStyle=ComboBoxStyle.DropDownList;
        channels.Items.AddRange(new object[]{"1 поток","4 потока","8 потоков"});
        Place(channels,"",248,305,103,30);
        channels.SelectedIndex=1;
        Place(start,"Скачать ISO",361,298,193,41);
        start.BackColor = Color.FromArgb(198,238,167);
        start.Font = new Font(Font,FontStyle.Bold);
        choose.Click += delegate {
            using (var d = new FolderBrowserDialog { Description = "Папка для образа Averon" }) {
                if (d.ShowDialog() == DialogResult.OK) { path.Text=d.SelectedPath; source=null; RefreshStatus(); }
            }
        };
        import.Click += delegate {
            using (var d = new OpenFileDialog { Filter = "Архив или часть загрузки|*.zip;*.crdownload;*.part|Все файлы|*.*",
                       Title = "Выберите остановленную загрузку Averon из этой сборки" }) {
                if (d.ShowDialog() == DialogResult.OK) { source=d.FileName; Begin(); }
            }
        };
        start.Click += delegate {
            if (complete) { Process.Start("explorer.exe", "/select,\"" + Path.Combine(path.Text, Download.Image) + "\""); }
            else if (active == null) Begin();
            else { start.Enabled=false; active.Cancel(); state.Text="Сохраняем прогресс…"; }
        };
        FormClosing += (s,e) => { if (active != null) { closing = true; active.Cancel(); e.Cancel = true; } };
        RefreshStatus();
        ActiveControl = start;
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
            g.DrawString("Live USB    •    64 бита    •    "+Download.Build,sub,Brushes.White,110,55);
        }
        g.ResetClip(); g.ResetTransform();
    }
    void RefreshStatus() {
        string part=Path.Combine(path.Text,Download.Part);
        long old=File.Exists(part)?new FileInfo(part).Length:0;
        import.Enabled=old==0;
        start.Text=old>0?"Продолжить":"Скачать ISO";
        state.Text=old>0?"Сохранено "+(old/1e9).ToString("0.00")+" ГБ":"Образ для Rufus   •   3,04 ГБ";
        count.Text="Для загрузки и распаковки оставьте 7 ГБ свободного места.\nЗапись на флешку выполняется отдельно.";
        bar.Value=(int)(Math.Min(old,Download.Length)*1000/Download.Length);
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
        channels.Enabled=choose.Enabled=import.Enabled=false;
        start.Text="Пауза";
        string folder=path.Text;
        var job=new Download(active.Token,(msg,n,size)=>BeginInvoke(new Action(()=>UpdateStatus(msg,n,size))));
        job.Connections = new int[]{1,4,8}[channels.SelectedIndex];
        try {
            await Task.Run(()=> {
                // Check local Windows drives only. Some network shares cannot report free space.
                string root = Path.GetPathRoot(folder);
                if (root.Length >= 2 && root[1] == ':') {
                    var drive = new DriveInfo(root);
                    string file = Path.Combine(folder, Download.Part);
                    long have = File.Exists(file) ? new FileInfo(file).Length : 0;
                    if (drive.AvailableFreeSpace < 6700000000L - Math.Min(have, Download.Length))
                        throw new IOException("Недостаточно места. Выберите папку на диске с 7 ГБ свободного места.");
                }
                job.Run(folder,source);
            });
            complete=true;
            bar.Value=1000;
            state.Text="Готово! Образ проверен по SHA-256.";
            count.Text="Выберите «"+Download.Image+"» в Rufus.";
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
            start.Enabled=true;
            if(closing) Close();
        }
    }
}
