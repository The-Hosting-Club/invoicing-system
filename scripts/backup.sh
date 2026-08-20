#!/bin/bash
# Invoicing System Backup Script
# Run daily via cron: 0 2 * * * /opt/invoicing/scripts/backup.sh

set -e

BACKUP_DIR="/opt/invoicing/backups"
DATE=$(date +%Y%m%d_%H%M%S)
DB_CONTAINER="invoicing-db"
DB_NAME="invoicing"
DB_USER="invoicing"

mkdir -p $BACKUP_DIR

echo "Starting backup: $DATE"

# 1. PostgreSQL dump
echo "Dumping database..."
docker exec $DB_CONTAINER pg_dump -U $DB_USER -d $DB_NAME > $BACKUP_DIR/db_$DATE.sql
gzip $BACKUP_DIR/db_$DATE.sql
echo "Database dump: db_$DATE.sql.gz"

# 2. Copy storage files
echo "Copying storage..."
tar -czf $BACKUP_DIR/storage_$DATE.tar.gz -C /opt/invoicing storage/ 2>/dev/null || true
echo "Storage backup: storage_$DATE.tar.gz"

# 3. Copy config
echo "Copying config..."
cp /opt/invoicing/.env $BACKUP_DIR/env_$DATE.bak
echo "Config backup: env_$DATE.bak"

# 4. Calculate hashes
echo "Calculating hashes..."
sha256sum $BACKUP_DIR/db_$DATE.sql.gz > $BACKUP_DIR/checksums_$DATE.txt
sha256sum $BACKUP_DIR/storage_$DATE.tar.gz >> $BACKUP_DIR/checksums_$DATE.txt

# 5. Cleanup old backups (keep 30 days)
echo "Cleaning old backups..."
find $BACKUP_DIR -name "*.gz" -mtime +30 -delete
find $BACKUP_DIR -name "*.bak" -mtime +30 -delete
find $BACKUP_DIR -name "*.txt" -mtime +30 -delete

echo "Backup complete: $DATE"
echo "Files:"
ls -lh $BACKUP_DIR/*_$DATE*
