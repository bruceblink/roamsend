param([Parameter(Mandatory = $true)][string]$EvidenceDirectory, [switch]$ClipboardSelfTest)

# A local stdin/stdout driver for test-desktop-native.py. It operates the real
# Windows accessibility tree and common file dialogs. No application bridge is used.
$ErrorActionPreference = 'Stop'
[Console]::InputEncoding = [Text.UTF8Encoding]::new($false)
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
Add-Type @'
using System;
using System.Runtime.InteropServices;
using System.Text;
public static class NativeAcceptanceWin {
    [StructLayout(LayoutKind.Sequential)] public struct Rect { public int Left, Top, Right, Bottom; }
    [StructLayout(LayoutKind.Sequential)] public struct Point { public int X, Y; }
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out Rect r);
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out Rect r);
    [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref Point p);
    [DllImport("user32.dll")] public static extern bool ScreenToClient(IntPtr h, ref Point p);
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
    [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int w, int d, uint f);
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr dc, uint f);
    [DllImport("user32.dll")] public static extern IntPtr SendMessage(IntPtr h, uint m, IntPtr w, IntPtr l);
    [DllImport("user32.dll")] public static extern uint GetDpiForWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern IntPtr SetThreadDpiAwarenessContext(IntPtr value);
    [DllImport("user32.dll")] public static extern int GetSystemMetrics(int index);
    [DllImport("user32.dll")] public static extern bool SystemParametersInfo(uint action, uint param, out Rect value, uint flags);
    [DllImport("user32.dll")] public static extern bool IsWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
    private delegate bool EnumWindowCallback(IntPtr h, IntPtr data);
    [DllImport("user32.dll")] private static extern bool EnumWindows(EnumWindowCallback callback, IntPtr data);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] private static extern int GetClassName(IntPtr h, StringBuilder name, int capacity);
    [DllImport("user32.dll")] public static extern bool GetCursorPos(out Point p);
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")] public static extern IntPtr WindowFromPoint(Point p);
    [DllImport("user32.dll")] public static extern void mouse_event(uint flags, uint x, uint y, uint data, UIntPtr extra);
    public static string WindowClass(IntPtr h) {
        var name = new StringBuilder(256);
        GetClassName(h, name, name.Capacity);
        return name.ToString();
    }
    public static IntPtr[] VisibleDialogs(uint pid) {
        var result = new System.Collections.Generic.List<IntPtr>();
        EnumWindowCallback callback = delegate(IntPtr h, IntPtr data) {
            uint owner;
            GetWindowThreadProcessId(h, out owner);
            if (owner == pid && IsWindowVisible(h) && WindowClass(h) == "#32770")
                result.Add(h);
            return true;
        };
        if (!EnumWindows(callback, IntPtr.Zero)) throw new InvalidOperationException("Native window enumeration failed.");
        return result.ToArray();
    }
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
    [DllImport("user32.dll")] public static extern IntPtr GetAncestor(IntPtr h, uint flags);
    [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint message, IntPtr w, IntPtr l);
    public static void Click(IntPtr h, int x, int y) {
        var p = new Point { X = x, Y = y }; ScreenToClient(h, ref p);
        var l = (IntPtr)((p.X & 65535) | ((p.Y & 65535) << 16));
        SendMessage(h, 0x0200, IntPtr.Zero, l);
        SendMessage(h, 0x0201, (IntPtr)1, l);
        SendMessage(h, 0x0202, IntPtr.Zero, l);
    }
    public static void Wheel(IntPtr h, int x, int y, int delta) {
        SendMessage(h, 0x020A, (IntPtr)(delta << 16), (IntPtr)((x & 65535) | ((y & 65535) << 16)));
    }
}
public static class NativeAcceptanceDisplay {
    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    public struct Mode {
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 32)] public string DeviceName;
        public ushort SpecVersion, DriverVersion, Size, DriverExtra;
        public uint Fields;
        public int PositionX, PositionY;
        public uint DisplayOrientation, DisplayFixedOutput;
        public short Color, Duplex, YResolution, TTOption, Collate;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 32)] public string FormName;
        public ushort LogPixels;
        public uint BitsPerPel, PelsWidth, PelsHeight, DisplayFlags, DisplayFrequency;
        public uint ICMMethod, ICMIntent, MediaType, DitherType, Reserved1, Reserved2, PanningWidth, PanningHeight;
    }
    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    private static extern bool EnumDisplaySettings(string device, int index, ref Mode mode);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    private static extern int ChangeDisplaySettings(ref Mode mode, uint flags);
    public static Mode Current() {
        var mode = new Mode { Size = (ushort)Marshal.SizeOf(typeof(Mode)) };
        if (!EnumDisplaySettings(null, -1, ref mode)) throw new InvalidOperationException("Cannot read the active display mode.");
        return mode;
    }
    public static Mode[] Supported() {
        var modes = new System.Collections.Generic.List<Mode>();
        for (int index = 0; index < 4096; index++) {
            var mode = new Mode { Size = (ushort)Marshal.SizeOf(typeof(Mode)) };
            if (!EnumDisplaySettings(null, index, ref mode)) break;
            modes.Add(mode);
        }
        return modes.ToArray();
    }
    public static int Apply(Mode mode, bool test) {
        mode.DriverExtra = 0;
        mode.Fields = 0x007c0000; // bits/pixel, width, height, display flags, frequency
        return ChangeDisplaySettings(ref mode, test ? 2u : 0u);
    }
}
'@
[void][NativeAcceptanceWin]::SetThreadDpiAwarenessContext([IntPtr](-4))
if ([Threading.Thread]::CurrentThread.GetApartmentState() -ne 'STA') { throw 'Windows native driver requires -Sta.' }
if (-not [Environment]::UserInteractive) { throw 'Windows native driver requires an interactive desktop.' }
$script:handle = [IntPtr]::Zero
$script:targetProcess = $null
$script:mainWindows = @{}
$script:pendingPickers = @{}
$script:originalDisplayMode = [NativeAcceptanceDisplay]::Current()
$script:displayChanged = $false
$script:displayEvidence = [ordered]@{
    method = 'EnumDisplaySettings / ChangeDisplaySettings; temporary mode, no registry update'
    original = $script:originalDisplayMode; changes = @(); restored = $null
}

. (Join-Path $PSScriptRoot 'native-windows-clipboard.ps1')

function Test-ClipboardSnapshot {
    $saved = Save-Clipboard
    try {
        $before = 'native-clipboard-sentinel-' + [char]::ConvertFromUtf32(0x1F680)
        $fixture = [Windows.Forms.DataObject]::new()
        $fixture.SetData([Windows.Forms.DataFormats]::UnicodeText, $false, $before)
        $fixture.SetData([Windows.Forms.DataFormats]::Rtf, $false, '{\rtf1 native-clipboard-sentinel}')
        [Windows.Forms.Clipboard]::SetDataObject($fixture, $true)
        $snapshot = Save-Clipboard
        [Windows.Forms.Clipboard]::SetText('temporary paste')
        Restore-Clipboard $snapshot
        $actual = [Windows.Forms.Clipboard]::GetDataObject()
        if ($actual.GetData([Windows.Forms.DataFormats]::Rtf, $false) -cne '{\rtf1 native-clipboard-sentinel}') {
            throw 'The original RTF fixture was not restored.'
        }
        [Windows.Forms.Clipboard]::Clear()
        $empty = Save-Clipboard
        [Windows.Forms.Clipboard]::SetText('temporary paste')
        Restore-Clipboard $empty
        if ([Windows.Forms.Clipboard]::ContainsText()) { throw 'The empty clipboard fixture was not restored.' }
        [Console]::WriteLine('Windows native clipboard snapshot: UnicodeText, RTF and absence verified.')
    } finally {
        Restore-Clipboard $saved
    }
}

if ($ClipboardSelfTest) {
    Test-ClipboardSnapshot
    exit 0
}
$originalClipboard = Save-Clipboard

function Installed-FontEvidence {
    $collection = [Drawing.Text.InstalledFontCollection]::new()
    try {
        $families = @()
        foreach ($family in $collection.Families) {
            try {
                $families += [ordered]@{
                    family = $family.Name
                    Regular = $family.IsStyleAvailable([Drawing.FontStyle]::Regular)
                    Bold = $family.IsStyleAvailable([Drawing.FontStyle]::Bold)
                    Italic = $family.IsStyleAvailable([Drawing.FontStyle]::Italic)
                    BoldItalic = $family.IsStyleAvailable([Drawing.FontStyle]::Bold -bor [Drawing.FontStyle]::Italic)
                }
            } finally { $family.Dispose() }
        }
        return @($families | Sort-Object { $_.family })
    } finally { $collection.Dispose() }
}

