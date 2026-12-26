param(
    [string]$ReleaseRef = 'HEAD'
)

$ErrorActionPreference = 'Stop'

$release = git rev-parse --verify "${ReleaseRef}^{commit}"
if ($LASTEXITCODE -ne 0) {
    throw "Cannot resolve delivery commit: $ReleaseRef"
}

$files = git ls-tree -r --name-only --full-tree $release
if ($LASTEXITCODE -ne 0) {
    throw "Cannot read delivery tree: $release"
}

$required = @(
    'README.md', '.env.example', 'requirements.txt', 'requirements-test.txt',
    'app/main.py', 'app/web/index.html', 'app/web/assets/site.js', 'app/web/assets/site.css',
    'scripts/local.ps1', 'scripts/local_db.py', 'scripts/collect.py', 'scripts/clean.py',
    'scripts/import_data.py', 'scripts/check_delivery.ps1',
    'data/README.md', 'data/clean/movies.json', 'data/clean/exceptions.json',
    'db/README.md', 'db/schema.sql', 'db/grants.sql',
    'docs/README.md', 'docs/source.md', 'docs/database-design.md', 'docs/diagrams/er.svg',
    'docs/database-verification.md', 'docs/api.md',
    'tests/report.py', 'docs/testing/README.md', 'docs/testing/test-cases.md',
    'docs/testing/assertions.md', 'docs/testing/manual-results.md',
    'docs/testing/evidence/README.md', 'docs/testing/evidence/provenance.json',
    'docs/ai/README.md', 'docs/ai/usage-log.md', 'docs/ai/prompts.md',
    'docs/ai/submission-log.md'
)

if ('data/clean/movies.json' -cin $files) {
    $movieJson = git show "${release}:data/clean/movies.json"
    if ($LASTEXITCODE -ne 0) {
        throw 'Cannot read bundled movie data'
    }

    $movies = ($movieJson -join "`n") | ConvertFrom-Json
    $subjectIds = @($movies | ForEach-Object { $_.source.subject_id })
    if ($movies.Count -ne 40 -or
        @($subjectIds | Sort-Object -Unique).Count -ne 40 -or
        @($subjectIds | Where-Object { $_ -notmatch '^[0-9]+$' }).Count -ne 0) {
        throw 'Expected 40 unique numeric source IDs in the bundled batch'
    }

    $required += @($subjectIds | ForEach-Object { "data/raw/$_/source.json" })
}

$missing = @($required | Where-Object { $_ -notin $files })
if ($missing.Count) {
    throw ("Missing from ${release}:`n" + ($missing -join "`n"))
}

Write-Output "Delivery commit: $release"
Write-Output "Required paths: $($required.Count)"
Write-Output 'Bundled source metadata: 40 files'
