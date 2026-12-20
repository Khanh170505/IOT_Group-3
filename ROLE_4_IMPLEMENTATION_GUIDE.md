# Role 4 guide: database and documentation

Updated 17 December 2026. Review after changes to migrations, deployment settings or the handover package.

## What to do first

1. Read [D5](Deliverable%20Submissions/D5_DATABASE_DESIGN%20By%20role%204.md) and the [local verification results](VERIFICATION.md). The five persistence checks cover retention, schema observations, database interruption and broker policies. The same-engine restore passed. Verify recovery on a receiving machine.
2. Reserve `iaq-test` with Roles 1 and 5. Use the [test setup](README.md#integration-and-browser-checks) and [D5 inspection commands](Deliverable%20Submissions/D5_DATABASE_DESIGN%20By%20role%204.md#12-read-only-cross-check-queries) to check the selected project and confirm it contains representative measurements. If empty, run the normal integration check first.
3. Compare migration history, keys and indexes with [schema.sql](database/schema.sql) and the [migrations](backend/Iaq.Api/Persistence/Migrations). Record any mismatch with the revision and query. Coordinate corrections with Role 1.

## What you must deliver

- [ ] Reviewed D5 and schema snapshot for the submission revision.
- [ ] Recovery record with database version, migration IDs, comparison results, service health and any unresolved differences.
- [ ] One trace matching a Wokwi report and retry across firmware, acknowledgement, database and API.
- [ ] Final report, handover package and evidence index assembled with the owners below.

## Practice backup and restore

Use the test deployment only. Pause publishers and other checks. To keep the data stable, stop the test backend after seeding and leave PostgreSQL running. The following commands assume an initialized stack. Run from the repository root in PowerShell 7.4 or newer, which preserves native binary output during redirection.

```powershell
docker compose -p iaq-test -f compose.yaml -f compose.test.yaml --env-file .secrets/test/compose.env stop backend
docker compose -p iaq-test -f compose.yaml -f compose.test.yaml --env-file .secrets/test/compose.env start postgres
```

The drill saves a unique private archive under `.secrets/test/` and restores it into a temporary PostgreSQL container with no network access. It checks all six business tables and migration history. Use a fresh target for each attempt. Never restore over the source.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $PSNativeCommandUseErrorActionPreference = $true
    if ($PSVersionTable.PSVersion -lt [version]'7.4') { throw 'Use PowerShell 7.4 or newer' }
    $source = 'iaq-test-postgres-1'
    $project = docker inspect --format '{{index .Config.Labels "com.docker.compose.project"}}' $source
    if ($project -ne 'iaq-test') { throw 'Unexpected source project' }
    $image = docker inspect --format '{{.Image}}' $source
    $id = [guid]::NewGuid().ToString('N')
    $archive = ".secrets/test/restore-$id.dump"
    docker exec $source pg_isready -U iaq -d iaq
    docker exec $source postgres --version
    docker exec $source pg_dump -U iaq -d iaq -Fc > $archive
    $target = docker run --rm -d --network none --name "iaq-restore-$id" -e POSTGRES_USER=iaq -e POSTGRES_DB=iaq -e POSTGRES_HOST_AUTH_METHOD=trust $image
    try {
        $ready = $false
        for ($i = 0; $i -lt 60; $i++) {
            $PSNativeCommandUseErrorActionPreference = $false
            docker exec $target pg_isready -h 127.0.0.1 -U iaq -d iaq -q
            $ready = $LASTEXITCODE -eq 0
            $PSNativeCommandUseErrorActionPreference = $true
            if ($ready) { break }
            Start-Sleep -Seconds 1
        }
        if (!$ready) { throw 'Restore target did not start' }
        docker cp $archive "${target}:/tmp/iaq.dump"
        docker exec $target pg_restore --exit-on-error --single-transaction -U iaq -d iaq /tmp/iaq.dump
        foreach ($table in 'devices','measurements','threshold_settings','alert_states','alert_episodes','status_requests','"__EFMigrationsHistory"') {
            $sql = "SELECT count(*), md5(string_agg(row_to_json(t)::text, '' ORDER BY row_to_json(t)::text)) FROM $table t"
            $before = docker exec $source psql -XAt -v ON_ERROR_STOP=1 -U iaq -d iaq -c $sql
            $after = docker exec $target psql -XAt -v ON_ERROR_STOP=1 -U iaq -d iaq -c $sql
            if ($before -ne $after) { throw "Mismatch in $table" }
            Write-Host "$table matched" ($before.Split('|')[0]) 'rows'
        }
        docker exec $target psql -XAt -U iaq -d iaq -c 'SELECT "MigrationId" FROM "__EFMigrationsHistory" ORDER BY 1'
    } finally {
        docker stop $target | Out-Null
    }
}
```

The comparison sorts full rows in memory. Use it on small test datasets. Trust authentication applies only to the disposable target with networking disabled. The target is removed on stop. The archive remains private. Preserve the matching configuration separately in protected storage. Never include dumps, private keys or credentials in the report.

Restart the source with `pwsh -NoProfile -File ./scripts/Start-Local.ps1 -TestStack -SkipBuild` and run the [health check](README.md#integration-and-browser-checks), even after a failed drill. Coordinate with Role 1 to verify the application against a restored copy on a separate test engine before signing off recovery. Confirm health, login, settings, latest readings, active alerts and history against the pre-backup baseline. Record any cleanup caused by elapsed time. A successful SQL comparison alone covers database recovery only.

## Check the first firmware report

Ask Role 3 for the assigned device, unique report ID, original UTC timestamp and values. Have Role 5 observe the test. Use [D6](Deliverable%20Submissions/D6_INTERFACE_SPECIFICATION%20By%20role%205.md) and the [D5 queries](Deliverable%20Submissions/D5_DATABASE_DESIGN%20By%20role%204.md#12-read-only-cross-check-queries) on the same deployment.

1. Match the device and report IDs, measurement time, four values, validity and `source=wokwi` to one stored row and the authenticated history response. Use the original timestamp in the API when comparing precision.
2. Match the stored acknowledgement to that row. Ask Role 3 to retry the unchanged report with `replayed=true`. Expect a duplicate acknowledgement with the original storage time and exactly one row.
3. Record the revision, UTC times, expected and observed values and evidence reference. Send discrepancies to Roles 1 and 2. Keep publisher and Wokwi results separate.

## Assemble the report and handover

Use [Chapter 5](https://drive.google.com/file/d/1z24tpr_-igPmzK0Ida3h0qiegjKoP1f0/view), sections 5.3.1, 5.5 and 5.7.5. Collect D1 from Role 2, D2 and D4 from Role 3, D3 from Role 1, D5 from your review, and D6, D7, D8 and the sanitized Postman collection from Role 5. Include actual faults, fixes, lessons and work allocation. Ask each owner to confirm the version and scope.

Package rebuild instructions, current architecture and wiring diagrams, a simulated asset inventory, an operator guide, troubleshooting guidance and the security dossier. Label the unbuilt reference design. Ask Role 2 to obtain section 4.5.5 before claiming security checklist coverage. Index evidence by D1 check, owner, revision, result and approved location. Give Role 5 a clean package for another team's unaided rebuild. Record missing items in [STATUS](STATUS.md).