function Write-DisplayEvidence {
    $script:displayEvidence.current = [NativeAcceptanceDisplay]::Current()
    $script:displayEvidence.work_area = Work-Area
    $script:displayEvidence | ConvertTo-Json -Depth 6 | Set-Content -Encoding UTF8 (Join-Path $EvidenceDirectory 'windows-display.json')
}

function Display-Bounds {
    return [Drawing.Rectangle]::new([NativeAcceptanceWin]::GetSystemMetrics(76), [NativeAcceptanceWin]::GetSystemMetrics(77),
        [NativeAcceptanceWin]::GetSystemMetrics(78), [NativeAcceptanceWin]::GetSystemMetrics(79))
}

function Work-Area {
    $rect = [NativeAcceptanceWin+Rect]::new()
    # SPI_GETWORKAREA: primary monitor work area, excluding taskbar.
    if (-not [NativeAcceptanceWin]::SystemParametersInfo(0x0030, 0, [ref]$rect, 0)) {
        throw 'Cannot read the real desktop work area.'
    }
    return [Drawing.Rectangle]::FromLTRB($rect.Left, $rect.Top, $rect.Right, $rect.Bottom)
}

function Ensure-DisplaySize([int]$Width, [int]$Height) {
    $bounds = Work-Area
    if ($bounds.Width -ge $Width -and $bounds.Height -ge $Height) { return }
    $supported = @([NativeAcceptanceDisplay]::Supported())
    $script:displayEvidence.supported_sizes = @($supported | ForEach-Object { "$($_.PelsWidth)x$($_.PelsHeight)@$($_.DisplayFrequency)" } | Sort-Object -Unique)
    $candidates = @($supported | Where-Object {
        $_.PelsWidth -ge $Width -and $_.PelsHeight -ge $Height -and $_.BitsPerPel -ge 32
    } | Sort-Object @{ Expression = { [long]$_.PelsWidth * $_.PelsHeight } }, @{ Expression = { -[int]$_.DisplayFrequency } })
    foreach ($mode in $candidates) {
        $tested = [NativeAcceptanceDisplay]::Apply($mode, $true)
        if ($tested -ne 0) { continue }
        $applied = [NativeAcceptanceDisplay]::Apply($mode, $false)
        $script:displayEvidence.changes += @{ requested = $mode; result = $applied; at_utc = [DateTime]::UtcNow.ToString('o') }
        if ($applied -eq 0) {
            $script:displayChanged = $true
            Start-Sleep -Milliseconds 400
            $bounds = Work-Area
            Write-DisplayEvidence
            if ($bounds.Width -ge $Width -and $bounds.Height -ge $Height) { return }
        }
    }
    Write-DisplayEvidence
    throw "No real supported display work area can contain the requested ${Width}x${Height} native client. Inspect windows-display.json."
}

function Native-Geometry {
    $outer = [NativeAcceptanceWin+Rect]::new()
    $client = [NativeAcceptanceWin+Rect]::new()
    $origin = [NativeAcceptanceWin+Point]::new()
    if (-not [NativeAcceptanceWin]::GetWindowRect($script:handle, [ref]$outer) -or
        -not [NativeAcceptanceWin]::GetClientRect($script:handle, [ref]$client) -or
        -not [NativeAcceptanceWin]::ClientToScreen($script:handle, [ref]$origin)) {
        throw 'Cannot measure the actual native frame and client.'
    }
    return @{
        frame = [Drawing.Rectangle]::FromLTRB($outer.Left, $outer.Top, $outer.Right, $outer.Bottom)
        client = [Drawing.Rectangle]::new($origin.X, $origin.Y, $client.Right - $client.Left, $client.Bottom - $client.Top)
    }
}

function Place-NativeClient([int]$Width, [int]$Height) {
    [void][NativeAcceptanceWin]::ShowWindow($script:handle, 9)
    for ($attempt = 0; $attempt -lt 3; $attempt++) {
        $geometry = Native-Geometry
        $frameWidth = $Width + $geometry.frame.Width - $geometry.client.Width
        $frameHeight = $Height + $geometry.frame.Height - $geometry.client.Height
        Ensure-DisplaySize $frameWidth $frameHeight
        # Display/DPI changes may change the native decoration margins.
        $geometry = Native-Geometry
        $frameWidth = $Width + $geometry.frame.Width - $geometry.client.Width
        $frameHeight = $Height + $geometry.frame.Height - $geometry.client.Height
        $work = Work-Area
        if ($work.Width -lt $frameWidth -or $work.Height -lt $frameHeight) { continue }
        $placed = [NativeAcceptanceWin]::SetWindowPos($script:handle, [IntPtr]::Zero,
            $work.Left, $work.Top, $frameWidth, $frameHeight, 0x0014)
        if (-not $placed) { throw 'SetWindowPos rejected the requested native frame.' }
        Start-Sleep -Milliseconds 300
        $actual = Native-Geometry
        $work = Work-Area
        if ($actual.client.Width -eq $Width -and $actual.client.Height -eq $Height -and
            $work.Contains($actual.frame) -and $work.Contains($actual.client)) {
            $script:displayEvidence.last_placement = @{ frame = $actual.frame; client = $actual.client; work_area = $work }
            Write-DisplayEvidence
            return
        }
    }
    throw 'The real desktop work area cannot contain the complete requested native frame and client.'
}

function Ensure-InteractiveClient {
    $geometry = Native-Geometry
    $work = Work-Area
    if (-not $work.Contains($geometry.frame) -or -not $work.Contains($geometry.client)) {
        Place-NativeClient $geometry.client.Width $geometry.client.Height
    }
}

function Roots {
    $condition = [Windows.Automation.PropertyCondition]::new(
        [Windows.Automation.AutomationElement]::ProcessIdProperty, $script:targetProcess.Id)
    return [Windows.Automation.AutomationElement]::RootElement.FindAll(
        [Windows.Automation.TreeScope]::Children, $condition)
}

function Main-Window {
    $targetPid = $script:targetProcess.Id
    if ($script:mainWindows.ContainsKey($targetPid)) {
        $cached = [IntPtr]$script:mainWindows[$targetPid]
        $ownerPid = [uint32]0
        [void][NativeAcceptanceWin]::GetWindowThreadProcessId($cached, [ref]$ownerPid)
        if ([NativeAcceptanceWin]::IsWindow($cached) -and $ownerPid -eq $targetPid) { return $cached }
        $script:mainWindows.Remove($targetPid)
    }
    foreach ($root in (Roots)) {
        if ($root.Current.Name -eq 'RoamSend' -and $root.Current.ControlType -eq [Windows.Automation.ControlType]::Window -and $root.Current.NativeWindowHandle) {
            $handle = [IntPtr]$root.Current.NativeWindowHandle
            $script:mainWindows[$targetPid] = $handle
            return $handle
        }
    }
    throw 'The native PID has no accessible RoamSend main window.'
}

function Elements($Root) {
    return $Root.FindAll([Windows.Automation.TreeScope]::Descendants, [Windows.Automation.Condition]::TrueCondition)
}

function Matches($Element, $Match) {
    if ($null -eq $Element -or $null -eq $Match) { return $false }
    $current = $Element.Current
    if ($null -eq $current.ControlType) { return $false }
    if ($Match.role -and $current.ControlType.ProgrammaticName -ne ('ControlType.' + $Match.role)) { return $false }
    $name = [string]$current.Name
    if ($Match.name -and $name -ne $Match.name) { return $false }
    if ($Match.contains -and -not $name.Contains([string]$Match.contains)) { return $false }
    if ($Match.control) {
        $pattern = $null
        $supported = switch ($Match.control) {
            'toggle' { $Element.TryGetCurrentPattern([Windows.Automation.TogglePattern]::Pattern, [ref]$pattern) }
            'choice' { $current.ControlType -eq [Windows.Automation.ControlType]::ComboBox -and ($Element.TryGetCurrentPattern([Windows.Automation.ExpandCollapsePattern]::Pattern, [ref]$pattern) -or $Element.TryGetCurrentPattern([Windows.Automation.InvokePattern]::Pattern, [ref]$pattern)) }
            'option' { $Element.TryGetCurrentPattern([Windows.Automation.SelectionItemPattern]::Pattern, [ref]$pattern) -or $Element.TryGetCurrentPattern([Windows.Automation.InvokePattern]::Pattern, [ref]$pattern) }
        }
        if (-not $supported) { return $false }
    }
    return [bool](($Match.id -and $current.AutomationId -eq $Match.id) -or $Match.name -or $Match.contains)
}

