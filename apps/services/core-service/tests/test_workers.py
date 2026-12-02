import asyncio
import json
import uuid
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

from app.models.hotel import Cidade, Hotel, Quarto
from app.models.reserva import Reserva
from app.models.usuario import Usuario
from app.workers import audit_worker, reserva_worker


def _criar_mensagem_mock(payload):
    mensagem = MagicMock()
    mensagem.body = (
        payload if isinstance(payload, bytes) else json.dumps(payload).encode("utf-8")
    )

    @asynccontextmanager
    async def process():
        yield

    mensagem.process.return_value = process()
    return mensagem


def _criar_reserva_pendente(db_session):
    cidade = Cidade(id=uuid.uuid4(), nome=f"Salvador-{uuid.uuid4().hex[:8]}")
    hotel = Hotel(id=uuid.uuid4(), nome="Hotel Pelourinho", cidade=cidade)
    quarto = Quarto(
        id=uuid.uuid4(),
        hotel=hotel,
        numero="105",
        tipo="Standard",
        preco_diaria=250.0,
        max_adultos=2,
        max_criancas=0,
        ativo=True,
    )
    usuario = Usuario(
        id=uuid.uuid4(),
        nome="Usuário Worker",
        email=f"worker-{uuid.uuid4().hex}@hotel.com",
        senha_hash="hash",
        is_admin=False,
    )
    db_session.add_all([cidade, hotel, quarto, usuario])
    db_session.flush()

    checkin = date.today() + timedelta(days=8)
    checkout = checkin + timedelta(days=2)
    reserva = Reserva(
        id=uuid.uuid4(),
        usuario=usuario,
        quarto=quarto,
        checkin=checkin,
        checkout=checkout,
        adultos=2,
        criancas=0,
        bebes=0,
        valor_total=500.0,
        tipo_tarifa="reembolsavel",
        status="Pendente",
    )
    db_session.add(reserva)
    db_session.commit()
    return reserva


def _payload_reserva(reserva):
    return {
        "reserva_id": str(reserva.id),
        "usuario_id": str(reserva.usuario_id),
        "quarto_id": str(reserva.quarto_id),
        "checkin": reserva.checkin.isoformat(),
        "checkout": reserva.checkout.isoformat(),
        "valor_total": reserva.valor_total,
    }


def test_reserva_worker_confirma_e_grava_auditoria(db_session):
    reserva = _criar_reserva_pendente(db_session)
    mongo_db = MagicMock()
    mongo_db.historico_auditoria.insert_one = AsyncMock()
    mensagem = _criar_mensagem_mock(_payload_reserva(reserva))

    with (
        patch.object(reserva_worker, "SessionLocal", return_value=db_session),
        patch.object(reserva_worker, "get_mongo_db", return_value=mongo_db),
        patch.object(reserva_worker.asyncio, "sleep", new_callable=AsyncMock),
    ):
        asyncio.run(reserva_worker.processar_mensagem(mensagem))

    reserva_atual = db_session.get(Reserva, reserva.id)
    assert reserva_atual.status == "Confirmada"
    mongo_db.historico_auditoria.insert_one.assert_awaited_once()
    documento = mongo_db.historico_auditoria.insert_one.await_args.args[0]
    assert documento["reserva_id"] == str(reserva.id)
    assert documento["status"] == "Confirmada"
    assert "Pagamento aprovado" in documento["motivo"]


def test_reserva_worker_cancela_e_registra_overbooking(db_session):
    reserva = _criar_reserva_pendente(db_session)
    conflito = Reserva(
        id=uuid.uuid4(),
        usuario_id=reserva.usuario_id,
        quarto_id=reserva.quarto_id,
        checkin=reserva.checkin + timedelta(days=1),
        checkout=reserva.checkout + timedelta(days=1),
        adultos=1,
        criancas=0,
        bebes=0,
        valor_total=500.0,
        tipo_tarifa="reembolsavel",
        status="Confirmada",
    )
    db_session.add(conflito)
    db_session.commit()
    mongo_db = MagicMock()
    mongo_db.historico_auditoria.insert_one = AsyncMock()
    mensagem = _criar_mensagem_mock(_payload_reserva(reserva))

    with (
        patch.object(reserva_worker, "SessionLocal", return_value=db_session),
        patch.object(reserva_worker, "get_mongo_db", return_value=mongo_db),
    ):
        asyncio.run(reserva_worker.processar_mensagem(mensagem))

    reserva_atual = db_session.get(Reserva, reserva.id)
    assert reserva_atual.status == "Cancelada"
    documento = mongo_db.historico_auditoria.insert_one.await_args.args[0]
    assert documento["status"] == "Cancelada"
    assert "Overbooking" in documento["motivo"]


def test_reserva_worker_ignora_reserva_inexistente_sem_gravar_auditoria(
    db_session,
):
    mongo_db = MagicMock()
    mongo_db.historico_auditoria.insert_one = AsyncMock()
    mensagem = _criar_mensagem_mock(
        {
            "reserva_id": str(uuid.uuid4()),
            "usuario_id": str(uuid.uuid4()),
            "quarto_id": str(uuid.uuid4()),
            "checkin": date.today().isoformat(),
            "checkout": (date.today() + timedelta(days=1)).isoformat(),
            "valor_total": 100.0,
        }
    )

    with (
        patch.object(reserva_worker, "SessionLocal", return_value=db_session),
        patch.object(reserva_worker, "get_mongo_db", return_value=mongo_db),
    ):
        asyncio.run(reserva_worker.processar_mensagem(mensagem))

    mongo_db.historico_auditoria.insert_one.assert_not_awaited()


def test_audit_worker_persiste_mensagem_com_timestamp():
    colecao = MagicMock()
    colecao.insert_one = AsyncMock()
    banco = MagicMock()
    banco.__getitem__.return_value = colecao
    cliente_mongo = MagicMock()
    cliente_mongo.__getitem__.return_value = banco
    mensagem = _criar_mensagem_mock(
        {"tipo_evento": "DISCIPLINA_CRIADA", "nome": "Engenharia de Software"}
    )

    with patch.object(
        audit_worker,
        "AsyncIOMotorClient",
        return_value=cliente_mongo,
    ) as cliente_mongo_class:
        asyncio.run(audit_worker.process_message(mensagem))

    cliente_mongo_class.assert_called_once()
    colecao.insert_one.assert_awaited_once()
    documento = colecao.insert_one.await_args.args[0]
    assert documento["tipo_evento"] == "DISCIPLINA_CRIADA"
    assert isinstance(datetime.fromisoformat(documento["timestamp"]), datetime)


def test_audit_worker_captura_json_invalido_sem_propagar_excecao():
    mensagem = _criar_mensagem_mock(b"{json_corrompido")

    asyncio.run(audit_worker.process_message(mensagem))
