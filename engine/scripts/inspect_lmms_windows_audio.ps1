# Read-only enumeration through LMMS's own PortAudio library; no capture/playback.
param([string]$LmmsDirectory = "$env:LOCALAPPDATA\Programs\LMMS")
$ErrorActionPreference = 'Stop'
$env:PATH = "$LmmsDirectory;$env:PATH"
Add-Type @'
using System;
using System.Runtime.InteropServices;
public static class LmmsPortAudio {
    [StructLayout(LayoutKind.Sequential)] public struct Host {
        public int version, type; public IntPtr name;
        public int count, defaultInput, defaultOutput;
    }
    [StructLayout(LayoutKind.Sequential)] public struct Device {
        public int version; public IntPtr name;
        public int host, maxInput, maxOutput;
        public double lowInput, lowOutput, highInput, highOutput, rate;
    }
    [DllImport("libportaudio-2.dll")] public static extern int Pa_Initialize();
    [DllImport("libportaudio-2.dll")] public static extern int Pa_Terminate();
    [DllImport("libportaudio-2.dll")] public static extern int Pa_GetHostApiCount();
    [DllImport("libportaudio-2.dll")] public static extern IntPtr Pa_GetHostApiInfo(int index);
    [DllImport("libportaudio-2.dll")] public static extern IntPtr Pa_GetDeviceInfo(int index);
}
'@
$result = [LmmsPortAudio]::Pa_Initialize()
if ($result -ne 0) { throw "PortAudio initialization failed: $result" }
try {
    $devices = for ($i = 0; $i -lt [LmmsPortAudio]::Pa_GetHostApiCount(); $i++) {
        $hostInfo = [Runtime.InteropServices.Marshal]::PtrToStructure(
            [LmmsPortAudio]::Pa_GetHostApiInfo($i), [type][LmmsPortAudio+Host])
        if ($hostInfo.defaultOutput -lt 0) { continue }
        $deviceInfo = [Runtime.InteropServices.Marshal]::PtrToStructure(
            [LmmsPortAudio]::Pa_GetDeviceInfo($hostInfo.defaultOutput), [type][LmmsPortAudio+Device])
        [pscustomobject]@{
            backend = [Runtime.InteropServices.Marshal]::PtrToStringAnsi($hostInfo.name)
            device = [Runtime.InteropServices.Marshal]::PtrToStringAnsi($deviceInfo.name)
            defaultLowOutputMs = $deviceInfo.lowOutput * 1000
            defaultRate = $deviceInfo.rate
            outputChannels = $deviceInfo.maxOutput
        }
    }
    @($devices) | ConvertTo-Json -Depth 3
} finally { [void][LmmsPortAudio]::Pa_Terminate() }