function Find-Visible($Match, $Within = $null) {
    $roots = if ($null -ne $Within) { @($Within) } else { @(Roots) }
    $matches = @()
    foreach ($root in $roots) {
        if ($null -eq $root) { continue }
        foreach ($element in (Elements $root)) {
            if ($null -eq $element) { continue }
            try {
                if (($Match.include_offscreen -or -not $element.Current.IsOffscreen) -and (Matches $element $Match)) { $matches += $element }
            } catch [Windows.Automation.ElementNotAvailableException] {
                # Retry only a subsequent read; never replay a UI mutation.
            }
        }
    }
    if ($Match.id) {
        $identified = @()
        $available = @()
        foreach ($element in $matches) {
            try {
                if ($element.Current.AutomationId -eq $Match.id) { $identified += $element }
                $available += $element
            } catch [Windows.Automation.ElementNotAvailableException] {}
        }
        $matches = if ($identified.Count) { @($identified) } else { @($available) }
    }
    if ($matches.Count) {
        $index = if ($null -ne $Match.occurrence) { [int]$Match.occurrence } else { 0 }
        return $matches[$index]
    }
    return $null
}

function Scroll-Main([int]$Delta) {
    $rect = [NativeAcceptanceWin+Rect]::new()
    [void][NativeAcceptanceWin]::GetWindowRect($script:handle, [ref]$rect)
    # The pointer is placed in the observed workspace, never at a guessed button.
    [NativeAcceptanceWin]::Wheel($script:handle,
        $rect.Left + [int](($rect.Right - $rect.Left) * 0.75),
        $rect.Top + [int](($rect.Bottom - $rect.Top) * 0.5), $Delta)
}

function Find-Control($Match, [bool]$Scroll = $true) {
    $found = Find-Visible $Match
    if ($null -ne $found -or -not $Scroll) { return $found }
    Scroll-Main 12000
    for ($step = 0; $step -lt 40; $step++) {
        Start-Sleep -Milliseconds 70
        $found = Find-Visible $Match
        if ($null -ne $found) { return $found }
        Scroll-Main -240
    }
    return $null
}

function Required-Control($Match, [bool]$Scroll = $true) {
    $control = Find-Control $Match $Scroll
    if ($null -eq $control) { throw "Native control unavailable: $($Match | ConvertTo-Json -Compress)" }
    return $control
}

function Positioned-Choice($Match) {
    $control = Required-Control $Match
    $client = [NativeAcceptanceWin+Rect]::new()
    $origin = [NativeAcceptanceWin+Point]::new()
    if (-not [NativeAcceptanceWin]::GetClientRect($script:handle, [ref]$client) -or
        -not [NativeAcceptanceWin]::ClientToScreen($script:handle, [ref]$origin)) {
        throw 'The real native client bounds are unavailable for choice positioning.'
    }
    $width = $client.Right - $client.Left; $height = $client.Bottom - $client.Top
    $middle = $origin.Y + $height / 2
    for ($step = 0; $step -lt 20; $step++) {
        $bounds = $control.Current.BoundingRectangle
        if ($bounds.IsEmpty -or $bounds.Width -le 0 -or $bounds.Height -le 0) { throw 'The native choice has no real bounding rectangle.' }
        $center = $bounds.Y + $bounds.Height / 2
        $contained = $bounds.Left -ge $origin.X -and $bounds.Top -ge $origin.Y -and
            $bounds.Right -le ($origin.X + $width) -and $bounds.Bottom -le ($origin.Y + $height)
        if ($contained -and [Math]::Abs($center - $middle) -le $height * 0.15) { return $control }
        # Use real wheel events in the observed workspace. A partially visible
        # anchor must not open a popup beyond the native client edge.
        $delta = if ($center -gt $middle) { -120 } else { 120 }
        Scroll-Main $delta
        Start-Sleep -Milliseconds 80
        $control = Required-Control $Match $false
    }
    throw 'The native choice could not be placed fully inside the middle of the client viewport.'
}

function Activate($Control) {
    if (-not $Control.Current.IsEnabled) { throw 'The requested native control is disabled.' }
    $pattern = $null
    if ($Control.TryGetCurrentPattern([Windows.Automation.InvokePattern]::Pattern, [ref]$pattern)) {
        $pattern.Invoke()
    } elseif ($Control.TryGetCurrentPattern([Windows.Automation.SelectionItemPattern]::Pattern, [ref]$pattern)) {
        $pattern.Select()
    } elseif ($Control.TryGetCurrentPattern([Windows.Automation.ExpandCollapsePattern]::Pattern, [ref]$pattern)) {
        $pattern.Expand()
    } else {
        $bounds = $Control.Current.BoundingRectangle
        if ($bounds.IsEmpty -or $bounds.Width -le 0 -or $bounds.Height -le 0) { throw 'The control has no clickable native bounds.' }
        $native = $Control.Current.NativeWindowHandle
        $handle = if ($native) { [IntPtr]$native } else { $script:handle }
        [NativeAcceptanceWin]::Click($handle, [int]($bounds.X + $bounds.Width / 2), [int]($bounds.Y + $bounds.Height / 2))
    }
}

function Read-Value($Control) {
    $pattern = $null
    if ($Control.TryGetCurrentPattern([Windows.Automation.ValuePattern]::Pattern, [ref]$pattern)) { return $pattern.Current.Value }
    if ($Control.TryGetCurrentPattern([Windows.Automation.TextPattern]::Pattern, [ref]$pattern)) { return $pattern.DocumentRange.GetText(-1) }
    throw 'The native control exposes neither ValuePattern nor TextPattern; its accessible Name is not its input value.'
}

function Summary($Control) {
    try {
        if ($null -eq $Control) { return $null }
        $current = $Control.Current
        $roleName = [string]$current.ControlType.ProgrammaticName
        if ([string]::IsNullOrEmpty($roleName)) { return $null }
        $result = [ordered]@{
            name = $current.Name; id = $current.AutomationId
            role = $roleName.Replace('ControlType.', '')
            enabled = $current.IsEnabled; offscreen = $current.IsOffscreen
            focused = $current.HasKeyboardFocus; process_id = $current.ProcessId
            native_window_handle = $current.NativeWindowHandle
        }
        $bounds = $current.BoundingRectangle
        if (-not $bounds.IsEmpty) { $result.bounds = @{ x = $bounds.X; y = $bounds.Y; width = $bounds.Width; height = $bounds.Height } }
        $patterns = [ordered]@{
            Invoke = [Windows.Automation.InvokePattern]::Pattern
            SelectionItem = [Windows.Automation.SelectionItemPattern]::Pattern
            ExpandCollapse = [Windows.Automation.ExpandCollapsePattern]::Pattern
            Toggle = [Windows.Automation.TogglePattern]::Pattern
        }
        $actionPatterns = @()
        foreach ($name in $patterns.Keys) {
            $available = $null
            if ($Control.TryGetCurrentPattern($patterns[$name], [ref]$available)) { $actionPatterns += $name }
        }
        $result.raw_enabled = $current.IsEnabled
        $result.action_count = $actionPatterns.Count
        $result.action_patterns = $actionPatterns
        $pattern = $null
        if ($Control.TryGetCurrentPattern([Windows.Automation.SelectionItemPattern]::Pattern, [ref]$pattern) -and $null -ne $pattern) {
            $result.selected = $pattern.Current.IsSelected
        }
        $pattern = $null
        if ($Control.TryGetCurrentPattern([Windows.Automation.TogglePattern]::Pattern, [ref]$pattern) -and $null -ne $pattern) {
            $result.checked = $pattern.Current.ToggleState -eq [Windows.Automation.ToggleState]::On
        }
        return $result
    } catch [Windows.Automation.ElementNotAvailableException] {
        return $null
    }
}

function Edit-Identity($Control) {
    $current = $Control.Current
    if ($current.ControlType -ne [Windows.Automation.ControlType]::Edit -or
        $current.ProcessId -ne $script:targetProcess.Id) {
        throw 'The native edit does not belong to the target process.'
    }
    $native = [IntPtr]$current.NativeWindowHandle
    $owner = if ($native -ne [IntPtr]::Zero) { [NativeAcceptanceWin]::GetAncestor($native, 2) } else { $script:handle }
    if ($native -eq [IntPtr]::Zero -and -not $current.AutomationId) {
        throw 'The virtual native edit has no stable AutomationId.'
    }
    return @{
        processId = $current.ProcessId; id = $current.AutomationId
        native = $native; owner = $owner
    }
}

