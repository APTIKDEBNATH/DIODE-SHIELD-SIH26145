$word = New-Object -ComObject Word.Application
$word.Visible = $false
$doc = $word.Documents.Open("C:\Users\akdeb\Desktop\experiments\SIH26145\SIH26145_IEEE_Technical_Research_Report.docx")
$pages = $doc.ComputeStatistics(2)
$doc.Close()
$word.Quit()
Write-Host "Exact Rendered Page Count in MS Word: $pages"
