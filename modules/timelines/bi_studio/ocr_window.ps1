# SPDX-License-Identifier: Apache-2.0
# Read text from part of a window capture with Windows' built-in OCR (Windows.Media.Ocr, nothing installed):
# crop, scale (x3 by default), black and white, pad, recognise; prints one line per text line.
# Usage: powershell -File ocr_window.ps1 -Png CAPTURE.png -X x -Y y -W w -H h
param([string]$Png, [int]$X, [int]$Y, [int]$W, [int]$H, [int]$Scale = 3, [int]$Cut = 170)
Add-Type -AssemblyName System.Runtime.WindowsRuntime, System.Drawing
$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics, ContentType = WindowsRuntime]
$null = [Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
$asTask = ([System.WindowsRuntimeSystemExtensions].GetMethods() | ? { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
function Await($op, [Type]$t) { $task = $asTask.MakeGenericMethod($t).Invoke($null, @($op)); $task.Wait(-1) | Out-Null; $task.Result }
# crop and scale for small text
$src = [Drawing.Bitmap]::FromFile($Png); $crop = New-Object Drawing.Bitmap ($W * $Scale), ($H * $Scale)
$g = [Drawing.Graphics]::FromImage($crop); $g.InterpolationMode = 'HighQualityBicubic'; $g.DrawImage($src, (New-Object Drawing.Rectangle 0, 0, ($W * $Scale), ($H * $Scale)), (New-Object Drawing.Rectangle $X, $Y, $W, $H), 'Pixel'); $g.Dispose(); $src.Dispose()
for ($yy = 0; $yy -lt $crop.Height; $yy++) { for ($xx = 0; $xx -lt $crop.Width; $xx++) { $c = $crop.GetPixel($xx, $yy); $v = if (($c.R + $c.G + $c.B) / 3 -lt $Cut) { [Drawing.Color]::Black } else { [Drawing.Color]::White }; $crop.SetPixel($xx, $yy, $v) } }
$pad = New-Object Drawing.Bitmap ($crop.Width + 60), ($crop.Height + 60); $g2 = [Drawing.Graphics]::FromImage($pad); $g2.Clear([Drawing.Color]::White); $g2.DrawImage($crop, 30, 30); $g2.Dispose(); $crop.Dispose(); $crop = $pad
$tmp = [IO.Path]::Combine($env:TEMP, "ocr-$PID.png"); $crop.Save($tmp); $crop.Dispose()
$file = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync($tmp)) ([Windows.Storage.StorageFile])
$stream = Await ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
$dec = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
$bmp = Await ($dec.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
$eng = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
$res = Await ($eng.RecognizeAsync($bmp)) ([Windows.Media.Ocr.OcrResult])
$stream.Dispose(); Remove-Item $tmp
$res.Lines | % { $_.Text }