function Focused-Edit($Identity) {
    # AccessKit may replace a UIA provider object during a focus or input
    # update. Obtain the focused element from UIA again, not the old object.
    $deadline = [DateTime]::UtcNow.AddSeconds(2)
    while ([DateTime]::UtcNow -lt $deadline) {
        try {
            if ([NativeAcceptanceWin]::GetForegroundWindow() -ne $Identity.owner) {
                Start-Sleep -Milliseconds 40
                continue
            }
            $focused = [Windows.Automation.AutomationElement]::FocusedElement
            # Some UIA providers expose the focused virtual node only in
            # their refreshed subtree. Accept it only with the same exact ID,
            # process, live focus and owner checks below.
            if ($Identity.native -eq [IntPtr]::Zero -and
                ($null -eq $focused -or $focused.Current.AutomationId -cne $Identity.id)) {
                $condition = [Windows.Automation.PropertyCondition]::new(
                    [Windows.Automation.AutomationElement]::AutomationIdProperty, $Identity.id)
                $main = [Windows.Automation.AutomationElement]::FromHandle($Identity.owner)
                $matches = @($main.FindAll([Windows.Automation.TreeScope]::Descendants, $condition) |
                    Where-Object { $_.Current.HasKeyboardFocus -and $_.Current.ProcessId -eq $Identity.processId })
                if ($matches.Count -eq 1) { $focused = $matches[0] }
            }
            if ($null -ne $focused) {
                $current = $focused.Current
                if ($current.ProcessId -eq $Identity.processId -and
                    $current.ControlType -eq [Windows.Automation.ControlType]::Edit -and
                    $current.HasKeyboardFocus -and
                    $current.AutomationId -ceq $Identity.id -and
                    ([IntPtr]$current.NativeWindowHandle) -eq $Identity.native) {
                    # A native picker field has a distinct HWND; a virtual
                    # NSH field must still belong to the target main window.
                    $owner = if ($Identity.native -ne [IntPtr]::Zero) {
                        [NativeAcceptanceWin]::GetAncestor($Identity.native, 2)
                    } else {
                        $ancestor = $focused
                        while ($null -ne $ancestor -and $ancestor.Current.NativeWindowHandle -eq 0) {
                            $ancestor = [Windows.Automation.TreeWalker]::RawViewWalker.GetParent($ancestor)
                        }
                        if ($null -ne $ancestor) {
                            [NativeAcceptanceWin]::GetAncestor([IntPtr]$ancestor.Current.NativeWindowHandle, 2)
                        } else { [IntPtr]::Zero }
                    }
                    if ($owner -eq $Identity.owner) { return $focused }
                }
            }
        } catch [Windows.Automation.ElementNotAvailableException] {
            # Retry only the read. Never replay a paste or other mutation.
        }
        Start-Sleep -Milliseconds 40
    }
    throw 'The requested native edit did not retain verified keyboard focus.'
}

function Edit-Text($Control, [string]$Value, [bool]$VerifyAccepted) {
    $clipboardBefore = Save-Clipboard
    try {
        $identity = Edit-Identity $Control
        [void][NativeAcceptanceWin]::SetForegroundWindow($identity.owner)
        $Control.SetFocus()
        $null = Focused-Edit $identity
        # NSH's UIA string ValuePattern can expose a setter without delivering
        # an input event. Use the same keyboard path as a desktop user.
        if ($Value.Length) {
            [Windows.Forms.Clipboard]::SetText($Value)
            [Windows.Forms.SendKeys]::SendWait('^a^v')
        } else {
            [Windows.Forms.SendKeys]::SendWait('^a{BACKSPACE}')
        }
        # Preserve the paste source for a bounded interval. Rejection and
        # clearing probes delegate their outcome to explicit case assertions.
        $settle = [DateTime]::UtcNow.AddSeconds(1)
        while ([DateTime]::UtcNow -lt $settle) {
            $null = Focused-Edit $identity
            Start-Sleep -Milliseconds 40
        }
        if ($VerifyAccepted) {
            $confirmed = $false
            $deadline = [DateTime]::UtcNow.AddSeconds(3)
            while ([DateTime]::UtcNow -lt $deadline) {
                $live = Focused-Edit $identity
                try {
                    $observed = [string](Read-Value $live)
                } catch [Windows.Automation.ElementNotAvailableException] {
                    Start-Sleep -Milliseconds 40
                    continue
                }
                $null = Focused-Edit $identity
                if ($observed -ceq $Value) {
                    $confirmed = $true
                    break
                }
                Start-Sleep -Milliseconds 40
            }
            if (-not $confirmed) { throw 'The complete native input value did not match the requested accepted edit.' }
        }
    } finally {
        Restore-Clipboard $clipboardBefore
    }
    $mechanism = if ($Value.Length) { 'Native Ctrl+A / clipboard paste' } else { 'Native Ctrl+A / BackSpace' }
    $result = @{
        dispatched = $true; focus_confirmed = $true; clipboard_restored = $true
        clipboard_restore_verified = 'UnicodeText content or its absence, original native format presence'
        other_clipboard_formats_verified = $false; input_mechanism = $mechanism
    }
    if ($VerifyAccepted) {
        $result.accepted = $true
        $result.exact_native_value_confirmed = $true
        $result.confirmed_utf8_bytes = [Text.Encoding]::UTF8.GetByteCount($Value)
    } else {
        $result.accepted = $null; $result.confirmed_value = $null
        $result.verification_delegated = $true; $result.bounded_settle_ms = 1000
    }
    return $result
}

function Set-Text($Control, [string]$Value) {
    return (Edit-Text $Control $Value $true)
}

# Independent Win32 enumeration covers native common item dialogs that UIA
# temporarily omits. All candidates still require the same live owner/PID checks.
function Native-PickerWindows {
    $handles = [Collections.Generic.HashSet[IntPtr]]::new()
    foreach ($handle in [NativeAcceptanceWin]::VisibleDialogs([uint32]$script:targetProcess.Id)) {
        if ($handle -ne $script:handle) { [void]$handles.Add($handle) }
    }
    foreach ($root in (Roots)) {
        if ($null -eq $root) { continue }
        $condition = [Windows.Automation.PropertyCondition]::new(
            [Windows.Automation.AutomationElement]::ControlTypeProperty, [Windows.Automation.ControlType]::Window)
        $candidates = @($root) + @($root.FindAll([Windows.Automation.TreeScope]::Descendants, $condition))
        foreach ($candidate in $candidates) {
            if ($null -eq $candidate) { continue }
            try {
                $current = $candidate.Current
                $handle = [IntPtr]$current.NativeWindowHandle
                if ($current.ControlType -ne [Windows.Automation.ControlType]::Window -or
                    $handle -eq [IntPtr]::Zero -or $handle -eq $script:handle -or
                    -not [NativeAcceptanceWin]::IsWindow($handle) -or
                    -not [NativeAcceptanceWin]::IsWindowVisible($handle) -or $current.IsOffscreen) { continue }
                $ownerPid = [uint32]0
                [void][NativeAcceptanceWin]::GetWindowThreadProcessId($handle, [ref]$ownerPid)
                if ($ownerPid -eq $script:targetProcess.Id -and $current.ProcessId -eq $script:targetProcess.Id) {
                    [void]$handles.Add($handle)
                }
            } catch [Windows.Automation.ElementNotAvailableException] {}
        }
    }
    return @($handles)
}

function Write-PickerObservation([string]$Stage, $Handles) {
    $items = @()
    foreach ($item in @($Handles)) {
        $h = [IntPtr]$item
        $ownerPid = [uint32]0
        [void][NativeAcceptanceWin]::GetWindowThreadProcessId($h, [ref]$ownerPid)
        $items += @{ hwnd = $h.ToInt64(); pid = $ownerPid
            class = [NativeAcceptanceWin]::WindowClass($h)
            root_owner = [NativeAcceptanceWin]::GetAncestor($h, 3).ToInt64()
            visible = [NativeAcceptanceWin]::IsWindowVisible($h) }
    }
    $record = @{ utc = [DateTime]::UtcNow.ToString('o'); stage = $Stage
        pid = $script:targetProcess.Id; main = $script:handle.ToInt64()
        foreground = [NativeAcceptanceWin]::GetForegroundWindow().ToInt64()
        candidates = $items }
    # No clipboard, paths, ticket values, or UIA names are included.
    $record | ConvertTo-Json -Compress -Depth 5 | Add-Content -Encoding UTF8 (Join-Path $EvidenceDirectory 'windows-picker-observations.jsonl')
}

