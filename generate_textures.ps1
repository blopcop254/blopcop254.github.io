Add-Type -AssemblyName System.Drawing

$outDir = "C:\Users\HomePC\.gemini\antigravity\scratch\dickens-portfolio-3d\textures"
New-Item -ItemType Directory -Force -Path $outDir | Out-Null

function New-RoundedRectPath {
    param([float]$x, [float]$y, [float]$w, [float]$h, [float]$r)
    $path = New-Object System.Drawing.Drawing2D.GraphicsPath
    $d = $r * 2
    $path.AddArc($x, $y, $d, $d, 180, 90)
    $path.AddArc($x + $w - $d, $y, $d, $d, 270, 90)
    $path.AddArc($x + $w - $d, $y + $h - $d, $d, $d, 0, 90)
    $path.AddArc($x, $y + $h - $d, $d, $d, 90, 90)
    $path.CloseFigure()
    return $path
}

function Init-Graphics {
    param([int]$w, [int]$h)
    $bmp = New-Object System.Drawing.Bitmap($w, $h)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
    $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    return @{ bmp = $bmp; g = $g }
}

function Color-Hex {
    param([string]$hex, [int]$alpha = 255)
    $c = [System.Drawing.ColorTranslator]::FromHtml($hex)
    return [System.Drawing.Color]::FromArgb($alpha, $c.R, $c.G, $c.B)
}

function Fill-RoundRect {
    param($g, [float]$x, [float]$y, [float]$w, [float]$h, [float]$r, $brush)
    $p = New-RoundedRectPath $x $y $w $h $r
    $g.FillPath($brush, $p)
    $p.Dispose()
}

function Draw-RoundRect {
    param($g, [float]$x, [float]$y, [float]$w, [float]$h, [float]$r, $pen)
    $p = New-RoundedRectPath $x $y $w $h $r
    $g.DrawPath($pen, $p)
    $p.Dispose()
}

$navy    = Color-Hex "#0F1E2E"
$slate   = Color-Hex "#1E3044"
$teal    = Color-Hex "#0E9AA7"
$cyan    = Color-Hex "#38BDF8"
$gold    = Color-Hex "#D4A13B"
$cream   = Color-Hex "#FAF7F2"
$sand    = Color-Hex "#EAE3D7"
$muted   = Color-Hex "#5B6B7C"
$lightTx = Color-Hex "#E6EEF6"
$green   = Color-Hex "#22C55E"
$orange  = Color-Hex "#F59E0B"

# =============================================================================
# 1. WELCOME POSTER (1024 x 640)
# =============================================================================
$ctx = Init-Graphics 1024 640
$g = $ctx.g
$bgBrush = New-Object System.Drawing.Drawing2D.LinearGradientBrush(
    (New-Object System.Drawing.Point(0, 0)),
    (New-Object System.Drawing.Point(1024, 640)),
    (Color-Hex "#FCFBF8"), (Color-Hex "#EEF4F6")
)
$g.FillRectangle($bgBrush, 0, 0, 1024, 640)

# Subtle top teal accent bar
$g.FillRectangle((New-Object System.Drawing.SolidBrush($teal)), 0, 0, 1024, 14)

# Soft decorative circle/bar chart motif on right side
$cardB = New-Object System.Drawing.SolidBrush((Color-Hex "#FFFFFF"))
$cardP = New-Object System.Drawing.Pen((Color-Hex "#DCE6EE"), 2)
Fill-RoundRect $g 645 96 315 448 24 $cardB
Draw-RoundRect $g 645 96 315 448 24 $cardP

# Stylized ascending analytics bars on card
$barColors = @("#CBE7EC", "#88CDD8", "#3FB2C4", "#0E9AA7", "#0F1E2E")
$barH = @(72, 108, 144, 180, 214)
for ($i = 0; $i -lt 5; $i++) {
    $bx = 685 + $i * 50
    $bh = $barH[$i]
    $by = 438 - $bh
    Fill-RoundRect $g $bx $by 34 $bh 8 (New-Object System.Drawing.SolidBrush((Color-Hex $barColors[$i])))
}
# Water droplet badge on card
$g.FillEllipse((New-Object System.Drawing.SolidBrush((Color-Hex "#E0F4F7"))), 680, 128, 60, 60)
$dropPts = @(
    (New-Object System.Drawing.PointF(710, 140)),
    (New-Object System.Drawing.PointF(724, 162)),
    (New-Object System.Drawing.PointF(710, 176)),
    (New-Object System.Drawing.PointF(696, 162))
)
$g.FillPolygon((New-Object System.Drawing.SolidBrush($teal)), $dropPts)
$g.DrawString("PORTFOLIO HIGHLIGHTS", (New-Object System.Drawing.Font("Segoe UI", 12, [System.Drawing.FontStyle]::Bold)), (New-Object System.Drawing.SolidBrush($muted)), 752, 140)
$g.DrawString("4 Projects  |  60K+ Rows", (New-Object System.Drawing.Font("Segoe UI", 13, [System.Drawing.FontStyle]::Regular)), (New-Object System.Drawing.SolidBrush($navy)), 752, 160)
$g.DrawString("Water Access · Audit · BI", (New-Object System.Drawing.Font("Segoe UI", 14, [System.Drawing.FontStyle]::Bold)), (New-Object System.Drawing.SolidBrush($navy)), 685, 472)
$g.DrawString("From raw data to clear decisions", (New-Object System.Drawing.Font("Segoe UI", 12)), (New-Object System.Drawing.SolidBrush($muted)), 685, 498)

