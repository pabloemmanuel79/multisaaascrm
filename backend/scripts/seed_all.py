"""
Script CLI para poblar la base de datos con datos demo de los 4 rubros.
Uso: python scripts/seed_all.py

Requiere que la base de datos exista y las migraciones estén aplicadas:
    alembic upgrade head
    python scripts/seed_all.py
"""
import asyncio
import sys
from pathlib import Path

# Asegurar que app/ esté en el path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.core.database import AsyncSessionLocal
from app.models.tenant import Industry
from app.services.seed import create_demo_tenant


async def main() -> None:
    industries = [
        Industry.healthcare,
        Industry.insurance,
        Industry.realestate,
        Industry.education,
    ]

    async with AsyncSessionLocal() as db:
        for industry in industries:
            print(f"\n{'='*50}")
            print(f"Seeding {industry.value}...")
            try:
                tenant, stats = await create_demo_tenant(db, industry)
                print(f"  Tenant: {tenant.name} ({tenant.slug})")
                print(f"  Contactos: {stats.get('contacts', '?')}")
                print(f"  Deals:     {stats.get('deals', '?')}")
                print(f"  Chats:     {stats.get('conversations', '?')}")
                print(f"  Login:     {stats.get('admin_email', '?')} / {stats.get('admin_password', '?')}")
            except Exception as e:
                print(f"  ERROR: {e}")

    print(f"\n{'='*50}")
    print("Seed completado.")


if __name__ == "__main__":
    asyncio.run(main())
