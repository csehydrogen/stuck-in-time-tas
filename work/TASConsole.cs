using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;
using System.Drawing;
using System.Text;

internal sealed class TasConsole : Form {
    readonly string dir = AppDomain.CurrentDomain.BaseDirectory;
    readonly string python = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, @"recordlab_deps\venv\Scripts\python.exe");
    readonly TextBox log = new TextBox();
    readonly CheckBox virtualScreen = new CheckBox();
    readonly Button test = new Button(), main = new Button(), audit = new Button();
    Process worker;
    StreamWriter writer;
    string tag;
    bool busy;
    void AddLabel(string text, int y, int h, int size, bool bold) {
        var l = new Label {Text = text, Left = 22, Top = y, Width = 647, Height = h, ForeColor = Color.FromArgb(220,232,242), Font = new Font("Segoe UI",size,bold?FontStyle.Bold:FontStyle.Regular)};
        Controls.Add(l);
    }
    void AddButton(Button b,string name,int x,int w, Color bg, EventHandler f) {
        b.Text=name; b.Left=x; b.Top=143; b.Width=w; b.Height=48;
        b.FlatStyle=FlatStyle.Flat; b.FlatAppearance.BorderSize=0; b.ForeColor=Color.White;
        b.Font=new Font("Segoe UI",10,FontStyle.Bold); b.BackColor=bg;
        b.Click+=f; Controls.Add(b);
    }
    public TasConsole() {
        Text="Stuck in Time   /   Ending 3 TAS";
        BackColor=Color.FromArgb(17,26,39);
        ClientSize=new Size(690,480); AutoScaleMode=AutoScaleMode.Dpi;
        FormBorderStyle=FormBorderStyle.FixedSingle; MaximizeBox=false;
        StartPosition=FormStartPosition.CenterScreen;
        AddLabel("STUCK IN TIME    /    ENDING 3    /    v0.1",18,39,16,true);
        AddLabel("Close the game first. Press F7 to stop. Switching windows stops input.\r\n2560 × 1440 game screen    +    512 px timer panel    ·    60 fps    ·    Game audio only",57,50,10,false);
        virtualScreen.SetBounds(23,104,644,27);
        virtualScreen.Text="Use virtual display at 100% scaling    ·    All displays share the keyboard and mouse";
        virtualScreen.Font=new Font("Segoe UI",10);
        virtualScreen.ForeColor=Color.FromArgb(191,222,232);
        Controls.Add(virtualScreen);
        AddButton(audit,"Check setup",22,154,Color.FromArgb(50,74,99),delegate {Run("check");});
        AddButton(test,"Record 6 test loops",186,212,Color.FromArgb(21,109,101),delegate {Run("demo");});
        AddButton(main,"Start full run (deletes save)",408,259,Color.FromArgb(145,65,51),delegate {Run("run");});
        log.SetBounds(22,210,645,209); log.Multiline=true; log.ReadOnly=true; log.ScrollBars=ScrollBars.Vertical; log.BackColor=Color.FromArgb(8,15,26);log.ForeColor=Color.FromArgb(191,222,232);
        log.Font=new Font("Segoe UI",10); log.BorderStyle=BorderStyle.None;Controls.Add(log);
        log.Text="WARNING! A full run deletes the current save and all 12 slots without a backup.\r\nThe TAS starts a new game, aims for Ending 3 and keeps the new progress.\r\n\r\nThe six-loop test holds your save in memory and restores it when the game closes.\r\nForcing the test to quit can erase your progress.\r\n\r\nAfter the game closes, the TAS adds the LiveSplit timer to the video.\r\nKeep the launcher open until the export finishes.";
        AddLabel("Final video in outputs\\TAS-recordings    ·    Original footage and input logs in work\\recorder\\runs",437,35,9,false);
        FormClosing+=delegate(object sender, FormClosingEventArgs args){ if(busy)args.Cancel=true; };
    }
    void ShowLine(string s){
        if(s==null || !IsHandleCreated)return;
        BeginInvoke(new Action(delegate {
            if(writer!=null)writer.WriteLine(s);
            if(log.TextLength>20000)log.Clear();
            log.AppendText(s+Environment.NewLine);
        }));
    }
    void SetBusy(bool b){busy=b; virtualScreen.Enabled=test.Enabled=audit.Enabled=main.Enabled=!b;}
    void Run(string mode) {
        if(busy)return;
        tag="sit_"+DateTime.Now.ToString("yyyyMMdd_HHmmss");
        SetBusy(true);log.Clear();
        try {
            var info=new ProcessStartInfo(python,"-B -u -X utf8 tas_standalone.py "+mode+" --tag "+tag+(virtualScreen.Checked?" --virtual":""));
            info.WorkingDirectory=dir; info.UseShellExecute=false; info.CreateNoWindow=true; info.RedirectStandardError=info.RedirectStandardOutput=true;
            info.StandardOutputEncoding=info.StandardErrorEncoding=Encoding.UTF8;
            writer=new StreamWriter(Path.Combine(dir,tag+".log"),false,Encoding.UTF8){AutoFlush=true};
            worker=new Process{StartInfo=info,EnableRaisingEvents=true};
            worker.OutputDataReceived+=delegate(object s, DataReceivedEventArgs e){ShowLine(e.Data);};
            worker.ErrorDataReceived+=delegate(object s, DataReceivedEventArgs e){ShowLine(e.Data);};
            worker.Exited+=delegate { BeginInvoke(new Action(delegate{
                worker.WaitForExit();int code=worker.ExitCode;
                BeginInvoke(new Action(delegate{
                    string state=(code==0?"Completed    ":"Stopped with exit code "+code+"   ")+tag;
                    log.AppendText(state+Environment.NewLine); writer.WriteLine(state);writer.Dispose();writer=null;
                    worker.Dispose();SetBusy(false);
                }));
            }));};
            log.AppendText(mode+(virtualScreen.Checked?"    Virtual display    ":"    ")+tag+"\r\n");worker.Start();worker.BeginOutputReadLine();worker.BeginErrorReadLine();
        } catch(Exception e) {if(writer!=null)writer.Dispose();writer=null;log.AppendText(e.Message);SetBusy(false);}
    }
    [STAThread] public static int Main(string[] args){
        if((args.Length==1 || (args.Length==2 && args[1]=="--virtual")) && args[0]=="--check"){
            string path=AppDomain.CurrentDomain.BaseDirectory;
            string exe=Path.Combine(AppDomain.CurrentDomain.BaseDirectory, @"recordlab_deps\venv\Scripts\python.exe");
            using(Process p=Process.Start(new ProcessStartInfo(exe,"-B -X utf8 tas_standalone.py check"+(args.Length==2?" --virtual":"")){WorkingDirectory=path,UseShellExecute=false,CreateNoWindow=true})){
                p.WaitForExit();return p.ExitCode;
            }
        }
        Application.EnableVisualStyles(); Application.SetCompatibleTextRenderingDefault(false);
        Application.Run(new TasConsole()); return 0;
    }
}