# Left typography
$g.DrawString("WELCOME TO MY STUDIO", (New-Object System.Drawing.Font("Segoe UI", 16, [System.Drawing.FontStyle]::Bold)), (New-Object System.Drawing.SolidBrush($teal)), 68, 96)
$g.DrawString("DICKENS", (New-Object System.Drawing.Font("Segoe UI", 68, [System.Drawing.FontStyle]::Bold)), (New-Object System.Drawing.SolidBrush($navy)), 60, 128)
$g.DrawString("ODUOR", (New-Object System.Drawing.Font("Segoe UI", 68, [System.Drawing.FontStyle]::Bold)), (New-Object System.Drawing.SolidBrush($navy)), 60, 210)
$g.FillRectangle((New-Object System.Drawing.SolidBrush($teal)), 68, 316, 120, 6)
$g.DrawString("Data Analytics & Data Science", (New-Object System.Drawing.Font("Segoe UI", 26, [System.Drawing.FontStyle]::Bold)), (New-Object System.Drawing.SolidBrush($slate)), 66, 344)
$g.DrawString("Turning real-world datasets into clean pipelines,`naudit-ready SQL, executive Power BI dashboards,`nand actionable stories.", (New-Object System.Drawing.Font("Segoe UI", 17)), (New-Object System.Drawing.SolidBrush($muted)), 68, 396)

# Skill pills
$pills = @("SQL & MySQL", "Power BI", "Python / ML", "Sheets")
$px = 68
foreach ($lbl in $pills) {
    $pw = 126
    Fill-RoundRect $g $px 510 $pw 40 20 (New-Object System.Drawing.SolidBrush($navy))
    $sf = New-Object System.Drawing.StringFormat
    $sf.Alignment = [System.Drawing.StringAlignment]::Center
    $sf.LineAlignment = [System.Drawing.StringAlignment]::Center
    $g.DrawString($lbl, (New-Object System.Drawing.Font("Segoe UI", 12, [System.Drawing.FontStyle]::Bold)), [System.Drawing.Brushes]::White, (New-Object System.Drawing.RectangleF($px, 510, $pw, 40)), $sf)
    $px += $pw + 12
}
$g.DrawString("Nairobi, Kenya  ·  ALX Data Analytics", (New-Object System.Drawing.Font("Segoe UI", 13)), (New-Object System.Drawing.SolidBrush($muted)), 68, 574)

$ctx.bmp.Save("$outDir\welcome_poster.png", [System.Drawing.Imaging.ImageFormat]::Png)
$ctx.g.Dispose(); $ctx.bmp.Dispose()

# =============================================================================
# 2. CV TABLET (640 x 860)
# =============================================================================
$ctx = Init-Graphics 640 860
$g = $ctx.g
$g.Clear((Color-Hex "#FFFFFF"))
$g.FillRectangle((New-Object System.Drawing.SolidBrush($navy)), 0, 0, 640, 178)
$g.FillRectangle((New-Object System.Drawing.SolidBrush($teal)), 0, 178, 640, 8)
$g.DrawString("CURRICULUM VITAE", (New-Object System.Drawing.Font("Segoe UI", 13, [System.Drawing.FontStyle]::Bold)), (New-Object System.Drawing.SolidBrush($cyan)), 48, 38)
$g.DrawString("Dickens Oduor", (New-Object System.Drawing.Font("Segoe UI", 36, [System.Drawing.FontStyle]::Bold)), [System.Drawing.Brushes]::White, 46, 64)
$g.DrawString("Data Analyst  ·  Nairobi, Kenya", (New-Object System.Drawing.Font("Segoe UI", 16)), (New-Object System.Drawing.SolidBrush((Color-Hex "#CBD5E1"))), 48, 122)

