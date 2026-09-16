#!/bin/bash
# PostgreSQL Setup and Migration Script for Aquaworld
# Run this after pod restart to restore PostgreSQL database

set -e

echo "=== Aquaworld PostgreSQL Setup ==="

# Start PostgreSQL
echo "Starting PostgreSQL..."
service postgresql start || true
sleep 2

# Check if PostgreSQL is running
if ! su - postgres -c "psql -c 'SELECT 1'" > /dev/null 2>&1; then
    echo "PostgreSQL not running, attempting to start..."
    service postgresql restart
    sleep 3
fi

# Create database and user if they don't exist
echo "Setting up database..."
su - postgres -c "psql -c \"SELECT 1 FROM pg_database WHERE datname='aquaworld'\"" | grep -q 1 || {
    su - postgres -c "psql -c \"CREATE DATABASE aquaworld;\""
    echo "Database created"
}

su - postgres -c "psql -c \"SELECT 1 FROM pg_roles WHERE rolname='aquaworld_user'\"" | grep -q 1 || {
    su - postgres -c "psql -c \"CREATE USER aquaworld_user WITH ENCRYPTED PASSWORD 'aquaworld_pass_2026';\""
    echo "User created"
}

su - postgres -c "psql -c \"GRANT ALL PRIVILEGES ON DATABASE aquaworld TO aquaworld_user;\""
su - postgres -c "psql -d aquaworld -c \"GRANT ALL ON SCHEMA public TO aquaworld_user;\""

# Check if tables exist
TABLE_COUNT=$(PGPASSWORD=aquaworld_pass_2026 psql -h 127.0.0.1 -U aquaworld_user -d aquaworld -t -c "SELECT COUNT(*) FROM pg_tables WHERE schemaname = 'public';" 2>/dev/null || echo "0")

if [ "$TABLE_COUNT" -lt "10" ]; then
    echo "Tables not found, running migration..."
    cd /app/backend
    
    # First create stub users for orphaned records if needed
    python3 << 'PYEOF'
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from datetime import datetime, timezone

async def fix_orphans():
    client = AsyncIOMotorClient('mongodb://localhost:27017')
    db = client['test_database']
    
    users = await db.users.find({}, {'id': 1}).to_list(None)
    user_ids = set(u.get('id') for u in users)
    
    bookings = await db.bookings.find({}).to_list(None)
    orphan_user_ids = set()
    for b in bookings:
        uid = b.get('user_id')
        if uid and uid not in user_ids:
            orphan_user_ids.add((uid, b.get('user_name', 'Unknown'), b.get('user_phone', '')))
    
    for uid, name, phone in orphan_user_ids:
        new_user = {
            'id': uid,
            'name': name or f'Deleted User ({phone})',
            'phone': phone or uid,
            'city': 'Thane',
            'is_admin': False,
            'roles': ['customer'],
            'created_at': datetime.now(timezone.utc),
            '_stub_user': True
        }
        try:
            await db.users.insert_one(new_user)
            print(f"Created stub user: {uid}")
        except:
            pass
    
    client.close()

asyncio.run(fix_orphans())
PYEOF
    
    # Run migration
    python3 run_migration.py
    echo "Migration complete!"
else
    echo "Database already migrated ($TABLE_COUNT tables found)"
fi

echo "=== PostgreSQL Setup Complete ==="