function Position-ExplicitButton($Match) {
    # UIA can label a scrollable child as visible even when its entire real
    # rectangle is below the native client. Scroll without activating it.
    for ($step = 0; $step -lt 20; $step++) {
        if ([NativeAcceptanceWin]::GetForegroundWindow() -ne $script:handle) {
            throw 'The native button workspace lost its foreground before scrolling.'
        }
        $control = Required-Control $Match $false
        $current = $control.Current
        $bounds = $current.BoundingRectangle
        $client = [NativeAcceptanceWin+Rect]::new()
        $origin = [NativeAcceptanceWin+Point]::new()
        if ($current.AutomationId -cne $Match.id -or
            $current.ControlType -ne [Windows.Automation.ControlType]::Button -or
            $current.ProcessId -ne $script:targetProcess.Id -or $current.IsOffscreen -or
            -not $current.IsEnabled -or $bounds.IsEmpty -or $bounds.Width -le 0 -or $bounds.Height -le 0 -or
            -not [NativeAcceptanceWin]::GetClientRect($script:handle, [ref]$client) -or
            -not [NativeAcceptanceWin]::ClientToScreen($script:handle, [ref]$origin)) {
            throw 'The exact native button cannot be positioned.'
        }
        $bottom = $origin.Y + $client.Bottom - $client.Top
        if ($bounds.Left -lt $origin.X -or $bounds.Right -gt ($origin.X + $client.Right - $client.Left)) {
            throw 'The native button has unreachable horizontal bounds.'
        }
        # Geometry-only evidence, never localized names, clipboard or tickets.
        $inside = $bounds.Top -ge $origin.Y -and $bounds.Bottom -le $bottom
        $observation = @{ operation = 'explicit_button_position'; target_id = $Match.id
            step = $step; inside = $inside; bounds = @{ top = $bounds.Top; bottom = $bounds.Bottom }
            client = @{ top = $origin.Y; bottom = $bottom } }
        $observation | ConvertTo-Json -Compress -Depth 4 | Add-Content -Encoding UTF8 (Join-Path $EvidenceDirectory 'windows-picker-observations.jsonl')
        if ($inside) { return }
        $delta = if ($bounds.Top -lt $origin.Y) { 120 } else { -120 }
        Scroll-Main $delta
        Start-Sleep -Milliseconds 80
    }
    throw 'The exact native button could not be positioned inside the client viewport.'
}

function Click-VerifiedButton($Match, [string]$PickerAction = '', [bool]$PopupOption = $false, [bool]$ComboTrigger = $false, [bool]$PositionExplicit = $false) {
    $expectedRole = if ($PopupOption) { [Windows.Automation.ControlType]::ListItem } elseif ($ComboTrigger) { [Windows.Automation.ControlType]::ComboBox } else { [Windows.Automation.ControlType]::Button }
    $namedTarget = $PopupOption -or $ComboTrigger
    if (($PopupOption -and $ComboTrigger) -or ($namedTarget -and (-not $Match.name -or $PickerAction))) {
        throw 'Invalid native popup or combobox request.'
    }
    function Matches-ClickTarget($Current) {
        if ($namedTarget) { return $Current.ControlType -eq $expectedRole -and $Current.Name -ceq $Match.name }
        return $Current.ControlType -eq $expectedRole -and $Current.AutomationId -ceq $Match.id
    }
    function Resolve-ClickTarget {
        if (-not $namedTarget) { return (Required-Control $Match $false) }
        $found = @()
        foreach ($root in (Roots)) {
            if ($null -eq $root) { continue }
            foreach ($element in (Elements $root)) {
                if ($null -eq $element) { continue }
                try {
                    $c = $element.Current
                    if ((Matches-ClickTarget $c) -and $c.ProcessId -eq $script:targetProcess.Id -and
                        $c.IsEnabled -and -not $c.IsOffscreen) { $found += $element }
                } catch [Windows.Automation.ElementNotAvailableException] {}
            }
        }
        if ($found.Count -ne 1) { throw 'The exact visible native popup item is missing or ambiguous.' }
        return $found[0]
    }
    # A client inside the monitor can still overlap the taskbar.
    if (-not $namedTarget) { Ensure-InteractiveClient; $null = Required-Control $Match }
    $control = Resolve-ClickTarget
    $current = $control.Current
    if (-not (Matches-ClickTarget $current) -or $current.ProcessId -ne $script:targetProcess.Id -or
        $current.IsOffscreen -or -not $current.IsEnabled) {
        throw 'The exact visible native button is unavailable.'
    }
    [void][NativeAcceptanceWin]::SetForegroundWindow($script:handle)
    $deadline = [DateTime]::UtcNow.AddSeconds(2)
    while ([NativeAcceptanceWin]::GetForegroundWindow() -ne $script:handle -and [DateTime]::UtcNow -lt $deadline) {
        Start-Sleep -Milliseconds 40
    }
    if ($PositionExplicit) {
        if ($namedTarget -or $PickerAction -or -not $Match.id) { throw 'Invalid explicit button positioning request.' }
        Position-ExplicitButton $Match
    }
    $control = Resolve-ClickTarget
    $current = $control.Current
    $bounds = $current.BoundingRectangle
    $client = [NativeAcceptanceWin+Rect]::new()
    $origin = [NativeAcceptanceWin+Point]::new()
    if (-not (Matches-ClickTarget $current) -or $current.ProcessId -ne $script:targetProcess.Id -or
        $current.IsOffscreen -or -not $current.IsEnabled -or $bounds.IsEmpty -or
        $bounds.Width -le 0 -or $bounds.Height -le 0 -or
        -not [NativeAcceptanceWin]::GetClientRect($script:handle, [ref]$client) -or
        -not [NativeAcceptanceWin]::ClientToScreen($script:handle, [ref]$origin)) {
        throw 'The live native button geometry cannot be verified.'
    }
    $x = [int]($bounds.X + $bounds.Width / 2)
    $y = [int]($bounds.Y + $bounds.Height / 2)
    if ($x -lt $origin.X -or $y -lt $origin.Y -or
        $x -ge ($origin.X + $client.Right - $client.Left) -or
        $y -ge ($origin.Y + $client.Bottom - $client.Top)) {
        throw 'The native button center is outside the actual client.'
    }
    $point = [NativeAcceptanceWin+Point]::new()
    $point.X = $x; $point.Y = $y
    $previous = [NativeAcceptanceWin+Point]::new()
    if (-not [NativeAcceptanceWin]::GetCursorPos([ref]$previous)) {
        throw 'The original cursor position is unavailable.'
    }
    try {
        if (-not [NativeAcceptanceWin]::SetCursorPos($x, $y)) { throw 'Native pointer positioning failed.' }
        $hit = [NativeAcceptanceWin]::WindowFromPoint($point)
        if ($hit -eq [IntPtr]::Zero -or [NativeAcceptanceWin]::GetAncestor($hit, 2) -ne $script:handle -or
            [NativeAcceptanceWin]::GetForegroundWindow() -ne $script:handle) {
            $hitPid = [uint32]0
            if ($hit -ne [IntPtr]::Zero) { [void][NativeAcceptanceWin]::GetWindowThreadProcessId($hit, [ref]$hitPid) }
            $observation = @{ operation = 'button_hit_rejected'; target_id = $Match.id
                point = @{ x = $x; y = $y }; hit_hwnd = $hit.ToInt64(); hit_pid = $hitPid
                hit_class = [NativeAcceptanceWin]::WindowClass($hit)
                main = $script:handle.ToInt64()
                foreground = [NativeAcceptanceWin]::GetForegroundWindow().ToInt64()
                geometry = (Native-Geometry); work_area = (Work-Area) }
            $observation | ConvertTo-Json -Compress -Depth 6 | Add-Content -Encoding UTF8 (Join-Path $EvidenceDirectory 'windows-picker-observations.jsonl')
            throw 'The native button is not in the actual foreground target window.'
        }
        # Confirm the live accessibility hit, permitting a text child of the button.
        $node = [Windows.Automation.AutomationElement]::FromPoint([Windows.Point]::new($x, $y))
        $confirmed = $false
        for ($depth = 0; $depth -lt 16 -and $null -ne $node; $depth++) {
            if ($node.Current.ProcessId -ne $script:targetProcess.Id) { break }
            if ((Matches-ClickTarget $node.Current) -and
                $node.Current.IsEnabled -and -not $node.Current.IsOffscreen) { $confirmed = $true; break }
            $node = [Windows.Automation.TreeWalker]::RawViewWalker.GetParent($node)
        }
        if (-not $confirmed -or [NativeAcceptanceWin]::GetForegroundWindow() -ne $script:handle) {
            throw 'The native pointer did not hit the exact intended button.'
        }
        $actual = [NativeAcceptanceWin+Point]::new()
        if (-not [NativeAcceptanceWin]::GetCursorPos([ref]$actual) -or
            $actual.X -ne $x -or $actual.Y -ne $y -or
            [NativeAcceptanceWin]::GetAncestor([NativeAcceptanceWin]::WindowFromPoint($actual), 2) -ne $script:handle) {
            throw 'The native pointer or target window changed before activation.'
        }
        # A rejected hit never opened a picker and must not poison the next case.
        if ($PickerAction) { $script:pendingPickers[$script:targetProcess.Id] = $PickerAction }
        [NativeAcceptanceWin]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero)
        [NativeAcceptanceWin]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero)
    } finally {
        [void][NativeAcceptanceWin]::SetCursorPos($previous.X, $previous.Y)
    }
}

