param([string]$JobPath, [switch]$SelfTest)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$tree = [Windows.Automation.TreeScope]::Descendants
$children = [Windows.Automation.TreeScope]::Children
$walker = [Windows.Automation.TreeWalker]::RawViewWalker
$valueProperty = [Windows.Automation.ValuePattern]::ValueProperty
$classProperty = [Windows.Automation.AutomationElement]::ClassNameProperty
$typeProperty = [Windows.Automation.AutomationElement]::ControlTypeProperty
$docCondition = [Windows.Automation.PropertyCondition]::new($typeProperty,[Windows.Automation.ControlType]::Document)
$tabCondition = [Windows.Automation.PropertyCondition]::new($classProperty,'EdgeTab')
$headingCondition = [Windows.Automation.PropertyCondition]::new($classProperty,'ContentItem-title')
$bylineCondition = [Windows.Automation.PropertyCondition]::new($classProperty,'UserLink-link')
$linkCondition = [Windows.Automation.PropertyCondition]::new($typeProperty,[Windows.Automation.ControlType]::Hyperlink)
$buttonCondition = [Windows.Automation.PropertyCondition]::new($typeProperty,[Windows.Automation.ControlType]::Button)
$groupCondition = [Windows.Automation.PropertyCondition]::new($typeProperty,[Windows.Automation.ControlType]::Group)

function Read-Vote([string]$Label) {
    $compact = $Label -replace '[\s\u200B,，]',''
    if ($compact -notmatch '赞同') { return }
    $display = $compact -replace '^(?:已)?赞同了?|人赞同了该回答$',''
    if ($display -notmatch '^([0-9]+(?:\.[0-9]+)?)(千|万|亿)?$') { return }
    $scale = switch ($Matches[2]) { '千' {1000} '万' {10000} '亿' {100000000} default {1} }
    [pscustomobject]@{votes=[long]([double]$Matches[1]*$scale); display=$display}
}

function Read-Address([string]$Url, [string]$Mode) {
    $canonical = ($Url -split '[?#]')[0].TrimEnd('/')
    if ($Mode -in 'answers','author-answers','questions' -and $canonical -cmatch '^https://www\.zhihu\.com/question/([0-9]+)/answer/([0-9]+)$') {
        return [pscustomobject]@{kind='answer'; qid=$Matches[1]; id=$Matches[2]; url=$canonical}
    }
    if ($Mode -eq 'articles' -and $canonical -cmatch '^https://zhuanlan\.zhihu\.com/p/([0-9]+)$') {
        return [pscustomobject]@{kind='article'; id=$Matches[1]; url=$canonical}
    }
}

function Assert-Readable([string]$Text) {
    if ($Text -match '(?m)^\s*(?:系统繁忙|访问过于频繁|请求过于频繁|请完成安全验证|安全验证|请您登录后查看更多|当前请求存在异常|请先登录后继续访问|您当前的请求存在异常|操作过于频繁|请完成验证后继续|登录后即可查看|当前访问异常)') {
        throw 'STOP: 访问受限或需要人工验证。'
    }
}

function New-Address([string]$Target, [string]$Mode) {
    if ($Mode -eq 'articles' -and $Target -cmatch '^[a-zA-Z0-9_-]{1,100}$') {
        return "https://www.zhihu.com/people/$Target/posts"
    }
    if ($Mode -eq 'author-answers' -and $Target -cmatch '^[a-zA-Z0-9_-]{1,100}$') {
        return "https://www.zhihu.com/people/$Target/answers"
    }
    if ($Mode -eq 'questions' -and $Target -cmatch '^[0-9]{1,30}$') {
        return "https://www.zhihu.com/question/$Target"
    }
    if ($Mode -eq 'answers' -and $Target.Trim() -and $Target.Length -le 300) {
        return 'https://www.zhihu.com/search?type=content&q='+[uri]::EscapeDataString($Target)
    }
    throw '目标无效。'
}

