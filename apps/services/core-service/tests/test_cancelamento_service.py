import asyncio
import uuid
from datetime import date, datetime
from unittest.mock import AsyncMock, MagicMock

from app.models.hotel import Cidade, Hotel, Quarto
from app.models.reserva import Reserva
from app.services.cancelamento_service import CancelamentoService


def _criar_reserva_mock(
    *,
    tipo_tarifa: str = "reembolsavel",
    checkin: date = date(2026, 12, 20),
    checkout: date = date(2026, 12, 23),
    valor_total: float = 900.0,
    preco_diaria: float = 300.0,
    snapshot: dict | None = None,
) -> Reserva:
    cidade = Cidade(id=uuid.uuid4(), nome="Fortaleza")
    hotel = Hotel(id=uuid.uuid4(), nome="Hotel Praia", cidade_id=cidade.id, cidade=cidade)
    quarto = Quarto(
        id=uuid.uuid4(),
        hotel_id=hotel.id,
        hotel=hotel,
        numero="101",
        tipo="Luxo",
        preco_diaria=preco_diaria,
        max_adultos=2,
        max_criancas=1,
        ativo=True,
    )
    return Reserva(
        id=uuid.uuid4(),
        usuario_id=uuid.uuid4(),
        quarto_id=quarto.id,
        quarto=quarto,
        checkin=checkin,
        checkout=checkout,
        adultos=2,
        criancas=0,
        bebes=0,
        valor_total=valor_total,
        tipo_tarifa=tipo_tarifa,
        status="Confirmada",
        cotacao_snapshot=snapshot,
    )


def test_cenario_1_reembolsavel_antecipado_sem_multa(db_session, mongo_db):
    service = CancelamentoService(db_session, mongo_db)
    reserva = _criar_reserva_mock(tipo_tarifa="reembolsavel", valor_total=900.0)

    agora = datetime(2026, 12, 18, 10, 0)

    res = service.calcular_politica(reserva, data_referencia=agora)

    assert res["dentro_do_prazo"] is True
    assert res["valor_multa"] == 0.0
    assert res["valor_reembolso"] == 900.0
    assert "Cenário 1" in res["cenario_identificado"]


def test_cenario_2_reembolsavel_tardio_cobra_uma_diaria_do_snapshot(db_session, mongo_db):
    service = CancelamentoService(db_session, mongo_db)
    snapshot = {"diarias": [{"data": "2026-12-20", "valor_final": 350.0}]}
    reserva = _criar_reserva_mock(
        tipo_tarifa="reembolsavel",
        valor_total=1050.0,
        snapshot=snapshot,
    )
    agora = datetime(2026, 12, 19, 14, 0)

    res = service.calcular_politica(reserva, data_referencia=agora)

    assert res["dentro_do_prazo"] is False
    assert res["valor_multa"] == 350.0
    assert res["valor_reembolso"] == 700.0
    assert "Cenário 2" in res["cenario_identificado"]


def test_cenario_3_nao_reembolsavel_antecipado_retencao_total(db_session, mongo_db):
    service = CancelamentoService(db_session, mongo_db)
    reserva = _criar_reserva_mock(tipo_tarifa="nao_reembolsavel", valor_total=800.0)
    agora = datetime(2026, 12, 10, 12, 0)

    res = service.calcular_politica(reserva, data_referencia=agora)

    assert res["dentro_do_prazo"] is True
    assert res["valor_multa"] == 800.0
    assert res["valor_reembolso"] == 0.0
    assert "Cenário 3" in res["cenario_identificado"]


def test_cenario_4_nao_reembolsavel_tardio_retencao_total(db_session, mongo_db):
    service = CancelamentoService(db_session, mongo_db)
    reserva = _criar_reserva_mock(tipo_tarifa="nao_reembolsavel", valor_total=800.0)
    agora = datetime(2026, 12, 20, 10, 0)

    res = service.calcular_politica(reserva, data_referencia=agora)

    assert res["dentro_do_prazo"] is False
    assert res["valor_multa"] == 800.0
    assert res["valor_reembolso"] == 0.0
    assert "Cenário 4" in res["cenario_identificado"]


def test_extrair_valor_uma_diaria_fallback_sem_snapshot_e_sem_quarto():
    reserva = Reserva(
        id=uuid.uuid4(),
        usuario_id=uuid.uuid4(),
        quarto_id=uuid.uuid4(),
        checkin=date(2026, 12, 10),
        checkout=date(2026, 12, 14),
        adultos=1,
        criancas=0,
        bebes=0,
        valor_total=1000.0,
        tipo_tarifa="reembolsavel",
        status="Confirmada",
        cotacao_snapshot=None,
    )
    assert CancelamentoService.extrair_valor_uma_diaria(reserva) == 250.0


def test_registrar_auditoria_cancelamento_grava_no_mongo(db_session):
    mongo_db = MagicMock()
    colecao = MagicMock()
    colecao.insert_one = AsyncMock()
    mongo_db.__getitem__.return_value = colecao

    service = CancelamentoService(db_session, mongo_db)
    reserva = _criar_reserva_mock()
    politica = service.calcular_politica(reserva, data_referencia=datetime(2026, 12, 10, 10, 0))

    asyncio.run(
        service.registrar_auditoria_cancelamento(reserva, politica, motivo_usuario="Imprevisto")
    )

    mongo_db.__getitem__.assert_called_with("historico_auditoria")
    colecao.insert_one.assert_awaited_once()
    doc_inserido = colecao.insert_one.call_args.args[0]
    assert doc_inserido["tipo_evento"] == "CANCELAMENTO_RESERVA"
    assert doc_inserido["motivo_usuario"] == "Imprevisto"


def test_registrar_auditoria_nao_propaga_erro_do_mongo(db_session):
    mongo_db = MagicMock()
    colecao = MagicMock()
    colecao.insert_one = AsyncMock(side_effect=RuntimeError("Mongo fora do ar"))
    mongo_db.__getitem__.return_value = colecao

    service = CancelamentoService(db_session, mongo_db)
    reserva = _criar_reserva_mock()
    politica = service.calcular_politica(reserva, data_referencia=datetime(2026, 12, 10, 10, 0))

    asyncio.run(service.registrar_auditoria_cancelamento(reserva, politica))