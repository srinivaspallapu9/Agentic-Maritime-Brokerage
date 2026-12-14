import os
import sys

# Ensure backend directory is in python path
current_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.join(current_dir, "..", "backend")
sys.path.insert(0, backend_dir)

from app.database.session import engine, SessionLocal
from app.database.base import Base
import app.models
from app.models.user import User, UserRole
from app.models.dataset import RouteDataset, DatasetRoute, DatasetStatus
from app.core.security import hash_password
from app.agents.route_agent.loader import RouteDatasetLoader


def seed():
    print("Connecting to database and creating tables...")
    Base.metadata.create_all(bind=engine)
    print("Tables created successfully.")

    db = SessionLocal()
    try:
        # 1. Seed Admin User
        admin_email = "admin@freightquote.ai"
        admin_user = db.query(User).filter(User.email == admin_email).first()
        if not admin_user:
            admin_user = User(
                email=admin_email,
                password_hash=hash_password("AdminPass123!"),
                full_name="Chief Freight Operations Admin",
                company_name="FreightQuote AI Maritime",
                phone="+1-800-MARITIME",
                country="United States",
                role=UserRole.ADMIN.value,
                is_active=True,
            )
            db.add(admin_user)
            db.commit()
            db.refresh(admin_user)
            print(f"Created default Admin user: {admin_email} / AdminPass123!")
        else:
            print(f"Admin user {admin_email} already exists.")

        # 2. Seed Customer Demo User
        demo_email = "customer@demo.com"
        demo_user = db.query(User).filter(User.email == demo_email).first()
        if not demo_user:
            demo_user = User(
                email=demo_email,
                password_hash=hash_password("CustomerPass123!"),
                full_name="Global Logistics Manager",
                company_name="Apex International Trade Corp",
                phone="+1-555-019-2834",
                country="Singapore",
                role=UserRole.CUSTOMER.value,
                is_active=True,
            )
            db.add(demo_user)
            db.commit()
            db.refresh(demo_user)
            print(f"Created demo Customer user: {demo_email} / CustomerPass123!")
        else:
            print(f"Demo Customer user {demo_email} already exists.")

        # 3. Seed Route Dataset into database
        existing_dataset = db.query(RouteDataset).filter(RouteDataset.is_active == True).first()
        if not existing_dataset:
            df = RouteDatasetLoader.load_initial_dataset()
            new_dataset = RouteDataset(
                filename="route.csv",
                version="v1",
                total_records=len(df),
                valid_records=len(df),
                invalid_records=0,
                is_active=True,
                status=DatasetStatus.ACTIVE.value,
                uploaded_by=admin_user.id,
            )
            db.add(new_dataset)
            db.flush()

            routes = []
            for _, row in df.iterrows():
                r = DatasetRoute(
                    dataset_id=new_dataset.id,
                    route_id=str(row["route_id"]).strip(),
                    origin=str(row["origin"]).strip(),
                    destination=str(row["destination"]).strip(),
                    distance_nm=float(row["distance_nm"]),
                    transit_days=float(row["transit_days"]),
                    transshipments=int(row["transshipments"]),
                    route_type=str(row["route_type"]).strip(),
                    base_freight_usd=float(row["base_freight_usd"]),
                )
                routes.append(r)
            db.bulk_save_objects(routes)
            db.commit()
            print(f"Seeded active dataset v1 with {len(routes)} routes.")
        else:
            print(f"Active dataset already exists: version {existing_dataset.version} with {existing_dataset.valid_records} routes.")

    except Exception as e:
        print(f"Error during seeding: {e}")
        db.rollback()
        raise e
    finally:
        db.close()


if __name__ == "__main__":
    seed()