function Test-Location([uri]$Location, [string]$Target, [string]$Mode) {
    if (!$Location -or !$Location.IsAbsoluteUri -or $Location.Scheme -ne 'https' -or $Location.Host -ne 'www.zhihu.com' -or !$Location.IsDefaultPort -or $Location.UserInfo) { return $false }
    if ($Location.AbsolutePath -match '^/(?:account/unhuman|signin|login)') { throw 'STOP: 登录或验证。' }
    if ($Mode -eq 'articles') { return $Location.AbsolutePath.TrimEnd('/') -ceq "/people/$Target/posts" }
    if ($Mode -eq 'author-answers') { return $Location.AbsolutePath.TrimEnd('/') -ceq "/people/$Target/answers" }
    if ($Mode -eq 'questions') { return $Location.AbsolutePath.TrimEnd('/') -ceq "/question/$Target" }
    return $Location.AbsolutePath -ceq '/search' -and [Web.HttpUtility]::ParseQueryString($Location.Query).Get('q') -ceq $Target
}

function Get-EdgePath {
    foreach ($base in @(${env:ProgramFiles(x86)},$env:ProgramFiles,$env:LOCALAPPDATA)) {
        if (!$base) { continue }
        $candidate = Join-Path $base 'Microsoft\Edge\Application\msedge.exe'
        if (Test-Path -LiteralPath $candidate -PathType Leaf) { return $candidate }
    }
    throw '找不到 Microsoft Edge。'
}

function Get-Windows {
    [Windows.Automation.AutomationElement]::RootElement.FindAll($children,[Windows.Automation.Condition]::TrueCondition)
}

function Get-Document($Window, $Target) {
    if (!$Window -or (Get-Process -Id $Window.Current.ProcessId -ErrorAction SilentlyContinue).ProcessName -ne 'msedge') { return }
    if ($Window.FindAll($tree,$tabCondition).Count -ne 1) { return }
    $document = $Window.FindFirst($tree,$docCondition)
    if (!$document) { return }
    $location = [uri]$document.GetCurrentPropertyValue($valueProperty)
    if (!(Test-Location $location $Target $job.mode)) { return }
    if ($Window.Current.Name -match '安全验证|访问异常|登录 - 知乎') { throw 'STOP: 登录或验证。' }
    $text = $document.GetCurrentPattern([Windows.Automation.TextPattern]::Pattern).DocumentRange.GetText(-1)
    Assert-Readable $text
    return $document
}

function Open-Target($Target) {
    $before = @((Get-Windows) | ForEach-Object { $_.Current.NativeWindowHandle })
    $address = New-Address $Target $job.mode
    Start-Process -FilePath $edge -ArgumentList '--new-window',$address -WindowStyle Hidden
    foreach ($attempt in 1..9) {
        Start-Sleep -Seconds 3
        foreach ($candidate in Get-Windows) {
            if ($candidate.Current.NativeWindowHandle -in $before -or $candidate.Current.ClassName -ne 'Chrome_WidgetWin_1') { continue }
            $document = Get-Document $candidate $Target
            if ($document -and ($document.FindFirst($tree,$headingCondition) -or
                ($job.mode -eq 'questions' -and $document.FindFirst($tree,$bylineCondition)))) { return $candidate }
        }
    }
    throw 'STOP: 未确认新窗口和目标列表，检查登录状态、页面结构及访问权限。'
}

function Get-CardAddress($Card, $Target) {
    if ($job.mode -ne 'questions') {
        $heading = $Card.FindFirst($tree,$headingCondition)
        if (!$heading) { return }
        $link = $heading.FindFirst($tree,$linkCondition)
        if ($link) {
            $direct = Read-Address $link.GetCurrentPropertyValue($valueProperty) $job.mode
            if ($direct) { return $direct }
        }
        if ($job.mode -ne 'author-answers') { return }
    }
    $found = @{}
    foreach ($link in $Card.FindAll($tree,$linkCondition)) {
        if ($link.Current.Name -notmatch '^\s*(?:发布于|编辑于|更新于|\d{4}-\d\d-\d\d)') { continue }
        $direct = Read-Address $link.GetCurrentPropertyValue($valueProperty) $job.mode
        if (!$direct -or ($job.mode -eq 'questions' -and $direct.qid -cne $Target)) { continue }
        $found[$direct.id] = $direct
    }
    if ($found.Count -eq 1) { return @($found.Values)[0] }
}

