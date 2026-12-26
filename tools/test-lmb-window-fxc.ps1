param(
    [Parameter(Mandatory = $true)][string]$Source
)
$ErrorActionPreference = 'Stop'
# Use the exact OS FXC entry point/profile and flags used by the runtime.
# Extract the actual shader strings; never keep a separate test shader copy.
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
using System.Text;
public static class LmbWindowFxcProbe {
    [DllImport("d3dcompiler_47.dll", CallingConvention = CallingConvention.StdCall, CharSet = CharSet.Ansi, ExactSpelling = true)]
    private static extern int D3DCompile(
        byte[] source, UIntPtr bytes, string name, IntPtr defines, IntPtr include,
        string entry, string target, uint flags1, uint flags2,
        out IntPtr code, out IntPtr errors);
    [UnmanagedFunctionPointer(CallingConvention.StdCall)]
    private delegate IntPtr BufferPointer(IntPtr self);
    [UnmanagedFunctionPointer(CallingConvention.StdCall)]
    private delegate UIntPtr BufferSize(IntPtr self);
    private static UIntPtr Size(IntPtr blob) {
        IntPtr table = Marshal.ReadIntPtr(blob);
        var size = Marshal.GetDelegateForFunctionPointer<BufferSize>(Marshal.ReadIntPtr(table, 4 * IntPtr.Size));
        return size(blob);
    }
    private static string Text(IntPtr blob) {
        if (blob == IntPtr.Zero) return "(no compiler diagnostic)";
        IntPtr table = Marshal.ReadIntPtr(blob);
        var pointer = Marshal.GetDelegateForFunctionPointer<BufferPointer>(Marshal.ReadIntPtr(table, 3 * IntPtr.Size));
        int count = checked((int)Size(blob).ToUInt64());
        return (Marshal.PtrToStringAnsi(pointer(blob), count) ?? "").TrimEnd('\0');
    }
    public static string Compile(string hlsl, string label) {
        byte[] bytes = Encoding.UTF8.GetBytes(hlsl);
        IntPtr code = IntPtr.Zero, errors = IntPtr.Zero;
        try {
            int hr = D3DCompile(bytes, (UIntPtr)(uint)bytes.Length, label, IntPtr.Zero, IntPtr.Zero,
                "main", "cs_5_1", 0, 0, out code, out errors);
            if (hr < 0 || code == IntPtr.Zero)
                throw new InvalidOperationException(String.Format("FXC {0} cs_5_1 failed HRESULT=0x{1:X8}: {2}",
                    label, unchecked((uint)hr), Text(errors)));
            string result = String.Format("FXC {0} cs_5_1 SUCCESS ({1} bytes)", label, Size(code).ToUInt64());
            if (errors != IntPtr.Zero) result += "\n" + Text(errors);
            return result;
        } finally {
            if (errors != IntPtr.Zero) Marshal.Release(errors);
            if (code != IntPtr.Zero) Marshal.Release(code);
        }
    }
}
'@
$raw = Get-Content -LiteralPath $Source -Raw
foreach ($name in @('PREFIX', 'PACKETS', 'MAP')) {
    $marker = 'const ' + $name + ': &str = r#"'
    $begin = $raw.IndexOf($marker, [System.StringComparison]::Ordinal)
    if ($begin -lt 0 -or $raw.LastIndexOf($marker, [System.StringComparison]::Ordinal) -ne $begin) {
        throw "Expected one exact $name shader string"
    }
    $begin += $marker.Length
    $end = $raw.IndexOf('"#;', $begin, [System.StringComparison]::Ordinal)
    if ($end -lt 0) { throw "Unterminated $name shader" }
    $hlsl = $raw.Substring($begin, $end - $begin)
    Write-Output ([LmbWindowFxcProbe]::Compile($hlsl, $name))
}
