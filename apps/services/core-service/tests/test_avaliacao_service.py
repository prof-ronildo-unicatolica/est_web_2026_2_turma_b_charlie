import asyncio
import uuid
from datetime import date, timedelta
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException

from app.models.avaliacao import Avaliacao
from app.models.hotel import Cidade, Hotel, Quarto
from app.models.reserva import Reserva
from app.models.usuario import Usuario
from app.schemas.avaliacao import AvaliacaoCreateSchema
from app.services.avaliacao_service import AvaliacaoService


@pytest.fixture
def base_avaliacao(db_session, mongo_db):
    cidade = Cidade(id=uuid.uuid4(), nome=f"Recife-{uuid.uuid4().hex[:8]}")
    hotel = Hotel(id=uuid.uuid4(), nome="Hotel Boa Viagem", cidade=cidade)
    quarto = Quarto(
        id=uuid.uuid4(),
        hotel=hotel,
        numero="202",
        tipo="Standard",
        preco_diaria=220.0,
        max_adultos=2,
        max_criancas=0,
        ativo=True,
    )
    hospede = Usuario(
        id=uuid.uuid4(),
        nome="Hóspede Autor",
        email=f"autor-{uuid.uuid4().hex}@hotel.com",
        senha_hash="hash",
        is_admin=False,
    )
    outro_usuario = Usuario(
        id=uuid.uuid4(),
        nome="Outro Hóspede",
        email=f"outro-{uuid.uuid4().hex}@hotel.com",
        senha_hash="hash",
        is_admin=False,
    )
    db_session.add_all([cidade, hotel, quarto, hospede, outro_usuario])
    db_session.flush()

    hoje = date.today()
    reservas = {
        "concluida": Reserva(
            id=uuid.uuid4(),
            usuario=hospede,
            quarto=quarto,
            checkin=hoje - timedelta(days=5),
            checkout=hoje - timedelta(days=2),
            adultos=2,
            criancas=0,
            bebes=0,
            valor_total=660.0,
            tipo_tarifa="reembolsavel",
            status="Confirmada",
        ),
        "hoje": Reserva(
            id=uuid.uuid4(),
            usuario=hospede,
            quarto=quarto,
            checkin=hoje - timedelta(days=2),
            checkout=hoje,
            adultos=1,
            criancas=0,
            bebes=0,
            valor_total=440.0,
            tipo_tarifa="reembolsavel",
            status="Confirmada",
        ),
        "futura": Reserva(
            id=uuid.uuid4(),
            usuario=hospede,
            quarto=quarto,
            checkin=hoje + timedelta(days=2),
            checkout=hoje + timedelta(days=5),
            adultos=2,
            criancas=0,
            bebes=0,
            valor_total=660.0,
            tipo_tarifa="reembolsavel",
            status="Confirmada",
        ),
        "pendente": Reserva(
            id=uuid.uuid4(),
            usuario=hospede,
            quarto=quarto,
            checkin=hoje - timedelta(days=5),
            checkout=hoje - timedelta(days=2),
            adultos=1,
            criancas=0,
            bebes=0,
            valor_total=440.0,
            tipo_tarifa="reembolsavel",
            status="Pendente",
        ),
        "cancelada": Reserva(
            id=uuid.uuid4(),
            usuario=hospede,
            quarto=quarto,
            checkin=hoje - timedelta(days=10),
            checkout=hoje - timedelta(days=7),
            adultos=1,
            criancas=0,
            bebes=0,
            valor_total=440.0,
            tipo_tarifa="reembolsavel",
            status="Cancelada",
        ),
    }
    db_session.add_all(reservas.values())
    db_session.commit()

    collection = mongo_db["catalogo_hoteis"]
    collection.update_one = AsyncMock()
    collection.update_one.reset_mock()
    return {
        "service": AvaliacaoService(db_session, mongo_db),
        "mongo_collection": collection,
        "db_session": db_session,
        "hotel": hotel,
        "hospede": hospede,
        "outro_usuario": outro_usuario,
        "reservas": reservas,
    }