# Clean minimalist section lines
$sections = @(
    @{ t = "PROFILE"; y = 216; h = 88; lines = 3 },
    @{ t = "CORE SKILLS"; y = 328; h = 92; lines = 3 },
    @{ t = "FEATURED PROJECTS"; y = 444; h = 152; lines = 4 },
    @{ t = "EDUCATION & AWARDS"; y = 620; h = 104; lines = 3 }
)
foreach ($sec in $sections) {
    $g.DrawString($sec.t, (New-Object System.Drawing.Font("Segoe UI", 14, [System.Drawing.FontStyle]::Bold)), (New-Object System.Drawing.SolidBrush($teal)), 48, $sec.y)
    $g.FillRectangle((New-Object System.Drawing.SolidBrush((Color-Hex "#E2E8F0"))), 48, ($sec.y + 28), 544, 2)
    for ($l = 0; $l -lt $sec.lines; $l++) {
        $lw = if ($l -eq ($sec.lines - 1)) { 380 } else { 520 - ($l * 24) }
        $ly = $sec.y + 44 + ($l * 22)
        Fill-RoundRect $g 48 $ly $lw 10 5 (New-Object System.Drawing.SolidBrush((Color-Hex "#CBD5E1")))
    }
}
# Specific readable highlights
$g.DrawString("ALX Data Analytics · 2nd Place Hackathon", (New-Object System.Drawing.Font("Segoe UI", 12, [System.Drawing.FontStyle]::Bold)), (New-Object System.Drawing.SolidBrush($navy)), 48, 732)
# Download CV CTA button
Fill-RoundRect $g 140 770 360 58 29 (New-Object System.Drawing.SolidBrush($teal))
$sf = New-Object System.Drawing.StringFormat
$sf.Alignment = [System.Drawing.StringAlignment]::Center
$sf.LineAlignment = [System.Drawing.StringAlignment]::Center
$g.DrawString("DOWNLOAD CV  (PDF)", (New-Object System.Drawing.Font("Segoe UI", 18, [System.Drawing.FontStyle]::Bold)), [System.Drawing.Brushes]::White, (New-Object System.Drawing.RectangleF(140, 770, 360, 58)), $sf)

$ctx.bmp.Save("$outDir\cv_tablet.png", [System.Drawing.Imaging.ImageFormat]::Png)
$ctx.g.Dispose(); $ctx.bmp.Dispose()

# =============================================================================
# 3. GITHUB SIGN (800 x 420)
# =============================================================================
$ctx = Init-Graphics 800 420
$g = $ctx.g
$bgG = New-Object System.Drawing.Drawing2D.LinearGradientBrush(
    (New-Object System.Drawing.Point(0, 0)),
    (New-Object System.Drawing.Point(800, 420)),
    (Color-Hex "#0F1E2E"), (Color-Hex "#172B40")
)
$g.FillRectangle($bgG, 0, 0, 800, 420)
Draw-RoundRect $g 18 18 764 384 22 (New-Object System.Drawing.Pen((Color-Hex "#2E4A66"), 3))

# Stylized clean geometric Octocat-inspired badge
$g.FillEllipse([System.Drawing.Brushes]::White, 70, 108, 174, 174)
# Inner head / cat ears stylized
$g.FillEllipse((New-Object System.Drawing.SolidBrush($navy)), 104, 152, 106, 86)
$earL = @((New-Object System.Drawing.Point(108,176)), (New-Object System.Drawing.Point(106,134)), (New-Object System.Drawing.Point(140,156)))
$earR = @((New-Object System.Drawing.Point(206,176)), (New-Object System.Drawing.Point(208,134)), (New-Object System.Drawing.Point(174,156)))
$g.FillPolygon((New-Object System.Drawing.SolidBrush($navy)), $earL)
$g.FillPolygon((New-Object System.Drawing.SolidBrush($navy)), $earR)
# Shoulders cut
$g.FillRectangle((New-Object System.Drawing.SolidBrush($navy)), 134, 224, 46, 58)
# Subtle glowing teal eyes
$g.FillEllipse((New-Object System.Drawing.SolidBrush($cyan)), 130, 184, 16, 16)
$g.FillEllipse((New-Object System.Drawing.SolidBrush($cyan)), 168, 184, 16, 16)

$g.DrawString("GITHUB PROFILE", (New-Object System.Drawing.Font("Segoe UI", 16, [System.Drawing.FontStyle]::Bold)), (New-Object System.Drawing.SolidBrush($cyan)), 290, 96)
$g.DrawString("blopcop254", (New-Object System.Drawing.Font("Segoe UI", 54, [System.Drawing.FontStyle]::Bold)), [System.Drawing.Brushes]::White, 282, 126)
$g.DrawString("github.com/blopcop254", (New-Object System.Drawing.Font("Consolas", 18)), (New-Object System.Drawing.SolidBrush((Color-Hex "#94A3B8"))), 290, 212)

$chips = @("maji-ndogo-power-BI", "maji-ndogo", "water-access")
$cx = 290
foreach ($ch in $chips) {
    $cw = 148
    if ($ch -eq "maji-ndogo-power-BI") { $cw = 190 }
    if ($ch -eq "maji-ndogo") { $cw = 122 }
    Fill-RoundRect $g $cx 268 $cw 36 10 (New-Object System.Drawing.SolidBrush((Color-Hex "#223A52")))
    Draw-RoundRect $g $cx 268 $cw 36 10 (New-Object System.Drawing.Pen($teal, 1.5))
    $sf = New-Object System.Drawing.StringFormat
    $sf.Alignment = [System.Drawing.StringAlignment]::Center
    $sf.LineAlignment = [System.Drawing.StringAlignment]::Center
    $g.DrawString($ch, (New-Object System.Drawing.Font("Consolas", 11, [System.Drawing.FontStyle]::Bold)), (New-Object System.Drawing.SolidBrush($lightTx)), (New-Object System.Drawing.RectangleF($cx, 268, $cw, 36)), $sf)
    $cx += $cw + 10
}

