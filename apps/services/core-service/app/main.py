from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.admin_auditoria import router as admin_auditoria_router
from app.api.v1.admin_cidades import router as admin_cidades_router
from app.api.v1.admin_comodidades import router as admin_comodidades_router
from app.api.v1.admin_hoteis import router as admin_hoteis_router
from app.api.v1.admin_quartos import router as admin_quartos_router
from app.api.v1.auth import router as auth_router
from app.api.v1.avaliacoes import router as avaliacoes_router
from app.api.v1.busca import router as busca_router
from app.api.v1.cidades import router as cidades_router
from app.api.v1.cotacao import router as cotacao_router
from app.api.v1.health import router as health_router
from app.api.v1.hoteis import router as hoteis_router
from app.api.v1.reservas import router as reservas_router
from app.api.v1.sobre import router as sobre_router
from app.core.config import settings
from app.core.database import SessionLocal, get_mongo_db
from app.core.seed_mongo import seed_mongo_users
from app.services.catalogo_mongo_service import CatalogoMongoService


@asynccontextmanager
async def lifespan(app: FastAPI):
    mongo_db = get_mongo_db()
    await seed_mongo_users(mongo_db)

    db_session = SessionLocal()
    try:
        mongo_service = CatalogoMongoService(mongo_db, db_session)
        await mongo_service.inicializar_indices()
    finally:
        db_session.close()

    yield

TAGS_METADATA = [
    {"name": "Autenticação & Autorização", "description": "Registro, login JWT e validação de perfil/RBAC."},
    {"name": "Busca Pública", "description": "Catálogo desnormalizado no MongoDB com filtros de capacidade e GeoJSON (CQRS)."},
    {"name": "Cidades", "description": "Consulta pública de cidades atendidas pela rede."},
    {"name": "Hoteis", "description": "Consulta pública de hotéis e detalhes de quartos."},
    {"name": "Precificação & Reservas (Sprint 5)", "description": "Motor de cotação financeira e CRUD admin de tarifas/serviços."},
    {"name": "Painel de Reservas, Hóspede & Políticas", "description": "Criação assíncrona (202/503), listagem, voucher e cancelamento RFO10/RFO11."},
    {"name": "Avaliações de Estadias", "description": "Avaliações verificadas (RFO12) e média do hotel."},
    {"name": "Admin — Cidades", "description": "Gestão administrativa de cidades e limites GeoJSON."},
    {"name": "Admin — Hotéis", "description": "Gestão administrativa de hotéis e vínculo de comodidades."},
    {"name": "Admin — Comodidades", "description": "Gestão administrativa de comodidades."},
    {"name": "Admin — Quartos & Catálogo", "description": "Gestão de quartos e rebuild da projeção CQRS no MongoDB."},
    {"name": "Admin — Auditoria (UC11)", "description": "Leitura da trilha de auditoria e eventos operacionais no MongoDB."},
]

app = FastAPI(
    title=settings.PROJECT_NAME,
    description=(
        "API oficial do Sistema de Reservas da Rede Hoteleira (Estágio II — Turma B · Charlie). "
        "Arquitetura híbrida com PostgreSQL (escrita/transacional), MongoDB (leitura CQRS + auditoria) "
        "e RabbitMQ (processamento assíncrono)."
    ),
    version="1.0.0",
    openapi_tags=TAGS_METADATA,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router, prefix=settings.API_V1_STR)
app.include_router(sobre_router, prefix=settings.API_V1_STR)
app.include_router(auth_router, prefix=settings.API_V1_STR)
app.include_router(cidades_router, prefix=settings.API_V1_STR)
app.include_router(hoteis_router, prefix=settings.API_V1_STR)
app.include_router(busca_router, prefix=settings.API_V1_STR)
app.include_router(admin_cidades_router, prefix=settings.API_V1_STR)
app.include_router(admin_hoteis_router, prefix=settings.API_V1_STR)
app.include_router(admin_comodidades_router, prefix=settings.API_V1_STR)
app.include_router(admin_quartos_router, prefix=settings.API_V1_STR)
app.include_router(admin_auditoria_router, prefix=settings.API_V1_STR)
app.include_router(cotacao_router, prefix=settings.API_V1_STR)
app.include_router(reservas_router, prefix=settings.API_V1_STR)
app.include_router(avaliacoes_router, prefix=settings.API_V1_STR)

@app.get("/")
def read_root():
    return {"message": "Bem-vindo ao Core Service do Sistema de Reservas!"}
