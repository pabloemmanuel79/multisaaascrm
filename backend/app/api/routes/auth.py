import uuid

from fastapi import APIRouter, Cookie, Depends, HTTPException, Response, status
from jose import JWTError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.industry_templates import get_agent_configs
from app.models import AgentConfig, Plan, Tenant, User
from app.models.tenant import Industry
from app.models.user import Role
from app.schemas.auth import (
    AccessTokenResponse,
    LoginRequest,
    RegisterRequest,
    TenantResponse,
    TokenResponse,
    UserResponse,
)
from app.services.seed import seed_demo_data

router = APIRouter()


def _make_slug(name: str) -> str:
    import re
    slug = name.lower().strip()
    slug = re.sub(r"[áàäâ]", "a", slug)
    slug = re.sub(r"[éèëê]", "e", slug)
    slug = re.sub(r"[íìïî]", "i", slug)
    slug = re.sub(r"[óòöô]", "o", slug)
    slug = re.sub(r"[úùüû]", "u", slug)
    slug = re.sub(r"[ñ]", "n", slug)
    slug = re.sub(r"[^a-z0-9]+", "-", slug)
    return slug.strip("-")[:80]


def _issue_tokens(user_id: str, tenant_id: str) -> tuple[str, str]:
    payload = {"sub": user_id, "tenant_id": tenant_id}
    return create_access_token(payload), create_refresh_token(payload)


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(
    data: RegisterRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    # Slug único para el tenant
    base_slug = _make_slug(data.tenant_name)
    slug = base_slug
    counter = 1
    while (await db.execute(select(Tenant).where(Tenant.slug == slug))).scalar_one_or_none():
        slug = f"{base_slug}-{counter}"
        counter += 1

    # Verificar email único globalmente
    existing_email = (await db.execute(
        select(User).where(User.email == data.email)
    )).scalar_one_or_none()
    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": "Ya existe una cuenta con ese email"},
        )

    industry = Industry(data.industry)
    color_map = {
        "healthcare": "#0EA5E9",
        "insurance": "#10B981",
        "realestate": "#F59E0B",
        "education": "#8B5CF6",
    }

    # Crear tenant
    tenant = Tenant(
        id=uuid.uuid4(),
        name=data.tenant_name,
        slug=slug,
        industry=industry,
        primary_color=color_map.get(data.industry, "#3B82F6"),
        plan=Plan.trial,
        is_active=True,
    )
    db.add(tenant)
    await db.flush()

    # Crear usuario admin
    user = User(
        id=uuid.uuid4(),
        tenant_id=tenant.id,
        email=data.email,
        full_name=data.full_name,
        hashed_password=hash_password(data.password),
        role=Role.admin,
        is_active=True,
    )
    db.add(user)
    await db.flush()

    # Crear AgentConfig para cada agente del industry template
    for agent_def in get_agent_configs(data.industry):
        db.add(AgentConfig(
            id=uuid.uuid4(),
            tenant_id=tenant.id,
            name=agent_def["name"],
            industry=data.industry,
            enabled=True,
            model="gpt-4o",
            temperature=0.7,
            system_prompt=agent_def["system_prompt"],
            tools=agent_def["tools"],
        ))
    await db.flush()

    # Seed datos demo para impresionar en el demo
    try:
        await seed_demo_data(db, industry, tenant.id)
    except Exception:
        pass  # seed es opcional, no bloquea el registro

    await db.commit()

    access_token, refresh_token = _issue_tokens(str(user.id), str(tenant.id))

    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=True,
        samesite="lax",
        max_age=60 * 60 * 24 * 7,
    )

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        user=UserResponse.model_validate(user),
        tenant=TenantResponse.model_validate(tenant),
    )


@router.post("/login", response_model=TokenResponse)
async def login(
    data: LoginRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    result = await db.execute(select(User).where(User.email == data.email))
    user = result.scalar_one_or_none()

    if not user or not verify_password(data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error": "Credenciales incorrectas"},
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error": "Cuenta desactivada"},
        )

    # Cargar tenant
    tenant_result = await db.execute(
        select(Tenant).where(Tenant.id == user.tenant_id, Tenant.is_active == True)  # noqa: E712
    )
    tenant = tenant_result.scalar_one_or_none()
    if not tenant:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"error": "Tenant inactivo"},
        )

    from sqlalchemy import func
    from app.models import User as UserModel
    await db.execute(
        UserModel.__table__.update()
        .where(UserModel.id == user.id)
        .values(last_login_at=func.now())
    )

    access_token, refresh_token = _issue_tokens(str(user.id), str(tenant.id))

    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=True,
        samesite="lax",
        max_age=60 * 60 * 24 * 7,
    )

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        user=UserResponse.model_validate(user),
        tenant=TenantResponse.model_validate(tenant),
    )


@router.post("/refresh", response_model=AccessTokenResponse)
async def refresh_token(
    response: Response,
    refresh_token: str | None = Cookie(default=None),
    db: AsyncSession = Depends(get_db),
) -> AccessTokenResponse:
    if not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error": "Refresh token no encontrado"},
        )
    try:
        payload = decode_token(refresh_token)
        if payload.get("type") != "refresh":
            raise ValueError("Tipo inválido")
    except (JWTError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error": "Refresh token inválido o expirado"},
        )

    user_id = payload.get("sub")
    tenant_id = payload.get("tenant_id")

    result = await db.execute(
        select(User).where(User.id == uuid.UUID(user_id), User.is_active == True)  # noqa: E712
    )
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error": "Usuario no encontrado"},
        )

    new_access = create_access_token({"sub": user_id, "tenant_id": tenant_id})
    return AccessTokenResponse(access_token=new_access)


@router.get("/me", response_model=UserResponse)
async def me(user: User = Depends(get_current_user)) -> UserResponse:
    return UserResponse.model_validate(user)
