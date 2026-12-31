// Standalone, opt-in diagnostic. Process-specific loopback targets this executable
// itself only. No choice of other targets. Never saves PCM. Writes 120 ms of
// tapered, low-level deterministic noise to the default rendering endpoint once.
using System;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Threading;

public static class LoopbackSelfTest {
    [StructLayout(LayoutKind.Sequential)]
    struct WaveHeader {
        public IntPtr data;
        public uint length, recorded;
        public UIntPtr user;
        public uint flags, loops;
        public IntPtr next, reserved;
    }
    [DllImport("winmm.dll")] static extern uint waveOutOpen(out IntPtr device, uint id,ref Wave format,IntPtr callback,IntPtr instance,uint flags);
    [DllImport("winmm.dll")] static extern uint waveOutPrepareHeader(IntPtr device,IntPtr hdr,int length);
    [DllImport("winmm.dll")] static extern uint waveOutWrite(IntPtr device,IntPtr hdr,int length);
    [DllImport("winmm.dll")] static extern uint waveOutUnprepareHeader(IntPtr device,IntPtr hdr,int length);
    [DllImport("winmm.dll")] static extern uint waveOutClose(IntPtr device);
    [DllImport("winmm.dll")] static extern uint waveOutReset(IntPtr device);
    static void Verify(uint code,string stage) { if(code!=0) throw new Exception(stage+" WinMM error "+code); }
    const int Rate=48000;
    const int Frames=Rate*120/1000;
    const int Amplitude=48;
    static short[] MakeSignal() {
        short[] a=new short[Frames*2];
        Random rng=new Random(723425);
        for(int i=0;i<Frames;i++){
            double ramp=Math.Min(1.0, Math.Min(i,Frames-1-i)/480.0);
            short sample=(short)(rng.Next(-Amplitude,Amplitude+1)*ramp);
            a[i*2]=a[i*2+1]=sample;
        }
        return a;
    }
    [MTAThread]
    public static int Main(string[] args) {
        if(args.Length!=1 || args[0]!="once")return 2;
        IntPtr dev=IntPtr.Zero, hdr=IntPtr.Zero, pcm=IntPtr.Zero;
        int headerSize=Marshal.SizeOf(typeof(WaveHeader));
        bool prepared=false,started=false;
        Client client=null;
        try {
            int pid=Process.GetCurrentProcess().Id;
            client=new Handler().Open(pid);
            Wave wave=new Wave {tag=1,channels=2,rate=Rate,bytes=Rate*4,align=4,bits=16};
            client.Initialize(0,0x80060000u,0,0,ref wave,IntPtr.Zero);
            Guid iid=typeof(Capture).GUID; object result;
            client.GetService(ref iid,out result);
            var capture=(Capture)result;
            var signal=MakeSignal();
            var samples=new short[2*Rate*2];
            int used=0, peak=0;
            using(var ev=new AutoResetEvent(false)) {
                client.SetEventHandle(ev.SafeWaitHandle.DangerousGetHandle());
                client.Start();
                started=true;
                Verify(waveOutOpen(out dev,0xFFFFFFFF,ref wave,IntPtr.Zero,IntPtr.Zero,0),"waveOutOpen");
                pcm=Marshal.AllocHGlobal(signal.Length*2);
                Marshal.Copy(signal,0,pcm,signal.Length);
                hdr=Marshal.AllocHGlobal(headerSize);
                Marshal.StructureToPtr(new WaveHeader {data=pcm,length=(uint)signal.Length*2},hdr,false);
                Verify(waveOutPrepareHeader(dev,hdr,headerSize),"waveOutPrepareHeader");
                prepared=true;
                var watch=Stopwatch.StartNew();
                bool sent=false;
                while(watch.ElapsedMilliseconds<1150 && used<samples.Length) {
                    if(!sent && watch.ElapsedMilliseconds>=200) {
                        Verify(waveOutWrite(dev,hdr,headerSize),"waveOutWrite");
                        sent=true;
                    }
                    ev.WaitOne(20);
                    uint n,flags; ulong pos,qpc; IntPtr data;
                    while(true) {
                        capture.GetNextPacketSize(out n);
                        if(n==0)break;
                        Marshal.ThrowExceptionForHR(capture.GetBuffer(out data,out n,out flags,out pos,out qpc));
                        if(n==0)break;
                        try {
                            int len=Math.Min(samples.Length-used,(int)n*2);
                            if((flags&2)==0) Marshal.Copy(data,samples,used,len);
                            used+=len;
                        } finally {capture.ReleaseBuffer(n);}
                    }
                }
                client.Stop(); started=false;
            }
            int above=0,first=-1,last=-1;
            for(int i=0;i<used;i+=2) {
                int magnitude=Math.Abs((int)samples[i]);
                peak=Math.Max(peak,magnitude);
                if(magnitude>3) {if(first<0) first=i/2; last=i/2; above++;}
            }
            double maxCorr=0;
            if(first>=0) {
                for(int offset=Math.Max(0,first-960);offset<Math.Min(first+240,(used-signal.Length)/2);offset++) {
                    double xx=0,xy=0,yy=0;
                    for(int i=480;i<Frames-480;i++){
                        double x=signal[i*2],y=samples[(i+offset)*2];
                        xx+=x*x;xy+=x*y;yy+=y*y;
                    }
                    if(xx*yy>0)maxCorr=Math.Max(maxCorr,xy/Math.Sqrt(xx*yy));
                }
            }
            Console.WriteLine("self-only loopback PID={0}, generated_peak={1}, duration_ms=120, received_peak={2}, active_samples={3}, span_ms={4:F2}, correlation={5:F5}, packets_frames={6}",pid,Amplitude,peak,above,(last-first)/48.0,maxCorr,used/2);
            return maxCorr>.25 ? 0 : 4;
        } catch(Exception ex) {Console.Error.WriteLine(ex);return 1;}
        finally {
            if(started)client.Stop();
            if(dev!=IntPtr.Zero) {
                waveOutReset(dev);
                if(prepared)waveOutUnprepareHeader(dev,hdr,headerSize);
                waveOutClose(dev);
            }
            if(hdr!=IntPtr.Zero) Marshal.FreeHGlobal(hdr);
            if(pcm!=IntPtr.Zero) Marshal.FreeHGlobal(pcm);
        }
    }
}