function Chunk-Expansion($Match) {
    $found = @()
    foreach ($root in (Roots)) {
        if ($null -eq $root) { continue }
        foreach ($element in (Elements $root)) {
            if ($null -eq $element) { continue }
            try {
                $current = $element.Current
                if ($current.Name -ceq $Match.name -and
                    $current.ControlType -eq [Windows.Automation.ControlType]::ComboBox -and
                    $current.ProcessId -eq $script:targetProcess.Id -and
                    $current.IsEnabled -and -not $current.IsOffscreen) { $found += $element }
            } catch [Windows.Automation.ElementNotAvailableException] {}
        }
    }
    if ($found.Count -ne 1) { return $null }
    $pattern = $null
    try {
        if ($found[0].TryGetCurrentPattern([Windows.Automation.ExpandCollapsePattern]::Pattern, [ref]$pattern) -and
            $null -ne $pattern) { return [string]$pattern.Current.ExpandCollapseState }
    } catch [Windows.Automation.ElementNotAvailableException] {}
    return $null
}

function Live-Picker([IntPtr]$Handle) {
    $ownerPid = [uint32]0
    [void][NativeAcceptanceWin]::GetWindowThreadProcessId($Handle, [ref]$ownerPid)
    if (-not [NativeAcceptanceWin]::IsWindow($Handle) -or
        -not [NativeAcceptanceWin]::IsWindowVisible($Handle) -or
        $ownerPid -ne $script:targetProcess.Id -or
        [NativeAcceptanceWin]::GetAncestor($Handle, 3) -ne $script:handle -or
        [NativeAcceptanceWin]::GetForegroundWindow() -ne $Handle) {
        throw 'The native picker is not the live foreground modal owned by the intended main window.'
    }
    return [Windows.Automation.AutomationElement]::FromHandle($Handle)
}

function Wait-PickerClosed([IntPtr]$Handle, [double]$Seconds) {
    $deadline = [DateTime]::UtcNow.AddSeconds($Seconds)
    while ([DateTime]::UtcNow -lt $deadline) {
        if ((-not [NativeAcceptanceWin]::IsWindow($Handle) -or
             -not [NativeAcceptanceWin]::IsWindowVisible($Handle)) -and
            [NativeAcceptanceWin]::GetForegroundWindow() -eq $script:handle) { return $true }
        Start-Sleep -Milliseconds 80
    }
    return $false
}

function Dialog($Request) {
    $pidKey = $script:targetProcess.Id
    if (-not $script:pendingPickers.ContainsKey($pidKey)) {
        throw 'No verified picker-opening action precedes this request.'
    }
    $action = $script:pendingPickers[$pidKey]
    $expectedKind = if ($action -in @('choose_folder', 'choose_save', 'save_diagnostics')) { 'directory' } else { 'file' }
    $dialogHandle = [IntPtr]::Zero
    $accepted = $false
    try {
        if ($Request.kind -ne $expectedKind) { throw 'The picker request does not match its opening action.' }
        $deadline = [DateTime]::UtcNow.AddSeconds(12)
        while ([DateTime]::UtcNow -lt $deadline) {
            $handles = @(Native-PickerWindows)
            if ($handles.Count -gt 1) {
                Write-PickerObservation 'ambiguous' $handles
                throw 'Multiple live native picker candidates; refusing an ambiguous modal.'
            }
            if ($handles.Count -eq 1 -and [NativeAcceptanceWin]::GetForegroundWindow() -eq [IntPtr]$handles[0]) {
                $dialogHandle = [IntPtr]$handles[0]
                break
            }
            Start-Sleep -Milliseconds 100
        }
        Write-PickerObservation 'discovery' @(Native-PickerWindows)
        if ($dialogHandle -eq [IntPtr]::Zero) { throw 'A real foreground Windows file picker did not appear.' }
        $dialog = Live-Picker $dialogHandle
        $title = $dialog.Current.Name
        $path = [IO.Path]::GetFullPath([string]$Request.path)
        if ($Request.kind -eq 'directory') {
            [Windows.Forms.SendKeys]::SendWait('%d')
            Start-Sleep -Milliseconds 100
            $address = [Windows.Automation.AutomationElement]::FocusedElement
            if ($null -eq $address -or $address.Current.ControlType -ne [Windows.Automation.ControlType]::Edit -or
                (Edit-Identity $address).owner -ne $dialogHandle) { throw 'The native folder picker address field did not accept focus.' }
            $null = Set-Text $address $path
            $null = Live-Picker $dialogHandle
            [Windows.Forms.SendKeys]::SendWait('{ENTER}')
            Start-Sleep -Milliseconds 300
        } else {
            $entry = Find-Visible ([pscustomobject]@{ id = '1001'; name = 'File name:'; role = 'Edit' }) $dialog
            if ($null -eq $entry) {
                [Windows.Forms.SendKeys]::SendWait('%n')
                Start-Sleep -Milliseconds 100
                $entry = [Windows.Automation.AutomationElement]::FocusedElement
            }
            if ($null -eq $entry -or $entry.Current.ControlType -ne [Windows.Automation.ControlType]::Edit -or
                (Edit-Identity $entry).owner -ne $dialogHandle) { throw 'The native file picker filename field is unavailable.' }
            $null = Set-Text $entry $path
        }
        # Reacquire the modal after navigation; its UIA tree may have changed.
        $dialog = Live-Picker $dialogHandle
        $accept = $null
        if (-not $Request.accept) { throw 'The native picker request has no expected acceptance label.' }
        $accept = Find-Visible ([pscustomobject]@{ id = '1'; name = [string]$Request.accept; role = 'Button' }) $dialog
        if ($null -ne $accept -and $accept.Current.AutomationId -ne '1') {
            throw 'The expected native picker label does not identify its IDOK button.'
        }
        if ($null -eq $accept -or -not $accept.Current.IsEnabled -or $accept.Current.IsOffscreen -or
            $accept.Current.ProcessId -ne $pidKey) { throw 'The native file picker acceptance button is unavailable or disabled.' }
        $null = Live-Picker $dialogHandle
        $pattern = $null
        if (-not $accept.TryGetCurrentPattern([Windows.Automation.InvokePattern]::Pattern, [ref]$pattern)) {
            throw 'The verified native picker acceptance button has no InvokePattern.'
        }
        $pattern.Invoke()
        if (-not (Wait-PickerClosed $dialogHandle 3)) { throw 'The native file picker did not close and return to its main window.' }
        $accepted = $true
        return @{ title = $title; kind = $Request.kind; mechanism = 'Windows common item dialog / UI Automation / verified dismissal'; native_window_handle = $dialogHandle.ToInt64(); process_id = $pidKey; discovery = 'New PID-validated, foreground, main-window-owned modal'; dismissal_verified = $true }
    } finally {
        # A picker that never became observable is an uncertain operation.
        # Do not open another picker for that PID while it remains unresolved.
        if ($dialogHandle -ne [IntPtr]::Zero) { [void]$script:pendingPickers.Remove($pidKey) }
        if (-not $accepted -and $dialogHandle -ne [IntPtr]::Zero -and [NativeAcceptanceWin]::IsWindowVisible($dialogHandle)) {
            # Cancel only the same identified foreground modal. Never leave a
            # failed receive chooser available to the next diagnostic case.
            try {
                $null = Live-Picker $dialogHandle
                [Windows.Forms.SendKeys]::SendWait('{ESC}')
                if (-not (Wait-PickerClosed $dialogHandle 2)) { throw 'Modal dismissal was not confirmed.' }
            } catch {
                [Console]::Error.WriteLine('Native picker cleanup unconfirmed; later picker actions must reject the remaining modal.')
            }
        }
    }
}

