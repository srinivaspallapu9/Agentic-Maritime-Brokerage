from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from app.models.user import User, UserRole
from app.schemas.auth import SignupRequest, LoginRequest, TokenResponse
from app.core.security import hash_password, verify_password, create_access_token
from app.services.audit_service import AuditService


class AuthService:
    @staticmethod
    def register_customer(db: Session, signup_data: SignupRequest) -> User:
        clean_email = signup_data.email.lower().strip()
        existing = db.query(User).filter(User.email == clean_email).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A user with this email address already exists.",
            )

        new_user = User(
            email=clean_email,
            password_hash=hash_password(signup_data.password),
            full_name=signup_data.full_name.strip(),
            company_name=signup_data.company_name.strip() if signup_data.company_name else None,
            phone=signup_data.phone_number.strip() if signup_data.phone_number else None,
            country=signup_data.country.strip() if signup_data.country else None,
            role=UserRole.CUSTOMER.value,
            is_active=True,
        )
        db.add(new_user)
        db.commit()
        db.refresh(new_user)

        AuditService.log(
            db=db,
            action="USER_SIGNUP",
            resource_type="USER",
            resource_id=new_user.id,
            user_id=new_user.id,
            user_email=new_user.email,
            details={"full_name": new_user.full_name, "company": new_user.company_name},
        )
        return new_user

    @staticmethod
    def authenticate_user(db: Session, login_data: LoginRequest) -> TokenResponse:
        clean_email = login_data.email.lower().strip()
        user = db.query(User).filter(User.email == clean_email).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password credentials.",
            )

        if not verify_password(login_data.password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password credentials.",
            )

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Your account is inactive. Please contact administration.",
            )

        token_payload = {
            "sub": user.email,
            "user_id": user.id,
            "role": user.role,
            "email": user.email,
        }
        token = create_access_token(token_payload)

        AuditService.log(
            db=db,
            action="USER_LOGIN",
            resource_type="USER",
            resource_id=user.id,
            user_id=user.id,
            user_email=user.email,
            details={"role": user.role},
        )

        return TokenResponse(
            access_token=token,
            token_type="bearer",
            role=user.role,
            user_id=user.id,
            full_name=user.full_name,
            email=user.email,
        )
