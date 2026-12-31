// Windows process loopback only. There is no microphone or system-mix path.
// Build with the inbox 64-bit .NET Framework csc.exe.
using System;
using System.IO;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Threading;
using System.Globalization;

[StructLayout(LayoutKind.Sequential, Pack=2)]
public struct Wave {
    public ushort tag, channels;
    public uint rate, bytes;
    public ushort align, bits, extra;
}
[StructLayout(LayoutKind.Explicit, Size=24)]
public struct Activation {
    [FieldOffset(0)] public ushort vt;
    [FieldOffset(8)] public uint size;
    [FieldOffset(16)] public IntPtr data;
}
[ComImport, Guid("1CB9AD4C-DBFA-4C32-B178-C2F568A703B2"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
public interface Client {
    void Initialize(int mode, uint flags, long duration, long period, ref Wave format, IntPtr session);
    void GetBufferSize(out uint size);
    void GetStreamLatency(out long latency);
    void GetCurrentPadding(out uint padding);
    void IsFormatSupported();
    void GetMixFormat();
    void GetDevicePeriod();
    void Start();
    void Stop();
    void Reset();
    void SetEventHandle(IntPtr ev);
    void GetService(ref Guid iid, [MarshalAs(UnmanagedType.IUnknown)] out object result);
}
[ComImport, Guid("C8ADBD64-E71E-48A0-A4DE-185C395CD317"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
public interface Capture {
    [PreserveSig] int GetBuffer(out IntPtr data, out uint frames, out uint flags, out ulong dev, out ulong qpc);
    void ReleaseBuffer(uint frames);
    void GetNextPacketSize(out uint frames);
}
[ComImport, Guid("72A22D78-CDE4-431D-B8CC-843A71199B6D"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
public interface AsyncOp {
    void GetActivateResult(out int hr, [MarshalAs(UnmanagedType.IUnknown)] out object result);
}
[ComVisible(true), Guid("41D949AB-9862-444A-80F6-C261334DA5EB"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
public interface Completion {
    [PreserveSig] int ActivateCompleted(AsyncOp op);
}
[ComImport, Guid("94EA2B94-E9CC-49E0-C0FF-EE64CA8F5B90"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
public interface IAgileObject {}

// Session diagnostics are on a separate thread and only read the installed
// game's sessions. No default endpoint volume, unrelated app data, or setters.
[ComImport, Guid("A95664D2-9614-4F35-A746-DE8DB63617E6"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface Devices {
    void EnumAudioEndpoints(int flow,uint mask,out DevicesList devices);
}
[ComImport, Guid("0BD7A1BE-7A1A-44DB-8397-CC5392387B5E"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface DevicesList {
    void GetCount(out uint count);
    void Item(uint index,out Endpoint endpoint);
}
[ComImport, Guid("D666063F-1587-4E43-81F1-B948E807363F"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface Endpoint {
    void Activate(ref Guid iid,uint clsctx,IntPtr options,[MarshalAs(UnmanagedType.IUnknown)]out object value);
}
[ComImport, Guid("77AA99A0-1BD6-484F-8BC7-2C654C9A9B6F"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface SessionManager {
    void Reserved1(); void Reserved2();
    void GetSessionEnumerator(out Sessions sessions);
}
[ComImport, Guid("E2F5BB11-0570-40CA-ACDD-3AA01277DEE8"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface Sessions {
    void GetCount(out int count);
    void GetSession(int index,[MarshalAs(UnmanagedType.IUnknown)]out object session);
}
[ComImport, Guid("BFB7FF88-7239-4FC9-8FA2-07C950BE9C6D"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface Session {
    void GetState(out int state);
    void Reserved1(); void Reserved2(); void Reserved3(); void Reserved4(); void Reserved5();
    void Reserved6(); void Reserved7(); void Reserved8(); void Reserved9(); void Reserved10();
    [PreserveSig] int GetProcessId(out uint pid);
}
[ComImport, Guid("87CE5498-68D6-44E5-9215-6DA47EF883D8"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface SessionVolume {
    void Reserved1();
    void GetMasterVolume(out float volume);
    void Reserved2();
    void GetMute([MarshalAs(UnmanagedType.Bool)] out bool mute);
}
[ComImport, Guid("C02216F6-8C67-4B5B-9D00-D008E73E0064"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface SessionMeter { void GetPeakValue(out float value); }

static class AudioDiagnostic {
    static void Release(object obj) { if(obj!=null && Marshal.IsComObject(obj)) Marshal.ReleaseComObject(obj); }
    static void Inspect(int pid,StreamWriter output) {
        Devices devices=null;
        DevicesList list=null;
        int matches=0;
        int failures=0;
        try {
            devices=(Devices)Activator.CreateInstance(Type.GetTypeFromCLSID(new Guid("BCDE0395-E52F-467C-8E3D-C4579291692E")));
            devices.EnumAudioEndpoints(0,1,out list); // active render endpoints only
            uint count; list.GetCount(out count);
            for(uint i=0;i<count;i++) {
                Endpoint endpoint=null; object manager=null; Sessions sessions=null;
                try {
                    list.Item(i,out endpoint);
                    Guid iid=typeof(SessionManager).GUID;
                    endpoint.Activate(ref iid,23,IntPtr.Zero,out manager);
                    ((SessionManager)manager).GetSessionEnumerator(out sessions);
                    int n; sessions.GetCount(out n);
                    for(int j=0;j<n;j++) {
                        object item=null;
                        try {
                            sessions.GetSession(j,out item);
                            var session=(Session)item;
                            uint target;
                            if(session.GetProcessId(out target)!=0 || target!=(uint)pid) continue;
                            int state; session.GetState(out state);
                            float volume; bool muted;
                            ((SessionVolume)item).GetMasterVolume(out volume);
                            ((SessionVolume)item).GetMute(out muted);
                            float peak=-1;
                            try { ((SessionMeter)item).GetPeakValue(out peak); } catch(Exception) {}
                            string status=state==1 ? "active" : state==0 ? "inactive" : "expired";
                            output.WriteLine(String.Format(CultureInfo.InvariantCulture,"{0},{1},{2},{3:F2},{4},{5:F6}",
                                Sink.Now()*100,pid,status,100.0f*volume,muted?1:0,peak));
                            matches++;
                        } catch(COMException) { failures++; }
                        finally { Release(item); }
                    }
                } catch(COMException) { failures++; }
                finally { Release(sessions); Release(manager); Release(endpoint); }
            }
        } finally { Release(list); Release(devices); }
        if(matches==0) output.WriteLine("{0},{1},{2},,,",Sink.Now()*100,pid,
            failures>0?"unavailable":"not_found");
        output.Flush();
    }
    public static void Launch(int pid) {
        Thread thread=new Thread(delegate() {
            try {
                using(var log=new StreamWriter(new FileStream("session.csv",FileMode.CreateNew,FileAccess.Write,FileShare.Read))) {
                    log.WriteLine("qpc_ns,pid,state,volume_pct,muted,peak");
                    for(int i=0;!File.Exists("stop");i++) {
                        try { Inspect(pid,log); }
                        catch(Exception ex) {
                            log.WriteLine("{0},{1},error_{2:X8},,,",Sink.Now()*100,pid,Marshal.GetHRForException(ex));
                            log.Flush();
                        }
                        Thread.Sleep(i<60 ? 250 : 30000);
                    }
                }
            } catch(Exception e) { Console.Error.WriteLine("Session diagnostics failed: "+e.GetType().Name); }
        });
        thread.IsBackground=true;
        thread.SetApartmentState(ApartmentState.MTA);
        thread.Start();
    }
}
[ComVisible(true), ClassInterface(ClassInterfaceType.None)]
public sealed class Handler : Completion, IAgileObject {
    [DllImport("Mmdevapi.dll", ExactSpelling=true, CharSet=CharSet.Unicode)]
    static extern int ActivateAudioInterfaceAsync(string target, ref Guid iid, ref Activation options,
        [MarshalAs(UnmanagedType.Interface)] Completion cb, out AsyncOp op);
    readonly ManualResetEvent done = new ManualResetEvent(false);
    Client client;
    Exception failure;
    public int ActivateCompleted(AsyncOp op) {
        try {
            int hr; object result;
            op.GetActivateResult(out hr, out result);
            Marshal.ThrowExceptionForHR(hr);
            client = (Client)result;
        } catch (Exception e) { failure=e; }
        finally { done.Set(); }
        return 0;
    }
    public Client Open(int pid) {
        var a = new Activation { vt=65, size=12, data=Marshal.AllocHGlobal(12) };
        try {
            // AUDIOCLIENT_ACTIVATION_TYPE_PROCESS_LOOPBACK, process ID, INCLUDE_TARGET_PROCESS_TREE
            Marshal.Copy(new int[]{1,pid,0}, 0, a.data, 3);
            Guid iid=typeof(Client).GUID;
            AsyncOp op;
            Marshal.ThrowExceptionForHR(ActivateAudioInterfaceAsync(@"VAD\Process_Loopback",ref iid,ref a,this,out op));
            if (!done.WaitOne(8000)) throw new TimeoutException("Process loopback activation timed out");
            GC.KeepAlive(op);
            if (failure != null) throw failure;
            return client;
        } finally { Marshal.FreeHGlobal(a.data); }
    }
}

// Raw 48 kHz stereo PCM avoids the 4 GiB RIFF limit. Timestamps use the same
// monotonic QPC clock as perf_counter_ns in the Windows Python supervisor.
public sealed class Sink : IDisposable {
    public const int Rate=48000;
    readonly FileStream pcm = new FileStream("audio.s16",FileMode.CreateNew,FileAccess.Write,FileShare.Read,65536);
    readonly StreamWriter csv = new StreamWriter(new FileStream("audio.csv",FileMode.CreateNew,FileAccess.Write,FileShare.Read));
    readonly byte[] zeros=new byte[Rate*4];
    long frames=0, origin=-1, updates=0, missing=0, trimmed=0, anomalies=0, invalid=0, start;
    int peak=0;
    public static long Now() { return (long)((decimal)Stopwatch.GetTimestamp()*10000000 / Stopwatch.Frequency); }
    public Sink(long start100ns) {
        start=start100ns;
        csv.WriteLine("origin100ns,frames,peak,inserted,trimmed,discontinuities,bad_timestamps,now100ns");
        csv.Flush();
    }
    void Report() {
        pcm.Flush();
        csv.WriteLine("{0},{1},{2},{3},{4},{5},{6},{7}",origin,frames,peak,missing,trimmed,anomalies,invalid,Now());
        csv.Flush(); peak=0; updates=frames+Rate;
    }
    public void Write(byte[] b, int count, long stamp, uint flags, long receipt) {
        if (count<=0) return;
        if ((flags & 1)!=0) anomalies++;
        // Invalid QPC packets continue from the preceding packet if possible.
        if ((flags & 4)!=0 || stamp<=0 || stamp>receipt+1000000 || stamp<start-10000000) {
            invalid++;
            stamp = receipt-count*10000000L/Rate;
            if(origin>=0 && Math.Abs(stamp-origin-frames*10000000L/Rate)<1000000)
                stamp=origin+frames*10000000L/Rate;
        }
        if(origin<0) origin=stamp;
        long delta=(stamp-origin)*Rate/10000000L-frames;
        // Leave sub-buffer jitter alone. Preserve actual gaps, including muted playback.
        if(delta>Rate/50) {
            if (delta>Rate*3600L*24L) throw new InvalidDataException("Unexpected audio timestamp jump");
            missing+=delta;
            while(delta>0) { int n=(int)Math.Min(delta,Rate); pcm.Write(zeros,0,n*4); frames+=n; delta-=n; }
        }
        int skip=delta < -Rate/50 ? (int)Math.Min(count,-delta) : 0;
        trimmed+=skip;
        for(int i=skip*4;i<count*4;i+=2) peak=Math.Max(peak,Math.Abs((int)(short)(b[i]|(b[i+1]<<8))));
        pcm.Write(b,skip*4,(count-skip)*4);
        frames+=count-skip;
        if(frames>=updates) Report();
    }
    public void Dispose() { Report(); pcm.Dispose(); csv.Dispose(); }
}
public static class MainProgram {
    static readonly string Installed=Path.GetFullPath(Path.Combine(
        Environment.GetEnvironmentVariable("SIT_GAME_DIR") ??
        Path.Combine(Environment.GetEnvironmentVariable("SIT_STEAM_DIR") ??
            @"C:\Program Files (x86)\Steam", @"steamapps\common\Loop Odyssey"), "LoopOdyssey.exe"));
    static bool Stop() { return File.Exists("stop"); }
    static Process FindGame() {
        while(!Stop()) {
            foreach(Process p in Process.GetProcessesByName("LoopOdyssey")) {
                try { if(!p.HasExited && String.Equals(p.MainModule.FileName,Installed,StringComparison.OrdinalIgnoreCase)) return p; }
                catch (System.ComponentModel.Win32Exception) {}
                catch (InvalidOperationException) {}
                p.Dispose();
            }
            Thread.Sleep(60);
        }
        return null;
    }
    static void Run(Process game, bool checkOnly) {
        int pid=game.Id;
        if (!checkOnly) File.WriteAllText("game.pid",pid.ToString());
        Client client=new Handler().Open(pid);
        if(game.HasExited) throw new Exception("Game exited during activation");
        Wave wave=new Wave { tag=1, channels=2, rate=Sink.Rate, bytes=Sink.Rate*4, align=4, bits=16 };
        // Shared mode, LOOPBACK | EVENTCALLBACK | AUTOCONVERTPCM
        client.Initialize(0,0x80060000u,0,0,ref wave,IntPtr.Zero);
        Guid iid=typeof(Capture).GUID; object result;
        client.GetService(ref iid,out result);
        Capture capture=(Capture)result;
        using(var ready=new AutoResetEvent(false))
        using(var sink=checkOnly ? null : new Sink(Sink.Now())) {
            client.SetEventHandle(ready.SafeWaitHandle.DangerousGetHandle());
            var data=new byte[Sink.Rate*4];
            client.Start();
            try {
                if (checkOnly) {
                    // Exercise the capture COM interface for the silent helper itself.
                    // Never read or persist any audio data in this check.
                    ready.WaitOne(200);
                    uint queued;
                    capture.GetNextPacketSize(out queued);
                    Console.WriteLine("Self PID only. Process loopback activation, initialization, start and queue query succeeded. No packets read. Queued frames: "+queued);
                    return;
                }
                Console.WriteLine("PROCESS_LOOPBACK_ACTIVE pid="+pid);
                AudioDiagnostic.Launch(pid);
                while(!Stop() && !game.HasExited) {
                    ready.WaitOne(50);
                    uint n,flags; ulong pos,stamp; IntPtr ptr;
                    while(true) {
                        capture.GetNextPacketSize(out n);
                        if(n==0) break;
                        int hr=capture.GetBuffer(out ptr,out n,out flags,out pos,out stamp);
                        Marshal.ThrowExceptionForHR(hr);
                        if (n==0) break;
                        long receipt=Sink.Now();
                        try {
                            int len=checked((int)n*4);
                            if (len>data.Length) data=new byte[len];
                            if ((flags & 2)!=0) Array.Clear(data,0,len);
                            else Marshal.Copy(ptr,data,0,len);
                        } finally { capture.ReleaseBuffer(n); }
                        sink.Write(data,(int)n,(long)stamp,flags,receipt);
                    }
                }
            } finally { client.Stop(); }
        }
    }
    // Generates test pulses directly in memory. No device or game access.
    static void Test(long baseTime,int seconds) {
        using(var sink=new Sink(baseTime)) {
            byte[] packet=new byte[480*4];
            for(int block=0;block<seconds*100;block++) {
                if(block>=20 && block<30) continue;
                Array.Clear(packet,0,packet.Length);
                if(block%100==50) for(int i=0;i<480;i++){
                    short value=(short)(9000*Math.Sin(2*Math.PI*i/48));
                    packet[4*i]=packet[4*i+2]=(byte)value;
                    packet[4*i+1]=packet[4*i+3]=(byte)(value>>8);
                }
                long stamp=baseTime+block*100000L;
                sink.Write(packet,480,stamp,0,stamp+100000);
            }
        }
    }
    [MTAThread]
    public static int Main(string[] args) {
        try {
            if(IntPtr.Size!=8 || Marshal.SizeOf(typeof(Activation))!=24 || Marshal.SizeOf(typeof(Wave))!=18) throw new PlatformNotSupportedException();
            if(args.Length==3 && args[0]=="synthetic") Test(long.Parse(args[1]),int.Parse(args[2]));
            else if(args.Length==1 && args[0]=="wait") { using(var p=FindGame()) { if(p!=null) Run(p,false); } }
            else if(args.Length==1 && args[0]=="check") { using(var p=Process.GetCurrentProcess()) Run(p,true); }
            else return 2;
            return 0;
        } catch(Exception ex) { Console.Error.WriteLine(ex.ToString()); return 1; }
    }
}
