# Convertit un .docx en PDF avec Word puis en images PNG (une par page) pour relecture.
param([string]$docx, [string]$sortie)
New-Item -ItemType Directory -Force $sortie | Out-Null
$pdf = Join-Path $sortie 'rendu.pdf'
$w = New-Object -ComObject Word.Application
$w.Visible = $false
$d = $w.Documents.Open($docx, $false, $true)
$d.ExportAsFixedFormat([string]$pdf, 17)
# polices reellement utilisees dans le document
$polices = @{}
foreach ($p in $d.Paragraphs) { $polices[$p.Range.Font.Name] = 1 }
$d.Close($false); $w.Quit()
"polices : " + ($polices.Keys -join ', ')
& C:\mlops\tp-mlops\.venv\Scripts\python.exe -c "import pypdfium2 as p,sys; d=p.PdfDocument(sys.argv[1]); [d[i].render(scale=0.9).to_pil().save(sys.argv[2]+f'/page-{i+1:02d}.png') for i in range(len(d))]; print(len(d),'pages')" $pdf $sortie

