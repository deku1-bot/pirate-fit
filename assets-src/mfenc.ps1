# Encode a video to H.264 High / AAC MP4 with the Windows Media Foundation encoder (WinRT MediaTranscoder).
param([string]$In, [string]$Out, [int]$W = 1080, [int]$H = 1920, [int]$Kbps = 10000)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
$null = [Windows.Media.Transcoding.MediaTranscoder, Windows.Media.Transcoding, ContentType = WindowsRuntime]
$null = [Windows.Media.MediaProperties.MediaEncodingProfile, Windows.Media.MediaProperties, ContentType = WindowsRuntime]
$ext = [System.WindowsRuntimeSystemExtensions].GetMethods()
$asOp = $ext | ? { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' } | Select -First 1
$asProg = $ext | ? { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncActionWithProgress`1' } | Select -First 1
function Wait-Op($op, [Type]$t) { $task = $asOp.MakeGenericMethod($t).Invoke($null, @($op)); $task.Wait(-1) | Out-Null; $task.Result }

$inF = Wait-Op ([Windows.Storage.StorageFile]::GetFileFromPathAsync((Resolve-Path $In).Path)) ([Windows.Storage.StorageFile])
$dir = Split-Path ([IO.Path]::GetFullPath($Out)); $name = Split-Path $Out -Leaf
$folder = Wait-Op ([Windows.Storage.StorageFolder]::GetFolderFromPathAsync($dir)) ([Windows.Storage.StorageFolder])
$outF = Wait-Op ($folder.CreateFileAsync($name, [Windows.Storage.CreationCollisionOption]::ReplaceExisting)) ([Windows.Storage.StorageFile])

$p = [Windows.Media.MediaProperties.MediaEncodingProfile]::CreateMp4([Windows.Media.MediaProperties.VideoEncodingQuality]::HD1080p)
$p.Video.Width = $W; $p.Video.Height = $H; $p.Video.Bitrate = $Kbps * 1000
$p.Video.FrameRate.Numerator = 24; $p.Video.FrameRate.Denominator = 1
$p.Video.PixelAspectRatio.Numerator = 1; $p.Video.PixelAspectRatio.Denominator = 1
$p.Video.ProfileId = [Windows.Media.MediaProperties.H264ProfileIds]::High
$p.Audio.Bitrate = 160000

$tc = New-Object Windows.Media.Transcoding.MediaTranscoder
$tc.HardwareAccelerationEnabled = $false   # software encoder: same result on every machine, honours the bitrate
$prep = Wait-Op ($tc.PrepareFileTranscodeAsync($inF, $outF, $p)) ([Windows.Media.Transcoding.PrepareTranscodeResult])
if (-not $prep.CanTranscode) { throw "cannot transcode: $($prep.FailureReason)" }
$task = $asProg.MakeGenericMethod([double]).Invoke($null, @($prep.TranscodeAsync())); $task.Wait(-1) | Out-Null
"done: " + [math]::Round((Get-Item $Out).Length / 1MB, 2) + " MB"