$ctx.bmp.Save("$outDir\github_sign.png", [System.Drawing.Imaging.ImageFormat]::Png)
$ctx.g.Dispose(); $ctx.bmp.Dispose()

# =============================================================================
# 4. POWER BI MONITOR (1024 x 600) - Uses REAL Maji Ndogo screenshot!
# =============================================================================
$ctx = Init-Graphics 1024 600
$g = $ctx.g
$g.Clear((Color-Hex "#F3F6F9"))
# Top Power BI dark header bar
$g.FillRectangle((New-Object System.Drawing.SolidBrush($navy)), 0, 0, 1024, 48)
$g.FillRectangle((New-Object System.Drawing.SolidBrush((Color-Hex "#F2C811"))), 18, 12, 8, 24)
$g.FillRectangle((New-Object System.Drawing.SolidBrush((Color-Hex "#E6AD10"))), 30, 18, 8, 18)
$g.FillRectangle((New-Object System.Drawing.SolidBrush((Color-Hex "#D4980B"))), 42, 23, 8, 13)
$g.DrawString("Power BI  ·  Maji Ndogo Final Funds Tracker", (New-Object System.Drawing.Font("Segoe UI", 16, [System.Drawing.FontStyle]::Bold)), [System.Drawing.Brushes]::White, 66, 10)
$g.DrawString("INTERACTIVE", (New-Object System.Drawing.Font("Segoe UI", 11, [System.Drawing.FontStyle]::Bold)), (New-Object System.Drawing.SolidBrush($cyan)), 895, 14)

$pbiPath = "$outDir\maji_ndogo_powerbi_raw.png"
if (Test-Path $pbiPath) {
    $img = [System.Drawing.Image]::FromFile($pbiPath)
    $g.DrawImage($img, 14, 58, 996, 528)
    $img.Dispose()
}
Draw-RoundRect $g 14 58 996 528 6 (New-Object System.Drawing.Pen((Color-Hex "#CBD5E1"), 2))

$ctx.bmp.Save("$outDir\monitor_powerbi.png", [System.Drawing.Imaging.ImageFormat]::Png)
$ctx.g.Dispose(); $ctx.bmp.Dispose()

# =============================================================================
# 5. SQL MONITOR (1024 x 600) - Dark MySQL / Audit Workbench
# =============================================================================
$ctx = Init-Graphics 1024 600
$g = $ctx.g
$g.Clear((Color-Hex "#0D1724"))
# Top bar
$g.FillRectangle((New-Object System.Drawing.SolidBrush((Color-Hex "#152233"))), 0, 0, 1024, 48)
$g.FillEllipse((New-Object System.Drawing.SolidBrush((Color-Hex "#EF4444"))), 20, 17, 13, 13)
$g.FillEllipse((New-Object System.Drawing.SolidBrush((Color-Hex "#F59E0B"))), 42, 17, 13, 13)
$g.FillEllipse((New-Object System.Drawing.SolidBrush((Color-Hex "#22C55E"))), 64, 17, 13, 13)
$g.DrawString("MySQL  ·  03_audit_analysis.sql  (md_water_services)", (New-Object System.Drawing.Font("Consolas", 14, [System.Drawing.FontStyle]::Bold)), (New-Object System.Drawing.SolidBrush($lightTx)), 96, 13)

# Sidebar
$g.FillRectangle((New-Object System.Drawing.SolidBrush((Color-Hex "#111C2B"))), 0, 48, 210, 552)
$g.DrawString("SCHEMAS", (New-Object System.Drawing.Font("Segoe UI", 11, [System.Drawing.FontStyle]::Bold)), (New-Object System.Drawing.SolidBrush($cyan)), 18, 68)
$tables = @("visits  (60,000)", "water_source", "location", "water_quality", "well_pollution", "auditor_report", "employee", "Project_progress")
$ty = 98
foreach ($tb in $tables) {
    $g.FillRectangle((New-Object System.Drawing.SolidBrush($teal)), 18, ($ty + 5), 6, 12)
    $g.DrawString($tb, (New-Object System.Drawing.Font("Consolas", 11.5)), (New-Object System.Drawing.SolidBrush((Color-Hex "#CBD5E1"))), 32, $ty)
    $ty += 30
}

