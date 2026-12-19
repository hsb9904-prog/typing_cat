Add-Type -AssemblyName System.Drawing

$sourcePath = Join-Path $PSScriptRoot 'assets\icons\app_icon_source.png'
$outputPath = Join-Path $PSScriptRoot 'assets\icons\icon.ico'
$source = [System.Drawing.Image]::FromFile($sourcePath)
$sizes = @(16, 32, 48, 256)
$images = [System.Collections.Generic.List[byte[]]]::new()

foreach ($size in $sizes) {
    $bitmap = [System.Drawing.Bitmap]::new($size, $size, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $graphics = [System.Drawing.Graphics]::FromImage($bitmap)
    $graphics.Clear([System.Drawing.Color]::Transparent)
    $graphics.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $graphics.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality
    $graphics.DrawImage($source, 0, 0, $size, $size)
    $graphics.Dispose()

    $memory = [System.IO.MemoryStream]::new()
    $writer = [System.IO.BinaryWriter]::new($memory)
    $pixelBytes = $size * $size * 4
    $maskStride = [int]([Math]::Ceiling($size / 32.0) * 4)
    $maskBytes = $maskStride * $size
    $writer.Write([UInt32]40)                 # BITMAPINFOHEADER
    $writer.Write([Int32]$size)
    $writer.Write([Int32]($size * 2))        # XOR + AND mask height
    $writer.Write([UInt16]1)
    $writer.Write([UInt16]32)
    $writer.Write([UInt32]0)
    $writer.Write([UInt32]($pixelBytes + $maskBytes))
    $writer.Write([Int32]0); $writer.Write([Int32]0)
    $writer.Write([UInt32]0); $writer.Write([UInt32]0)

    # ICO DIB color rows are stored bottom-up in BGRA order.
    for ($y = $size - 1; $y -ge 0; $y--) {
        for ($x = 0; $x -lt $size; $x++) {
            $pixel = $bitmap.GetPixel($x, $y)
            $writer.Write($pixel.B); $writer.Write($pixel.G)
            $writer.Write($pixel.R); $writer.Write($pixel.A)
        }
    }
    $writer.Write([byte[]]::new($maskBytes))
    $writer.Flush()
    $images.Add($memory.ToArray())
    $writer.Dispose(); $memory.Dispose(); $bitmap.Dispose()
}
$source.Dispose()

$stream = [System.IO.File]::Create($outputPath)
$writer = [System.IO.BinaryWriter]::new($stream)
$writer.Write([UInt16]0); $writer.Write([UInt16]1); $writer.Write([UInt16]$sizes.Count)
$offset = 6 + 16 * $sizes.Count
for ($i = 0; $i -lt $sizes.Count; $i++) {
    $size = $sizes[$i]
    $dimension = if ($size -eq 256) { [byte]0 } else { [byte]$size }
    $writer.Write($dimension); $writer.Write($dimension)
    $writer.Write([byte]0); $writer.Write([byte]0)
    $writer.Write([UInt16]1); $writer.Write([UInt16]32)
    $writer.Write([UInt32]$images[$i].Length); $writer.Write([UInt32]$offset)
    $offset += $images[$i].Length
}
foreach ($image in $images) { $writer.Write($image) }
$writer.Dispose(); $stream.Dispose()
Write-Host "Created BMP-based $outputPath with 16, 32, 48, and 256 pixel entries."