function Get-QuestionCards($Document) {
    $seen = @{}
    foreach ($button in $Document.FindAll($tree,$buttonCondition)) {
        if ($button.Current.ClassName -notmatch '\bVoteButton\b' -or $button.Current.Name -notmatch '赞同') { continue }
        $parent = $button
        foreach ($depth in 1..12) {
            $parent = $walker.GetParent($parent)
            if (!$parent -or $parent.Current.ControlType -eq [Windows.Automation.ControlType]::Document) { break }
            if ($parent.Current.ClassName -match '\bAnswerItem\b|\bList-item\b') {
                $key = $parent.GetRuntimeId() -join ':'
                if (!$seen[$key]) { $seen[$key] = $true; $parent }
                break
            }
        }
    }
}

function Get-Candidates($Document, $Target) {
    $seen = @{}
    if ($job.mode -eq 'questions') {
        $cards = @(Get-QuestionCards $Document)
        $titleNode = $Document.FindFirst($tree,[Windows.Automation.PropertyCondition]::new($classProperty,'QuestionHeader-title'))
        $questionTitle = if ($titleNode -and $titleNode.Current.Name) { $titleNode.Current.Name.Trim() } else {
            ($Document.Current.Name -replace '\s*-\s*知乎.*$','' -replace '^\(\d+\)\s*','').Trim()
        }
    } else {
        $cards = @($Document.FindAll($tree,$headingCondition) | ForEach-Object { $walker.GetParent($_) })
    }
    foreach ($card in $cards) {
        if ($job.mode -ne 'questions' -and $card.Current.ClassName -notmatch 'List-item|AnswerItem') { continue }
        $address = Get-CardAddress $card $Target
        if (!$address -or $seen[$address.id]) { continue }
        $title = if ($job.mode -eq 'questions') { $questionTitle } else {
            $card.FindFirst($tree,$headingCondition).FindFirst($tree,$linkCondition).Current.Name.Trim()
        }
        if (!$title) { continue }
        $seen[$address.id] = $true
        $file = Join-Path $inbox "$($address.kind)-$($address.id).json"
        if ([IO.File]::Exists($file)) { continue }
        $score = $null
        if ($address.kind -eq 'answer') {
            if ($job.mode -eq 'answers' -and $walker.GetParent($card).Current.ClassName -notmatch 'SearchResult-Card') { continue }
            $button = $card.FindAll($tree,$buttonCondition) | Where-Object {
                $_.Current.ClassName -match '\bVoteButton\b' -and $_.Current.Name -match '赞同'
            } | Select-Object -First 1
            if (!$button) { continue }
            $score = Read-Vote $button.Current.Name
            if (!$score -or $score.votes -lt $job.votes) { continue }
        }
        [pscustomobject]@{card=$card; address=$address; title=$title; score=$score; file=$file}
    }
}