# KPI strip inside editor
$kpis = @(
    @{ k = "SURVEY RECORDS"; v = "60,000+"; c = "#38BDF8" },
    @{ k = "AUDIT MATCH"; v = "94.0%"; c = "#22C55E" },
    @{ k = "FLAGGED STAFF"; v = "4"; c = "#F59E0B" }
)
$kx = 232
foreach ($kp in $kpis) {
    Fill-RoundRect $g $kx 68 242 74 10 (New-Object System.Drawing.SolidBrush((Color-Hex "#162436")))
    Draw-RoundRect $g $kx 68 242 74 10 (New-Object System.Drawing.Pen((Color-Hex "#253A52"), 1.5))
    $g.DrawString($kp.k, (New-Object System.Drawing.Font("Segoe UI", 10, [System.Drawing.FontStyle]::Bold)), (New-Object System.Drawing.SolidBrush((Color-Hex "#94A3B8"))), ($kx + 14), 80)
    $g.DrawString($kp.v, (New-Object System.Drawing.Font("Segoe UI", 24, [System.Drawing.FontStyle]::Bold)), (New-Object System.Drawing.SolidBrush((Color-Hex $kp.c))), ($kx + 14), 98)
    $kx += 256
}

# Code block
Fill-RoundRect $g 232 158 756 248 10 (New-Object System.Drawing.SolidBrush((Color-Hex "#0A121D")))
Draw-RoundRect $g 232 158 756 248 10 (New-Object System.Drawing.Pen((Color-Hex "#24394F"), 1.5))
$sqlLines = @(
    @{ txt = "WITH Incorrect_records AS ("; c = "#38BDF8" },
    @{ txt = "  SELECT a.location_id, e.employee_name,"; c = "#E2E8F0" },
    @{ txt = "         a.true_water_source_score AS auditor_score,"; c = "#E2E8F0" },
    @{ txt = "         wq.subjective_quality_score AS survey_score"; c = "#E2E8F0" },
    @{ txt = "  FROM auditor_report a"; c = "#7DD3FC" },
    @{ txt = "  JOIN visits v ON a.location_id = v.location_id"; c = "#7DD3FC" },
    @{ txt = "  JOIN water_quality wq ON v.record_id = wq.record_id"; c = "#7DD3FC" },
    @{ txt = "  JOIN employee e ON v.assigned_employee_id = e.assigned_employee_id"; c = "#7DD3FC" },
    @{ txt = "  WHERE a.true_water_source_score <> wq.subjective_quality_score"; c = "#FBBF24" },
    @{ txt = ") SELECT employee_name, COUNT(*) AS mismatches FROM Incorrect_records"; c = "#38BDF8" },
    @{ txt = "  GROUP BY employee_name ORDER BY mismatches DESC;"; c = "#34D399" }
)
$sy = 172
foreach ($sl in $sqlLines) {
    $g.DrawString($sl.txt, (New-Object System.Drawing.Font("Consolas", 11.2, [System.Drawing.FontStyle]::Regular)), (New-Object System.Drawing.SolidBrush((Color-Hex $sl.c))), 248, $sy)
    $sy += 20
}

# Results mini-bar chart
Fill-RoundRect $g 232 424 756 156 10 (New-Object System.Drawing.SolidBrush((Color-Hex "#132030")))
$g.DrawString("KEY FINDINGS  ·  MD_WATER_SERVICES", (New-Object System.Drawing.Font("Segoe UI", 11, [System.Drawing.FontStyle]::Bold)), (New-Object System.Drawing.SolidBrush($cyan)), 248, 438)
$errBars = @(
    @{ n = "Shared taps (avg)"; w = 340; v = "43%" },
    @{ n = "Broken home taps"; w = 290; v = "45%" },
    @{ n = "Clean wells only"; w = 195; v = "28%" },
    @{ n = "Audit match rate"; w = 385; v = "94%" }
)
$ey = 466
foreach ($eb in $errBars) {
    $g.DrawString($eb.n, (New-Object System.Drawing.Font("Consolas", 11)), (New-Object System.Drawing.SolidBrush($lightTx)), 248, $ey)
    Fill-RoundRect $g 420 ($ey + 2) $eb.w 16 6 (New-Object System.Drawing.SolidBrush((Color-Hex "#F59E0B")))
    $g.DrawString($eb.v, (New-Object System.Drawing.Font("Consolas", 11, [System.Drawing.FontStyle]::Bold)), (New-Object System.Drawing.SolidBrush((Color-Hex "#FBBF24"))), (430 + $eb.w), $ey)
    $ey += 26
}

$ctx.bmp.Save("$outDir\monitor_sql.png", [System.Drawing.Imaging.ImageFormat]::Png)
$ctx.g.Dispose(); $ctx.bmp.Dispose()

# =============================================================================
# 6. LAPTOP EXCEL / SHEETS (1024 x 640) - Uses REAL water bubble chart!
# =============================================================================
$ctx = Init-Graphics 1024 640
$g = $ctx.g
$g.Clear((Color-Hex "#FFFFFF"))
# Green Google Sheets top bar
$g.FillRectangle((New-Object System.Drawing.SolidBrush((Color-Hex "#0F9D58"))), 0, 0, 1024, 52)
$g.DrawString("Google Sheets  ·  Access to Water (2015–2020)", (New-Object System.Drawing.Font("Segoe UI", 17, [System.Drawing.FontStyle]::Bold)), [System.Drawing.Brushes]::White, 24, 11)
$g.DrawString("ARC & Regional Pivot", (New-Object System.Drawing.Font("Segoe UI", 12)), (New-Object System.Drawing.SolidBrush((Color-Hex "#DCFCE7"))), 830, 16)

