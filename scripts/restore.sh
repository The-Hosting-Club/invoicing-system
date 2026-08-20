#!/bin/bash
# Invoicing System Restore Script
# Usage: ./restore.sh <backup_date>
# Example: ./restore.sh 20260820_020000

set -e

if [ -z "$1" ]; then
    echo "Usage: $0 <backup_date>"
    echo "Example: $0 20260820_020000"
    echo ""
    echo "Available backups:"
    ls /opt/invoicing/backups/db_*.sql.gz 2>/dev/null | sed 's/.*db_//;s/.sql.gz//'
    exit 1
fi

BACKUP_DIR="/opt/invoicing/backups"
DATE=$1
DB_CONTAINER="invoicing-db"
DB_NAME="invoicing"
DB_USER="invoicing"

echo "WARNING: This will overwrite the current database!"
echo "Restoring from: $DATE"
read -p "Continue? (y/N) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Aborted."
    exit 1
fi

# 1. Stop services
echo "Stopping services..."
cd /opt/invoicing && docker compose stop backend worker frontend

# 2. Restore database
echo "Restoring database..."
gunzip -c $BACKUP_DIR/db_$DATE.sql.gz | docker exec -i $DB_CONTAINER psql -U $DB_USER -d $DB_NAME

# 3. Restore storage
echo "Restoring storage..."
if [ -f "$BACKUP_DIR/storage_$DATE.tar.gz" ]; then
    tar -xzf $BACKUP_DIR/storage_$DATE.tar.gz -C /opt/invoicing
    echo "Storage restored."
else
    echo "No storage backup found, skipping."
fi

# 4. Start services
echo "Starting services..."
cd /opt/invoicing && docker compose start backend worker frontend

echo ""
echo "Restore complete!"
echo "Verify at: http://localhost:8092/"