function Read-Card($Document, $Item, $Target) {
    $card = $Item.card
    $reader = $Document.GetCurrentPattern([Windows.Automation.TextPattern]::Pattern)
    $more = $card.FindAll($tree,$buttonCondition) | Where-Object {
        $_.Current.ClassName -match 'ContentItem-more' -and $_.Current.Name -match '^阅读全文[\s\u200B]*$'
    } | Select-Object -First 1
    if ($more -and $more.Current.IsEnabled) {
        $more.GetCurrentPattern([Windows.Automation.InvokePattern]::Pattern).Invoke()
        Start-Sleep -Seconds $job.delay
    }
    $timer = [Diagnostics.Stopwatch]::StartNew()
    do {
        $groups = @($card.FindAll($tree,$groupCondition))
        $rich = $groups | Where-Object {$_.Current.ClassName -match '^RichText ztext CopyrightRichText-richText'} | Select-Object -First 1
        $container = $groups | Where-Object {$_.Current.ClassName -match '^RichContent( |$)'} | Select-Object -First 1
        $visible = $reader.RangeFromChild($card).GetText(-1) -replace '[\uFFFC\u200B]',''
        Assert-Readable $visible
        if ($visible -match '试读结束|登录后查看全文|付费解锁|开通会员阅读全文|购买后继续阅读|开通盐选会员|购买该回答|剩余内容需付费') { return }
        $confirmed = $rich -and $container -and $container.Current.ClassName -notmatch 'collapsed' -and
            ($visible -match '(?m)^\s*收起\s*$' -or (!$more -and $visible -notmatch '阅读全文' -and $visible -match '发布于|编辑于'))
        if ($confirmed) { break }
        if (!$more -or $timer.Elapsed.TotalSeconds -gt 15) { return }
        Start-Sleep -Milliseconds 900
    } while ($true)
    if ((Get-CardAddress $card $Target).url -cne $Item.address.url) { throw 'STOP: 条目发生变化。' }
    $byline = $card.FindFirst($tree,$bylineCondition)
    $author = if ($byline) { $byline.Current.Name.Trim() } elseif ($visible -match '(?m)^匿名用户\s*$') { '匿名用户' }
    if (!$author) { return }
    $slug = ''
    if ($byline) {
        $bylineUrl = ([string]$byline.GetCurrentPropertyValue($valueProperty) -split '[?#]')[0].TrimEnd('/')
        if ($bylineUrl -cmatch '^https://www\.zhihu\.com/people/([a-zA-Z0-9_-]{1,100})$') { $slug = $Matches[1] }
    }
    if ($job.mode -in 'articles','author-answers' -and $slug -cne $Target) { return }
    $parts = foreach ($node in $rich.FindAll($children,[Windows.Automation.Condition]::TrueCondition)) {
        if ($node.Current.ClassName -match 'ADLinkCardContainer|RewardCard|ConsultationCard|VideoCard') { continue }
        $part = ($reader.RangeFromChild($node).GetText(-1) -replace '[\uFFFC\u200B]','').Trim()
        if ($part) { $part }
    }
    $body = $parts -join "`n`n"
    if (!$body -or $body -match '(?m)^\s*(?:展开阅读全文|阅读全文|收起|继续阅读|查看完整回答)\s*$') { return }
    $length = ($body -replace '\s','').Length
    if ($job.mode -ne 'articles' -and $length -lt $job.chars) { return }
    $stamp = [regex]::Matches($visible,'(?:发布于|编辑于|更新于)\s*\d{4}-\d\d-\d\d(?: \d\d:\d\d)?')
    $date = if ($stamp.Count) { $stamp[$stamp.Count-1].Value } else { '' }
    $result = [ordered]@{url=$Item.address.url; id=$Item.address.id; title=$Item.title; author=$author;
                        date=$date; body=$body; captured=(Get-Date -Format 'yyyy-MM-dd')}
    $result.mode = $job.mode
    $result.target = $Target
    if ($slug) { $result.profile = $slug }
    if ($job.mode -ne 'articles') {
        if ($job.mode -eq 'answers') { $result.query = $Target }
        $result.qid = $Item.address.qid
        $result.votes = $Item.score.votes
        $result.display = $Item.score.display
        $result.threshold_votes = $job.votes
        $result.threshold_chars = $job.chars
    }
    return $result
}