# Formula bar
$g.FillRectangle((New-Object System.Drawing.SolidBrush((Color-Hex "#F1F5F9"))), 0, 52, 1024, 34)
$g.DrawString("fx   =(D2 - C2) / (2020 - 2015)   |   IFERROR(VLOOKUP(A2, Regions!A:B, 2, FALSE), ""Check"")", (New-Object System.Drawing.Font("Consolas", 11.5)), (New-Object System.Drawing.SolidBrush($slate)), 24, 60)

# Mini data table left
$headers = @("Region", "Nat", "Rural", "Urban")
$rows = @(
    @("Sub-Saharan Afr.", "0.56", "0.60", "0.27"),
    @("South Asia",       "0.48", "0.56", "0.27"),
    @("MENA",             "0.35", "0.74", "0.12"),
    @("East Asia & Pac.", "0.28", "0.51", "0.23"),
    @("Latin America",    "0.14", "0.68", "0.07"),
    @("Europe & C. Asia", "0.11", "0.22", "0.05"),
    @("North America",    "0.02", "0.14", "0.00")
)
$tx = 20; $ty = 104
$colW = @(170, 68, 72, 72)
$penG = New-Object System.Drawing.Pen((Color-Hex "#CBD5E1"), 1)
$cx = $tx
for ($c = 0; $c -lt 4; $c++) {
    $g.FillRectangle((New-Object System.Drawing.SolidBrush((Color-Hex "#E2F4EA"))), $cx, $ty, $colW[$c], 36)
    $g.DrawRectangle($penG, $cx, $ty, $colW[$c], 36)
    $g.DrawString($headers[$c], (New-Object System.Drawing.Font("Segoe UI", 11, [System.Drawing.FontStyle]::Bold)), (New-Object System.Drawing.SolidBrush($navy)), ($cx + 8), ($ty + 8))
    $cx += $colW[$c]
}
$ty += 36
foreach ($r in $rows) {
    $cx = $tx
    for ($c = 0; $c -lt 4; $c++) {
        $g.FillRectangle([System.Drawing.Brushes]::White, $cx, $ty, $colW[$c], 38)
        $g.DrawRectangle($penG, $cx, $ty, $colW[$c], 38)
        $f = New-Object System.Drawing.Font("Segoe UI", 10.5, $(if ($c -eq 2) { [System.Drawing.FontStyle]::Bold } else { [System.Drawing.FontStyle]::Regular }))
        $b = New-Object System.Drawing.SolidBrush($(if ($c -eq 2) { Color-Hex "#0F766E" } else { $slate }))
        $g.DrawString($r[$c], $f, $b, ($cx + 8), ($ty + 9))
        $cx += $colW[$c]
    }
    $ty += 38
}
# Insight card under table
Fill-RoundRect $g 20 434 382 174 14 (New-Object System.Drawing.SolidBrush((Color-Hex "#F0FDF4")))
Draw-RoundRect $g 20 434 382 174 14 (New-Object System.Drawing.Pen((Color-Hex "#86EFAC"), 2))
$g.DrawString("KEY INSIGHT", (New-Object System.Drawing.Font("Segoe UI", 12, [System.Drawing.FontStyle]::Bold)), (New-Object System.Drawing.SolidBrush((Color-Hex "#15803D"))), 38, 452)
$g.DrawString("Rural access is catching up`nfaster than urban in every region`n(0.48 vs 0.15 avg ARC).`n2020 Global Pop: 7.79B tracked", (New-Object System.Drawing.Font("Segoe UI", 13.5, [System.Drawing.FontStyle]::Bold)), (New-Object System.Drawing.SolidBrush($navy)), 38, 480)

# Real Bubble Chart on right side!
$bubPath = "$outDir\water_bubble_raw.png"
Fill-RoundRect $g 424 104 580 504 12 ([System.Drawing.Brushes]::White)
Draw-RoundRect $g 424 104 580 504 12 (New-Object System.Drawing.Pen((Color-Hex "#CBD5E1"), 2))
$g.DrawString("National ARC vs. Rural ARC by Region", (New-Object System.Drawing.Font("Segoe UI", 14, [System.Drawing.FontStyle]::Bold)), (New-Object System.Drawing.SolidBrush($navy)), 446, 120)
if (Test-Path $bubPath) {
    $img2 = [System.Drawing.Image]::FromFile($bubPath)
    $g.DrawImage($img2, 438, 158, 552, 430)
    $img2.Dispose()
}

$ctx.bmp.Save("$outDir\laptop_excel.png", [System.Drawing.Imaging.ImageFormat]::Png)
$ctx.g.Dispose(); $ctx.bmp.Dispose()