def _payload(reserva, nota=5, comentario="Excelente estadia"):
    return AvaliacaoCreateSchema(
        reserva_id=reserva.id,
        nota=nota,
        comentario=comentario,
    )


def test_registrar_avaliacao_concluida_persiste_e_atualiza_catalogo(base_avaliacao):
    ctx = base_avaliacao

    resposta = asyncio.run(
        ctx["service"].registrar_avaliacao(
            _payload(ctx["reservas"]["concluida"]),
            ctx["hospede"],
        )
    )

    assert resposta.nota == 5
    assert resposta.hotel_id == ctx["hotel"].id
    assert resposta.autor.nome == "Hóspede Autor"
    assert ctx["db_session"].query(Avaliacao).count() == 1
    ctx["mongo_collection"].update_one.assert_awaited_once_with(
        {"_id": str(ctx["hotel"].id)},
        {"$set": {"media_avaliacoes": 5.0, "total_avaliacoes": 1}},
    )


def test_reserva_inexistente_retorna_404(base_avaliacao):
    ctx = base_avaliacao

    with pytest.raises(HTTPException) as exc:
        asyncio.run(
            ctx["service"].registrar_avaliacao(
                AvaliacaoCreateSchema(reserva_id=uuid.uuid4(), nota=4),
                ctx["hospede"],
            )
        )

    assert exc.value.status_code == 404


def test_reserva_de_outro_usuario_retorna_403(base_avaliacao):
    ctx = base_avaliacao

    with pytest.raises(HTTPException) as exc:
        asyncio.run(
            ctx["service"].registrar_avaliacao(
                _payload(ctx["reservas"]["concluida"]),
                ctx["outro_usuario"],
            )
        )

    assert exc.value.status_code == 403


@pytest.mark.parametrize("status_reserva", ["Pendente", "Cancelada"])
def test_reserva_nao_confirmada_retorna_422(base_avaliacao, status_reserva):
    ctx = base_avaliacao

    with pytest.raises(HTTPException) as exc:
        asyncio.run(
            ctx["service"].registrar_avaliacao(
                _payload(ctx["reservas"][status_reserva.lower()]),
                ctx["hospede"],
            )
        )

    assert exc.value.status_code == 422


@pytest.mark.parametrize("reserva_key", ["hoje", "futura"])
def test_checkout_hoje_ou_futuro_retorna_422(base_avaliacao, reserva_key):
    ctx = base_avaliacao

    with pytest.raises(HTTPException) as exc:
        asyncio.run(
            ctx["service"].registrar_avaliacao(
                _payload(ctx["reservas"][reserva_key]),
                ctx["hospede"],
            )
        )

    assert exc.value.status_code == 422


def test_reserva_avaliada_uma_vez_retorna_409_na_repeticao(base_avaliacao):
    ctx = base_avaliacao
    payload = _payload(ctx["reservas"]["concluida"])

    asyncio.run(ctx["service"].registrar_avaliacao(payload, ctx["hospede"]))
    ctx["mongo_collection"].update_one.reset_mock()

    with pytest.raises(HTTPException) as exc:
        asyncio.run(ctx["service"].registrar_avaliacao(payload, ctx["hospede"]))

    assert exc.value.status_code == 409
    ctx["mongo_collection"].update_one.assert_not_awaited()


def test_listar_avaliacoes_hotel_retorna_autor_e_comentario(base_avaliacao):
    ctx = base_avaliacao
    asyncio.run(
        ctx["service"].registrar_avaliacao(
            _payload(ctx["reservas"]["concluida"], nota=4),
            ctx["hospede"],
        )
    )

    avaliacoes = ctx["service"].listar_avaliacoes_hotel(ctx["hotel"].id)

    assert len(avaliacoes) == 1
    assert avaliacoes[0].nota == 4
    assert avaliacoes[0].comentario == "Excelente estadia"
    assert avaliacoes[0].autor.nome == "Hóspede Autor"


def test_listar_avaliacoes_hotel_sem_registros_retorna_lista_vazia(base_avaliacao):
    ctx = base_avaliacao

    assert ctx["service"].listar_avaliacoes_hotel(ctx["hotel"].id) == []
