# Shared clipboard contract for the Windows native acceptance entrypoints.
# The caller loads Windows Forms and Drawing and runs in an interactive STA.
if (-not ('NativeAcceptanceClipboard' -as [type])) {
    Add-Type @'
using System.Runtime.InteropServices;
public static class NativeAcceptanceClipboard {
    [DllImport("user32.dll")] public static extern uint GetClipboardSequenceNumber();
}
'@
}

# GetDataObject may wrap a delayed-rendered OLE clipboard owner. Capture
# the data while that owner is still current, before publishing a paste.
# Never retain a live IDataObject as the restoration snapshot.
function Read-ClipboardSnapshot {
    $sequence = [NativeAcceptanceClipboard]::GetClipboardSequenceNumber()
    $source = [Windows.Forms.Clipboard]::GetDataObject()
    $hadUnicode = [Windows.Forms.Clipboard]::ContainsText([Windows.Forms.TextDataFormat]::UnicodeText)
    $unicode = if ($hadUnicode) { [Windows.Forms.Clipboard]::GetText([Windows.Forms.TextDataFormat]::UnicodeText) } else { $null }
    $frozen = $null
    $formats = @()
    if ($null -ne $source) {
        $formats = @($source.GetFormats($false))
        if ($formats.Count -gt 0) {
            $frozen = [Windows.Forms.DataObject]::new()
            foreach ($format in $formats) {
                $data = $source.GetData([string]$format, $false)
                # Keep all advertised native formats that can be detached.
                # Fail before editing if a format cannot be safely copied.
                if ($null -eq $data) { throw 'An original clipboard format could not be materialized.' }
                if ($data -is [string] -or $data.GetType().IsValueType) { $copy = $data }
                elseif ($data -is [byte[]] -or $data -is [string[]]) { $copy = $data.Clone() }
                elseif ($data -is [IO.MemoryStream]) { $copy = [IO.MemoryStream]::new($data.ToArray()) }
                elseif ($data -is [Drawing.Image]) { $copy = $data.Clone() }
                elseif ($data -is [Collections.Specialized.StringCollection]) {
                    $copy = [Collections.Specialized.StringCollection]::new()
                    foreach ($item in $data) { [void]$copy.Add($item) }
                } else { throw 'An original clipboard format cannot be safely detached.' }
                $frozen.SetData([string]$format, $false, $copy)
            }
            if ($hadUnicode -and $formats -contains [Windows.Forms.DataFormats]::UnicodeText) {
                # Save the immutable text read from the original clipboard,
                # not a potentially lazy conversion on the source object.
                $frozen.SetData([Windows.Forms.DataFormats]::UnicodeText, $false, [string]$unicode)
            }
        }
    }
    if ([NativeAcceptanceClipboard]::GetClipboardSequenceNumber() -ne $sequence) {
        return $null
    }
    if ($hadUnicode -and $null -eq $frozen) { throw 'The original UnicodeText could not be captured.' }
    return @{ data = $frozen; had_unicode = $hadUnicode; unicode = $unicode; formats = $formats }
}

function Save-Clipboard {
    for ($attempt = 0; $attempt -lt 3; $attempt++) {
        $snapshot = Read-ClipboardSnapshot
        if ($null -ne $snapshot) { return $snapshot }
        Start-Sleep -Milliseconds 40
    }
    throw 'The clipboard changed while the original data was being captured.'
}

function Restore-Clipboard($Snapshot) {
    if ($null -eq $Snapshot.data) { [Windows.Forms.Clipboard]::Clear() }
    else { [Windows.Forms.Clipboard]::SetDataObject($Snapshot.data, $true, 5, 50) }
    $hasUnicode = [Windows.Forms.Clipboard]::ContainsText([Windows.Forms.TextDataFormat]::UnicodeText)
    if ($hasUnicode -ne $Snapshot.had_unicode) { throw 'The previous clipboard UnicodeText presence was not restored.' }
    if ($Snapshot.had_unicode -and [Windows.Forms.Clipboard]::GetText([Windows.Forms.TextDataFormat]::UnicodeText) -cne $Snapshot.unicode) {
        throw 'The previous clipboard UnicodeText content was not restored.'
    }
    if ($Snapshot.formats.Count) {
        $actual = [Windows.Forms.Clipboard]::GetDataObject()
        foreach ($format in $Snapshot.formats) {
            if ($null -eq $actual -or -not $actual.GetDataPresent([string]$format, $false)) {
                throw 'An original native clipboard format was not restored.'
            }
        }
    }
}