# =============================================================================
# 7. WHITEBOARD ML & PYTHON (1024 x 700)
# =============================================================================
$ctx = Init-Graphics 1024 700
$g = $ctx.g
$g.Clear((Color-Hex "#F9FBFD"))
# Subtle dot grid
$dotB = New-Object System.Drawing.SolidBrush((Color-Hex "#D5DEE8"))
for ($gx = 32; $gx -lt 1024; $gx += 32) {
    for ($gy = 32; $gy -lt 700; $gy += 32) {
        $g.FillEllipse($dotB, $gx, $gy, 3, 3)
    }
}
$g.DrawString("PYTHON, MARIMO & KAGGLE ML", (New-Object System.Drawing.Font("Segoe UI", 28, [System.Drawing.FontStyle]::Bold)), (New-Object System.Drawing.SolidBrush($navy)), 52, 42)
$g.FillRectangle((New-Object System.Drawing.SolidBrush($teal)), 52, 94, 420, 6)

# Pipeline nodes
$nodes = @(
    @{ x = 58;  y = 148; w = 195; h = 92; t = "1. DATA"; s = "CSV / SQL`nClean & EDA"; c = "#E0F2FE"; b = "#0284C7" },
    @{ x = 294; y = 148; w = 195; h = 92; t = "2. FEATURES"; s = "Pandas / NumPy`nEncode & Scale"; c = "#CCFBF1"; b = "#0D9488" },
    @{ x = 530; y = 148; w = 195; h = 92; t = "3. MODELS"; s = "XGBoost · RF`nCV Tuning"; c = "#FEF3C7"; b = "#D97706" },
    @{ x = 766; y = 148; w = 195; h = 92; t = "4. DEPLOY"; s = "marimo App`nMetrics & UI"; c = "#EDE9FE"; b = "#7C3AED" }
)
$arrowPen = New-Object System.Drawing.Pen($navy, 4)
$arrowPen.EndCap = [System.Drawing.Drawing2D.LineCap]::ArrowAnchor
foreach ($nd in $nodes) {
    Fill-RoundRect $g $nd.x $nd.y $nd.w $nd.h 16 (New-Object System.Drawing.SolidBrush((Color-Hex $nd.c)))
    Draw-RoundRect $g $nd.x $nd.y $nd.w $nd.h 16 (New-Object System.Drawing.Pen((Color-Hex $nd.b), 3))
    $g.DrawString($nd.t, (New-Object System.Drawing.Font("Segoe UI", 14, [System.Drawing.FontStyle]::Bold)), (New-Object System.Drawing.SolidBrush($navy)), ($nd.x + 18), ($nd.y + 14))
    $g.DrawString($nd.s, (New-Object System.Drawing.Font("Segoe UI", 12)), (New-Object System.Drawing.SolidBrush($slate)), ($nd.x + 18), ($nd.y + 42))
}
$g.DrawLine($arrowPen, 256, 194, 290, 194)
$g.DrawLine($arrowPen, 492, 194, 526, 194)
$g.DrawLine($arrowPen, 728, 194, 762, 194)

# Scatter + regression line sketch
Fill-RoundRect $g 58 292 430 330 16 ([System.Drawing.Brushes]::White)
Draw-RoundRect $g 58 292 430 330 16 (New-Object System.Drawing.Pen((Color-Hex "#CBD5E1"), 2.5))
$g.DrawString("Regression / Model Fit", (New-Object System.Drawing.Font("Segoe UI", 15, [System.Drawing.FontStyle]::Bold)), (New-Object System.Drawing.SolidBrush($navy)), 82, 312)
$axisPen = New-Object System.Drawing.Pen($slate, 3)
$g.DrawLine($axisPen, 96, 582, 456, 582)
$g.DrawLine($axisPen, 96, 582, 96, 360)
$pts = @((124,548),(156,522),(172,535),(208,492),(234,478),(262,462),(288,438),(316,445),(344,408),(378,392),(410,382),(432,370))
foreach ($pt in $pts) {
    $g.FillEllipse((New-Object System.Drawing.SolidBrush($teal)), ($pt[0]-6), ($pt[1]-6), 12, 12)
}
$g.DrawLine((New-Object System.Drawing.Pen((Color-Hex "#F59E0B"), 4)), 110, 558, 444, 368)

# Right sticky notes / notebook bullets
Fill-RoundRect $g 530 292 430 154 16 (New-Object System.Drawing.SolidBrush((Color-Hex "#FEF9C3")))
Draw-RoundRect $g 530 292 430 154 16 (New-Object System.Drawing.Pen((Color-Hex "#EAB308"), 2))
$g.DrawString("marimo Reactive Notebooks", (New-Object System.Drawing.Font("Segoe UI", 17, [System.Drawing.FontStyle]::Bold)), (New-Object System.Drawing.SolidBrush($navy)), 554, 314)
$g.DrawString("- Pure Python .py files`n- Git-friendly & reproducible`n- Interactive EDA + sliders", (New-Object System.Drawing.Font("Segoe UI", 14)), (New-Object System.Drawing.SolidBrush($slate)), 554, 350)

