Add-Type -AssemblyName PresentationCore,WindowsBase
$path = "C:\Users\Wizard\Videos\Captures\NILM 负荷分解控制台 - Google Chrome 2026-11-25 10-06-20.mp4"
$outdir = "C:\Users\Wizard\Desktop\ComputerScience\毕业设计\NILM\report_build\demo_review"
New-Item -ItemType Directory -Force -Path $outdir | Out-Null
$player = New-Object System.Windows.Media.MediaPlayer
$player.Volume = 0
$player.Open([Uri]$path)
for($i=0;$i -lt 100;$i++){ if($player.NaturalDuration.HasTimeSpan){break}; Start-Sleep -Milliseconds 100 }
"duration=$($player.NaturalDuration.TimeSpan.TotalSeconds) video=$($player.NaturalVideoWidth)x$($player.NaturalVideoHeight)"
$player.Play(); Start-Sleep -Milliseconds 500; $player.Pause()
foreach($t in @(0,30,60,90,120,150,180)){
  $player.Position = [TimeSpan]::FromSeconds($t)
  Start-Sleep -Milliseconds 500
  $dv = New-Object System.Windows.Media.DrawingVisual
  $dc = $dv.RenderOpen()
  $dc.DrawVideo($player, (New-Object System.Windows.Rect(0,0,1600,900)))
  $dc.Close()
  $bmp = New-Object System.Windows.Media.Imaging.RenderTargetBitmap(1600,900,96,96,[System.Windows.Media.PixelFormats]::Pbgra32)
  $bmp.Render($dv)
  $enc = New-Object System.Windows.Media.Imaging.PngBitmapEncoder
  $enc.Frames.Add([System.Windows.Media.Imaging.BitmapFrame]::Create($bmp))
  $fs = [System.IO.File]::Create("$outdir\frame_$t.png")
  $enc.Save($fs); $fs.Close()
  "saved $t"
}
$player.Close()