function Capture([string]$Path) {
    [void][NativeAcceptanceWin]::ShowWindow($script:handle, 9)
    [void][NativeAcceptanceWin]::SetForegroundWindow($script:handle)
    Start-Sleep -Milliseconds 250
    $outer = [NativeAcceptanceWin+Rect]::new(); $client = [NativeAcceptanceWin+Rect]::new()
    $origin = [NativeAcceptanceWin+Point]::new()
    [void][NativeAcceptanceWin]::GetWindowRect($script:handle, [ref]$outer)
    [void][NativeAcceptanceWin]::GetClientRect($script:handle, [ref]$client)
    [void][NativeAcceptanceWin]::ClientToScreen($script:handle, [ref]$origin)
    $width = $client.Right - $client.Left; $height = $client.Bottom - $client.Top
    $bitmap = [Drawing.Bitmap]::new($outer.Right - $outer.Left, $outer.Bottom - $outer.Top)
    $graphics = [Drawing.Graphics]::FromImage($bitmap)
    $cropped = $null
    try {
        $dc = $graphics.GetHdc()
        try { $printed = [NativeAcceptanceWin]::PrintWindow($script:handle, $dc, 2) }
        finally { $graphics.ReleaseHdc($dc) }
        $crop = [Drawing.Rectangle]::new($origin.X - $outer.Left, $origin.Y - $outer.Top, $width, $height)
        $cropped = $bitmap.Clone($crop, $bitmap.PixelFormat)
        $colors = [Collections.Generic.HashSet[int]]::new()
        for ($y = 20; $y -lt $height - 20; $y += 19) {
            for ($x = 20; $x -lt $width - 20; $x += 19) { [void]$colors.Add($cropped.GetPixel($x, $y).ToArgb()) }
        }
        if (-not $printed -or $colors.Count -lt 8) { throw 'The native GPU client capture is blank or unavailable.' }
        $cropped.Save($Path, [Drawing.Imaging.ImageFormat]::Png)
        return @{
            method = 'PrintWindow, cropped to GetClientRect / ClientToScreen'
            client = @{ width = $width; height = $height; screen_x = $origin.X; screen_y = $origin.Y }
            outer = @{ x = $outer.Left; y = $outer.Top; width = $bitmap.Width; height = $bitmap.Height }
            crop_origin = @{ x = $crop.X; y = $crop.Y }; dpi = [NativeAcceptanceWin]::GetDpiForWindow($script:handle)
            display = @{ bounds = (Display-Bounds); mode = [NativeAcceptanceDisplay]::Current() }
            sampled_colors = $colors.Count
        }
    } finally {
        if ($null -ne $cropped) { $cropped.Dispose() }
        $graphics.Dispose(); $bitmap.Dispose()
    }
}