Fill-RoundRect $g 530 468 430 154 16 (New-Object System.Drawing.SolidBrush((Color-Hex "#E0F2FE")))
Draw-RoundRect $g 530 468 430 154 16 (New-Object System.Drawing.Pen((Color-Hex "#0284C7"), 2))
$g.DrawString("Kaggle & Experiment Tracking", (New-Object System.Drawing.Font("Segoe UI", 17, [System.Drawing.FontStyle]::Bold)), (New-Object System.Drawing.SolidBrush($navy)), 554, 490)
$g.DrawString("- Baseline -> Feature Eng -> CV`n- RMSE / F1 / ROC-AUC focus`n- Reproducible pipelines", (New-Object System.Drawing.Font("Segoe UI", 14)), (New-Object System.Drawing.SolidBrush($slate)), 554, 526)

$g.DrawString("NOTE: Click whiteboard in 3D view to inspect Python & ML experiments", (New-Object System.Drawing.Font("Segoe UI", 12, [System.Drawing.FontStyle]::Italic)), (New-Object System.Drawing.SolidBrush($muted)), 58, 646)

$ctx.bmp.Save("$outDir\whiteboard_ml.png", [System.Drawing.Imaging.ImageFormat]::Png)
$ctx.g.Dispose(); $ctx.bmp.Dispose()

# =============================================================================
# 8. ALX CERTIFICATE (800 x 580)
# =============================================================================
$ctx = Init-Graphics 800 580
$g = $ctx.g
$g.Clear((Color-Hex "#FCF9F2"))
$g.DrawRectangle((New-Object System.Drawing.Pen($navy, 10)), 22, 22, 756, 536)
$g.DrawRectangle((New-Object System.Drawing.Pen($gold, 3)), 38, 38, 724, 504)
$sf = New-Object System.Drawing.StringFormat
$sf.Alignment = [System.Drawing.StringAlignment]::Center

$g.DrawString("ALX  AFRICA", (New-Object System.Drawing.Font("Segoe UI", 22, [System.Drawing.FontStyle]::Bold)), (New-Object System.Drawing.SolidBrush($teal)), (New-Object System.Drawing.RectangleF(0, 74, 800, 40)), $sf)
$g.DrawString("CERTIFICATE OF ACHIEVEMENT", (New-Object System.Drawing.Font("Segoe UI", 26, [System.Drawing.FontStyle]::Bold)), (New-Object System.Drawing.SolidBrush($navy)), (New-Object System.Drawing.RectangleF(0, 122, 800, 46)), $sf)
$g.DrawString("PROUDLY AWARDED TO", (New-Object System.Drawing.Font("Segoe UI", 13, [System.Drawing.FontStyle]::Bold)), (New-Object System.Drawing.SolidBrush($muted)), (New-Object System.Drawing.RectangleF(0, 186, 800, 28)), $sf)
$g.DrawString("Dickens Oduor", (New-Object System.Drawing.Font("Georgia", 46, [System.Drawing.FontStyle]::Bold)), (New-Object System.Drawing.SolidBrush($navy)), (New-Object System.Drawing.RectangleF(0, 220, 800, 76)), $sf)
$g.FillRectangle((New-Object System.Drawing.SolidBrush($gold)), 210, 306, 380, 4)
$g.DrawString("Data Analytics Program`n& Chatroom Ambassador", (New-Object System.Drawing.Font("Segoe UI", 22, [System.Drawing.FontStyle]::Bold)), (New-Object System.Drawing.SolidBrush($slate)), (New-Object System.Drawing.RectangleF(0, 330, 800, 84)), $sf)
$g.DrawString("SQL  ·  Power BI  ·  Spreadsheets  ·  Data Storytelling", (New-Object System.Drawing.Font("Segoe UI", 14)), (New-Object System.Drawing.SolidBrush($muted)), (New-Object System.Drawing.RectangleF(0, 412, 800, 32)), $sf)

# Gold seal
$g.FillEllipse((New-Object System.Drawing.SolidBrush($gold)), 360, 462, 80, 80)
$g.FillEllipse((New-Object System.Drawing.SolidBrush((Color-Hex "#F5D77F"))), 370, 472, 60, 60)
$g.DrawString("ALX", (New-Object System.Drawing.Font("Segoe UI", 14, [System.Drawing.FontStyle]::Bold)), (New-Object System.Drawing.SolidBrush($navy)), (New-Object System.Drawing.RectangleF(360, 490, 80, 30)), $sf)

$ctx.bmp.Save("$outDir\cert_alx.png", [System.Drawing.Imaging.ImageFormat]::Png)
$ctx.g.Dispose(); $ctx.bmp.Dispose()

Write-Output "Generated all 8 textures in $outDir"
Get-ChildItem $outDir | Select-Object Name, Length
