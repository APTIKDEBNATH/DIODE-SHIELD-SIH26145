$outDir = "C:\Users\akdeb\.gemini\antigravity\brain\34be7714-0bcd-4460-ac91-653b16fd2d31\scratch\slides"
New-Item -ItemType Directory -Force -Path $outDir | Out-Null
$ppt = New-Object -ComObject PowerPoint.Application
$pres = $ppt.Presentations.Open("C:\Users\akdeb\Desktop\experiments\SIH26145\SIH26145_DIODE_SHIELD_Presentation.pptx", $true, $false, $false)
$pres.Export($outDir, "PNG", 1280, 720)
$pres.Close()
$ppt.Quit()
Get-ChildItem $outDir | Select-Object Name