function Dispatch($Request) {
    if ($Request.op -eq 'clipboard_read') { return [Windows.Forms.Clipboard]::GetText() }
    if ($Request.op -eq 'clipboard_write') { [Windows.Forms.Clipboard]::SetText([string]$Request.value); return $true }
    $script:targetProcess = Get-Process -Id ([int]$Request.pid)
    $script:targetProcess.Refresh()
    $script:handle = Main-Window
    switch ($Request.op) {
        'tree' {
            $items = @()
            foreach ($root in (Roots)) {
                foreach ($element in (Elements $root)) {
                    $item = Summary $element
                    if ($null -eq $item) { continue }
                    if ($item.name.Length -gt 100) { $item.name = '[long native text redacted]' }
                    $items += $item
                    if ($items.Count -ge 500) { break }
                }
            }
            return $items
        }
        'find' {
            $control = Find-Control $Request.match ([bool]$Request.scroll)
            if ($null -eq $control) { return $null }
            # A UIA provider can replace a painted node between lookup and
            # summary. Retry only read operations against fresh live elements.
            $deadline = [DateTime]::UtcNow.AddSeconds(2)
            do {
                $summary = Summary $control
                if ($null -ne $summary) { return $summary }
                Start-Sleep -Milliseconds 40
                $control = Find-Visible $Request.match
            } while ([DateTime]::UtcNow -lt $deadline)
            return $null
        }
        'activate' {
            $pickerAction = $Request.match.id -in @('choose_send', 'choose_folder', 'choose_save', 'import_ticket', 'save_diagnostics')
            if ($pickerAction) {
                if ($script:pendingPickers.ContainsKey($script:targetProcess.Id) -or @(Native-PickerWindows).Count -ne 0) {
                    throw 'An earlier native picker is still present or pending; refusing to open another.'
                }
                Write-PickerObservation 'before_open' @(Native-PickerWindows)
                if ($Request.match.id -in @('choose_folder', 'choose_save', 'save_diagnostics')) {
                    Click-VerifiedButton $Request.match ([string]$Request.match.id)
                } else {
                    # Preserve the already demonstrated file-open path.
                    [void][NativeAcceptanceWin]::SetForegroundWindow($script:handle)
                    $deadline = [DateTime]::UtcNow.AddSeconds(2)
                    while ([NativeAcceptanceWin]::GetForegroundWindow() -ne $script:handle -and [DateTime]::UtcNow -lt $deadline) {
                        Start-Sleep -Milliseconds 40
                    }
                    if ([NativeAcceptanceWin]::GetForegroundWindow() -ne $script:handle) {
                        throw 'The intended main window could not become the native picker owner.'
                    }
                    $control = Required-Control $Request.match
                    $script:pendingPickers[$script:targetProcess.Id] = [string]$Request.match.id
                    Activate $control
                }
                Write-PickerObservation 'after_open' @(Native-PickerWindows)
            } else {
                Activate (Required-Control $Request.match)
            }
            return $true
        }
        'click_button' {
            Click-VerifiedButton $Request.match '' $false $false $true
            return $true
        }
        'leave_edit' {
            $edit = Required-Control $Request.match $false
            $identity = Edit-Identity $edit
            if ($identity.id -cne $Request.match.id -or $identity.owner -ne $script:handle -or
                [NativeAcceptanceWin]::GetForegroundWindow() -ne $script:handle) {
                throw 'The requested edit is not in the verified foreground main window.'
            }
            $tabSent = $false
            if ($edit.Current.HasKeyboardFocus) {
                $null = Focused-Edit $identity
                [Windows.Forms.SendKeys]::SendWait('{TAB}')
                $tabSent = $true
            }
            $deadline = [DateTime]::UtcNow.AddSeconds(2)
            while ([DateTime]::UtcNow -lt $deadline) {
                $live = Find-Control $Request.match $false
                $focused = [Windows.Automation.AutomationElement]::FocusedElement
                if ($null -eq $focused -or $focused.Current.ProcessId -ne $script:targetProcess.Id -or
                    $focused.Current.IsOffscreen -or -not $focused.Current.HasKeyboardFocus -or
                    $focused.Current.ControlType -eq [Windows.Automation.ControlType]::Edit -or
                    -not $focused.Current.AutomationId) {
                    # A virtual NSH node may not be returned by FocusedElement.
                    # Require a unique freshly enumerated visible focus target.
                    $main = [Windows.Automation.AutomationElement]::FromHandle($script:handle)
                    $liveFocus = @((Elements $main) | Where-Object {
                        $_.Current.ProcessId -eq $script:targetProcess.Id -and $_.Current.HasKeyboardFocus -and
                        -not $_.Current.IsOffscreen -and $_.Current.AutomationId -and
                        $_.Current.ControlType -ne [Windows.Automation.ControlType]::Edit
                    })
                    $focused = if ($liveFocus.Count -eq 1) { $liveFocus[0] } else { $null }
                }
                if ($null -ne $live -and $live.Current.AutomationId -ceq $Request.match.id -and
                    $live.Current.ProcessId -eq $script:targetProcess.Id -and -not $live.Current.HasKeyboardFocus -and
                    $null -ne $focused -and $focused.Current.ProcessId -eq $script:targetProcess.Id -and
                    $focused.Current.HasKeyboardFocus -and -not $focused.Current.IsOffscreen -and
                    $focused.Current.ControlType -ne [Windows.Automation.ControlType]::Edit -and
                    $focused.Current.AutomationId -and $focused.Current.AutomationId -cne $Request.match.id -and
                    [NativeAcceptanceWin]::GetForegroundWindow() -eq $script:handle) {
                    return @{ id = $focused.Current.AutomationId; focused = $true
                        ticket_focus_cleared = $true; tab_sent = $tabSent }
                }
                Start-Sleep -Milliseconds 40
            }
            throw 'The native edit did not lose focus to a verified visible control.'
        }
        'focus' {
            $control = Required-Control $Request.match $false
            if ($control.Current.ProcessId -ne $script:targetProcess.Id -or
                $control.Current.AutomationId -cne $Request.match.id -or
                $control.Current.IsOffscreen -or -not $control.Current.IsEnabled) {
                throw 'The requested visible native focus target is unavailable.'
            }
            [void][NativeAcceptanceWin]::SetForegroundWindow($script:handle)
            if ([NativeAcceptanceWin]::GetForegroundWindow() -ne $script:handle) {
                throw 'The requested native focus target is not in the foreground window.'
            }
            $control.SetFocus()
            $deadline = [DateTime]::UtcNow.AddSeconds(2)
            while ([DateTime]::UtcNow -lt $deadline) {
                $live = Find-Control $Request.match $false
                if ($null -ne $live -and $live.Current.AutomationId -ceq $Request.match.id -and
                    $live.Current.ProcessId -eq $script:targetProcess.Id -and
                    $live.Current.HasKeyboardFocus -and [NativeAcceptanceWin]::GetForegroundWindow() -eq $script:handle) {
                    return (Summary $live)
                }
                Start-Sleep -Milliseconds 40
            }
            throw 'The requested native control did not obtain keyboard focus.'
        }
        'value' { return (Read-Value (Required-Control $Request.match)) }
        'inspect_empty_edit' {
            if ($Request.match.id -ne 'receive-ticket' -or -not $Request.disabled_match) { throw 'The empty-input inspection is restricted to receive-ticket and its receive action.' }
            $control = Required-Control $Request.match
            $value = [string](Read-Value $control)
            $primary = Required-Control $Request.disabled_match
            if ($value.Length -eq 0 -and $primary.Current.IsEnabled) { throw 'The empty native receive input has an enabled receive action.' }
            return @{ empty = $value.Length -eq 0; original_utf8_bytes = [Text.Encoding]::UTF8.GetByteCount($value); mechanism = 'Native UI Automation ValuePattern / TextPattern'; real_edit_performed = $false; undo_restored = $null; clipboard_restored = $null; not_exercised = @('input_undo', 'clipboard_copy_restore') }
        }
        'set_text' { return (Set-Text (Required-Control $Request.match) ([string]$Request.value)) }
        'attempt_text' { return (Edit-Text (Required-Control $Request.match) ([string]$Request.value) $false) }
        'keys' {
            if ($Request.match) { (Required-Control $Request.match).SetFocus() }
            [void][NativeAcceptanceWin]::SetForegroundWindow($script:handle)
            [Windows.Forms.SendKeys]::SendWait([string]$Request.keys); return $true
        }
        'select' {
            $Request.match | Add-Member -NotePropertyName control -NotePropertyValue choice -Force
            if ($Request.match.id -eq 'set_chunk') {
                # The pinned NSH combobox handles a real press by toggling
                # its popup. ExpandCollapse returned without opening it in CI.
                # UIA reports an empty AutomationId for this control; require
                # the exact unique localized ComboBox and verified hit instead.
                Ensure-InteractiveClient
                $null = Positioned-Choice $Request.match
                $expansion = Chunk-Expansion $Request.match
                if ($expansion -eq 'Collapsed') {
                    Click-VerifiedButton $Request.match '' $false $true
                } elseif ($expansion -ne 'Expanded') {
                    throw 'The native chunk combobox expansion state could not be verified.'
                }
                $deadline = [DateTime]::UtcNow.AddSeconds(3)
                do {
                    $expansion = Chunk-Expansion $Request.match
                    if ($expansion -eq 'Expanded') { break }
                    Start-Sleep -Milliseconds 40
                } while ([DateTime]::UtcNow -lt $deadline)
                if ($expansion -ne 'Expanded') { throw 'The native chunk combobox did not expand after its verified press.' }
            } else {
                Activate (Positioned-Choice $Request.match)
            }
            if ($Request.match.id -eq 'language-select') {
                $search = $null
                $deadline = [DateTime]::UtcNow.AddSeconds(5)
                while ([DateTime]::UtcNow -lt $deadline) {
                    $search = Find-Control ([pscustomobject]@{ id = 'language-search'; role = 'Edit' }) $false
                    if ($null -ne $search) { break }
                    Start-Sleep -Milliseconds 50
                }
                if ($null -eq $search) { throw 'The native language popup did not expose its search input.' }
                $null = Set-Text $search ([string]$Request.value)
            }
            $option = $null
            $deadline = [DateTime]::UtcNow.AddSeconds(5)
            while ([DateTime]::UtcNow -lt $deadline) {
                $optionMatch = if ($Request.match.id -eq 'set_chunk') {
                    [pscustomobject]@{ name = [string]$Request.value; role = 'ListItem' }
                } else {
                    [pscustomobject]@{ name = [string]$Request.value; control = 'option' }
                }
                $option = Find-Control $optionMatch $false
                if ($null -ne $option) { break }
                Start-Sleep -Milliseconds 50
            }
            if ($null -eq $option) { throw "The native popup did not expose the requested visible option: $($Request.value)" }
            if ($Request.match.id -eq 'set_chunk') {
                $item = [pscustomobject]@{name = [string]$Request.value; role = 'ListItem'}
                Click-VerifiedButton $item '' $true
                $deadline = [DateTime]::UtcNow.AddSeconds(3)
                do {
                    # Do not allow another mutation while this popup remains
                    # open. All actual persisted values are checked by the case.
                    $live = Find-Visible $item
                    if ($null -eq $live -and (Chunk-Expansion $Request.match) -eq 'Collapsed') { return $true }
                    Start-Sleep -Milliseconds 40
                } while ([DateTime]::UtcNow -lt $deadline)
                throw 'The native chunk option did not dismiss its popup after the verified click.'
            }
            Activate $option; return $true
        }
        'toggle' {
            $Request.match | Add-Member -NotePropertyName control -NotePropertyValue toggle -Force
            $control = Required-Control $Request.match
            $summary = Summary $control
            if ($null -eq $summary -or -not $summary.Contains('checked')) { throw 'The native switch exposes no live TogglePattern.' }
            if ($summary.checked -ne [bool]$Request.value) {
                $pattern = $control.GetCurrentPattern([Windows.Automation.TogglePattern]::Pattern)
                $pattern.Toggle()
            }
            return $true
        }
        'dialog' { return (Dialog $Request) }
        'capture' { return (Capture ([string]$Request.path)) }
        'resize' {
            Place-NativeClient ([int]$Request.width) ([int]$Request.height)
            return $true
        }
        'close' { return [NativeAcceptanceWin]::PostMessage($script:handle, 0x0010, [IntPtr]::Zero, [IntPtr]::Zero) }
        'scroll_top' { Scroll-Main 12000; Start-Sleep -Milliseconds 200; return $true }
        default { throw "Unsupported native operation: $($Request.op)" }
    }
}

try {
    $script:displayEvidence.installed_font_families = @(Installed-FontEvidence)
    Write-DisplayEvidence
    while ($null -ne ($line = [Console]::ReadLine())) {
        try {
            $request = $line | ConvertFrom-Json
            $value = Dispatch $request
            $response = @{ ok = $true; value = $value }
        } catch {
            # Preserve a source location without logging request payloads.
            $response = @{ ok = $false; error = $_.Exception.Message; location = @{
                operation = [string]$request.op; line = $_.InvocationInfo.ScriptLineNumber
                error_id = $_.FullyQualifiedErrorId
            } }
        }
        [Console]::WriteLine(($response | ConvertTo-Json -Depth 12 -Compress))
    }
} finally {
    $cleanupErrors = @()
    try {
        Restore-Clipboard $originalClipboard
    } catch { $cleanupErrors += "Clipboard restoration: $($_.Exception.Message)" }
    try {
        if ($script:displayChanged) {
            $restored = [NativeAcceptanceDisplay]::Apply($script:originalDisplayMode, $false)
            if ($restored -ne 0) { throw "ChangeDisplaySettings restore returned $restored." }
            Start-Sleep -Milliseconds 400
            $actual = [NativeAcceptanceDisplay]::Current()
            foreach ($field in @('PelsWidth', 'PelsHeight', 'BitsPerPel', 'DisplayFlags', 'DisplayFrequency')) {
                if ($actual.$field -ne $script:originalDisplayMode.$field) { throw "The original display $field was not restored." }
            }
        }
        $script:displayEvidence.restored = $true
    } catch {
        $script:displayEvidence.restored = $false
        $cleanupErrors += "Display restoration: $($_.Exception.Message)"
    }
    Write-DisplayEvidence
    if ($cleanupErrors.Count) { throw ($cleanupErrors -join '; ') }
}
