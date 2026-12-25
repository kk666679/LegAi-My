# Backup and Recovery Runbook

## Overview

This runbook covers backup and disaster recovery procedures for the
Malaysian Legal AI Platform's PostgreSQL database.

## Backup Strategy

### 1. Automated Daily Backups (pg_dump)

```bash
# Full database dump (compressed)
pg_dump -Fc -h $DB_HOST -U $DB_USER -d $DB_NAME > backup_$(date +%Y%m%d_%H%M%S).dump

# Schema-only dump for migration verification
pg_dump -s -h $DB_HOST -U $DB_USER -d $DB_NAME > schema_$(date +%Y%m%d).sql
```

### 2. Continuous Archiving (WAL)

For production, enable WAL archiving:

```postgresql
# postgresql.conf
archive_mode = on
archive_command = 'cp %p /backup/wal/%f'
wal_level = replica
```

### 3. Point-in-Time Recovery (PITR)

1. Restore base backup
2. Apply WAL segments up to target time
3. Use `recovery_target_time` in recovery.conf

## Recovery Procedures

### Full Database Restore

```bash
# Drop and recreate database (DESTRUCTIVE - use with caution)
dropdb -h $DB_HOST -U $DB_USER $DB_NAME
createdb -h $DB_HOST -U $DB_USER $DB_NAME

# Restore from dump
pg_restore -h $DB_HOST -U $DB_USER -d $DB_NAME backup_YYYYMMDD_HHMMSS.dump

# Run migrations to ensure schema is current
alembic upgrade head
```

### Partial Recovery (Specific Tables)

```bash
# Restore only legal_document and legal_chunk tables
pg_restore -h $DB_HOST -U $DB_USER -d $DB_NAME -t legal_document -t legal_chunk -n legal_platform backup.dump
```

### RLS Verification After Restore

```bash
# Run as legal_rls_test role
psql -h $DB_HOST -U legal_rls_test -d $DB_NAME -f db/tests/rls_smoke.sql  # adjust schema references to legal_platform where applicable
```


> **Caution:** On Prisma-managed databases, never restore or overwrite `public` tables. Restore only `legal_platform` objects and re-run Alembic for additive schema changes.

## Disaster Recovery Checklist

1. [ ] Verify backup integrity (pg_restore --list)
2. [ ] Test restore in staging environment
3. [ ] Verify RLS policies are intact
4. [ ] Verify pgai vectorizer status (if applicable)
5. [ ] Run smoke tests (health endpoint, retrieval, agent execution)
6. [ ] Verify audit log integrity (hash chain)
7. [ ] Update DNS/load balancer if needed
8. [ ] Notify stakeholders

## Monitoring

- Alert on backup failure (cron job exit code)
- Monitor backup size trends
- Test restore monthly
- Keep 30 days of daily backups
- Keep 7 days of hourly WAL archives

## pgai-Specific Recovery

If using pgai vectorizers:
1. After restore, check vectorizer status: `SELECT * FROM ai.vectorizer_status`
2. Re-trigger vectorization: `SELECT ai.vectorizer_run('legal_chunk_vectorizer')`
3. Verify embeddings: `SELECT count(*) FROM legal_chunk WHERE embedding IS NOT NULL`