function Read-Target($Window, $Target) {
    $saved = 0
    $visited = @{}
    foreach ($round in 1..$job.pages) {
        $document = Get-Document $Window $Target
        if (!$document) { throw 'STOP: 窗口、标签或网址变化。' }
        $text = $document.GetCurrentPattern([Windows.Automation.TextPattern]::Pattern).DocumentRange.GetText(-1)
        $signature = [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData([Text.Encoding]::UTF8.GetBytes($text)))
        if ($visited[$signature]) { break }
        $visited[$signature] = $true
        $items = @(Get-Candidates $document $Target)
        if ($job.mode -ne 'articles') { $items = @($items | Sort-Object {$_.score.votes} -Descending) }
        foreach ($item in $items) {
            $document = Get-Document $Window $Target
            if (!$document) { throw 'STOP: 窗口已改变。' }
            $record = Read-Card $document $item $Target
            if (!$record) { continue }
            $temp = Join-Path $inbox ([guid]::NewGuid().ToString()+'.tmp')
            [IO.File]::WriteAllText($temp,($record | ConvertTo-Json -Compress -Depth 4),[Text.UTF8Encoding]::new($false))
            [IO.File]::Move($temp,$item.file,$false)
            $saved++
            if ($saved -ge $job.limit) { break }
        }
        Write-Host "轮次 $round，新增 $saved 条。"
        if ($round -eq $job.pages -or $saved -ge $job.limit) { break }
        $document = Get-Document $Window $Target
        if (!$document) { throw 'STOP: 窗口已改变。' }
        $next = $null
        if ($job.mode -in 'articles','author-answers') {
            $next = $document.FindAll($tree,$buttonCondition) | Where-Object {
                $_.Current.Name -in '下一页','加载更多' -and $_.Current.IsEnabled -and $_.Current.ClassName -match 'Pagination|LoadMore|List-'
            } | Select-Object -First 1
        }
        if ($next) { $next.GetCurrentPattern([Windows.Automation.InvokePattern]::Pattern).Invoke() }
        else {
            $scroll = $null
            if (!$document.TryGetCurrentPattern([Windows.Automation.ScrollPattern]::Pattern,[ref]$scroll) -or !$scroll.Current.VerticallyScrollable) { break }
            $scroll.SetScrollPercent(-1,100)
        }
        Start-Sleep -Seconds ([Math]::Max(3,[int]$job.delay))
    }
}

if ($SelfTest) {
    if ((Read-Vote '赞同 1.4 万').votes -ne 14000 -or (Read-Vote '赞同 312').votes -ne 312) { throw 'vote parser' }
    if ((Read-Address 'https://www.zhihu.com/question/12/answer/2011111111111111999?test=1' 'answers').id -cne '2011111111111111999') { throw 'answer id' }
    if (Read-Address 'https://example.org/p/1' 'articles') { throw 'domain check' }
    foreach ($mode in 'articles','answers','questions','author-answers') {
        $target = switch ($mode) { 'questions' {'1234'} 'answers' {'阅读 笔记'} default {'sample-1'} }
        if (!(Test-Location ([uri](New-Address $target $mode)) $target $mode)) { throw 'location check' }
        if (Test-Location ([uri](New-Address $target $mode)) 'other' $mode) { throw 'wrong target' }
    }
    if ((Read-Address 'https://www.zhihu.com/question/12/answer/34' 'questions').qid -ne '12') { throw 'question id' }
    if (Read-Address 'https://zhuanlan.zhihu.com/p/34' 'author-answers') { throw 'wrong type' }
    $blocked = $false
    try { Assert-Readable '请完成安全验证' } catch { $blocked = $true }
    if (!$blocked) { throw 'notice check' }
    Write-Host 'Edge adapter offline checks passed.'
    return
}
if (!$JobPath) { throw '仅通过 python -m zhihutext 运行。' }
$job = Get-Content -Raw -Encoding utf8 -LiteralPath $JobPath | ConvertFrom-Json
if ($job.mode -notin 'articles','answers','author-answers','questions' -or $job.delay -lt 2 -or $job.pages -lt 1 -or $job.pages -gt 150 -or $job.limit -lt 1) { throw '无效任务。' }
$inbox = Join-Path (Split-Path -Parent $JobPath) 'inbox'
$edge = Get-EdgePath
foreach ($target in $job.targets) {
    $window = Open-Target $target
    Read-Target $window $target
    if (Get-Document $window $target) { $window.GetCurrentPattern([Windows.Automation.WindowPattern]::Pattern).Close() }
    Start-Sleep -Seconds $job.delay
}
