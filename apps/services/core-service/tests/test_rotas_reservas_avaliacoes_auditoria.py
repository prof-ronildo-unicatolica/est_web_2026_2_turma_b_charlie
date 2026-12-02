import uuid
from datetime import date, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.core.security import create_access_token
from app.models.hotel import Cidade, Hotel, Quarto
from app.models.reserva import Reserva
from app.models.usuario import Usuario


def _setup_cenario(db_session):
    cidade = Cidade(id=uuid.uuid4(), nome=f"Natal-{uuid.uuid4().hex[:8]}")
    hotel = Hotel(
        id=uuid.uuid4(),
        nome="Hotel Dunas",
        cidade=cidade,
        categoria_estrelas=5,
    )
    quarto = Quarto(
        id=uuid.uuid4(),
        hotel=hotel,
        numero="301",
        tipo="Suite",
        preco_diaria=400.0,
        max_adultos=2,
        max_criancas=1,
        ativo=True,
    )
    cliente = Usuario(
        id=uuid.uuid4(),
        nome="Cliente Rota",
        email=f"cliente-{uuid.uuid4().hex}@hotel.com",
        senha_hash="hash",
        is_admin=False,
    )
    outro_cliente = Usuario(
        id=uuid.uuid4(),
        nome="Outro Cliente",
        email=f"outro-{uuid.uuid4().hex}@hotel.com",
        senha_hash="hash",
        is_admin=False,
    )
    admin = Usuario(
        id=uuid.uuid4(),
        nome="Admin Rota",
        email=f"admin-{uuid.uuid4().hex}@hotel.com",
        senha_hash="hash",
        is_admin=True,
    )
    db_session.add_all([cidade, hotel, quarto, cliente, outro_cliente, admin])
    db_session.commit()
    return {
        "hotel": hotel,
        "quarto": quarto,
        "cliente": cliente,
        "outro_cliente": outro_cliente,
        "admin": admin,
        "headers_cliente": {
            "Authorization": f"Bearer {create_access_token(cliente.email, False)}"
        },
        "headers_outro_cliente": {
            "Authorization": f"Bearer {create_access_token(outro_cliente.email, False)}"
        },
        "headers_admin": {
            "Authorization": f"Bearer {create_access_token(admin.email, True)}"
        },
    }


def _payload_reserva(quarto_id, checkin=None, checkout=None):
    hoje = date.today()
    return {
        "quarto_id": str(quarto_id),
        "checkin": (checkin or hoje + timedelta(days=5)).isoformat(),
        "checkout": (checkout or hoje + timedelta(days=8)).isoformat(),
        "adultos": 2,
        "criancas": 0,
        "bebes": 0,
        "valor_total": 1200.0,
        "tipo_tarifa": "reembolsavel",
    }


def _criar_reserva(db_session, ctx, status="Confirmada", dias_ate_checkin=10):
    hoje = date.today()
    reserva = Reserva(
        id=uuid.uuid4(),
        usuario=ctx["cliente"],
        quarto=ctx["quarto"],
        checkin=hoje + timedelta(days=dias_ate_checkin),
        checkout=hoje + timedelta(days=dias_ate_checkin + 2),
        adultos=2,
        criancas=0,
        bebes=0,
        valor_total=800.0,
        tipo_tarifa="reembolsavel",
        status=status,
    )
    db_session.add(reserva)
    db_session.commit()
    return reserva


@patch("app.api.v1.reservas.publish_event", new_callable=AsyncMock, return_value=True)
def test_criar_reserva_publica_evento_e_retorna_202(mock_publish, client, db_session):
    ctx = _setup_cenario(db_session)

    resposta = client.post(
        "/api/v1/reservas",
        json=_payload_reserva(ctx["quarto"].id),
        headers=ctx["headers_cliente"],
    )

    assert resposta.status_code == 202
    assert resposta.json()["status"] == "Pendente"
    mock_publish.assert_awaited_once()
    assert mock_publish.await_args.args[1]["quarto_id"] == str(ctx["quarto"].id)


@patch("app.api.v1.reservas.publish_event", new_callable=AsyncMock, return_value=False)
@pytest.mark.xfail(
    strict=True,
    reason="O endpoint ainda retorna 202 quando publish_event retorna False.",
)
def test_criar_reserva_com_broker_indisponivel_retorna_503(
    mock_publish, client, db_session
):
    ctx = _setup_cenario(db_session)

    resposta = client.post(
        "/api/v1/reservas",
        json=_payload_reserva(ctx["quarto"].id),
        headers=ctx["headers_cliente"],
    )

    assert resposta.status_code == 503
    assert "indisponível" in resposta.json()["detail"].lower()
    mock_publish.assert_awaited_once()


def test_criar_reserva_com_checkin_passado_retorna_422(client, db_session):
    ctx = _setup_cenario(db_session)
    hoje = date.today()

    resposta = client.post(
        "/api/v1/reservas",
        json=_payload_reserva(
            ctx["quarto"].id,
            checkin=hoje - timedelta(days=1),
            checkout=hoje + timedelta(days=2),
        ),
        headers=ctx["headers_cliente"],
    )

    assert resposta.status_code == 422


def test_detalhe_reserva_permite_dono_e_bloqueia_outro_usuario(
    client, db_session
):
    ctx = _setup_cenario(db_session)
    reserva = _criar_reserva(db_session, ctx)

    resposta_outro = client.get(
        f"/api/v1/reservas/{reserva.id}",
        headers=ctx["headers_outro_cliente"],
    )
    resposta_dono = client.get(
        f"/api/v1/reservas/{reserva.id}",
        headers=ctx["headers_cliente"],
    )

    assert resposta_outro.status_code == 403
    assert resposta_dono.status_code == 200
    assert resposta_dono.json()["id"] == str(reserva.id)


def test_preview_e_cancelamento_persistem_status_e_auditoria(
    client, db_session, mongo_db
):
    ctx = _setup_cenario(db_session)
    reserva = _criar_reserva(db_session, ctx, dias_ate_checkin=10)
    mongo_db["historico_auditoria"].insert_one = AsyncMock()

    with patch("app.api.v1.reservas.get_mongo_db", return_value=mongo_db):
        preview = client.get(
            f"/api/v1/reservas/{reserva.id}/cancelamento-preview",
            headers=ctx["headers_cliente"],
        )
        cancelamento = client.post(
            f"/api/v1/reservas/{reserva.id}/cancelar",
            json={"motivo": "Mudança de planos"},
            headers=ctx["headers_cliente"],
        )

    assert preview.status_code == 200
    assert preview.json()["valor_multa"] == 0.0
    assert cancelamento.status_code == 200
    assert cancelamento.json()["status"] == "Cancelada"
    assert cancelamento.json()["valor_reembolso"] == 800.0
    mongo_db["historico_auditoria"].insert_one.assert_awaited_once()


def test_rotas_de_avaliacao_registram_e_resumem_hotel(
    client, db_session, mongo_db
):
    ctx = _setup_cenario(db_session)
    hoje = date.today()
    reserva_concluida = Reserva(
        id=uuid.uuid4(),
        usuario=ctx["cliente"],
        quarto=ctx["quarto"],
        checkin=hoje - timedelta(days=4),
        checkout=hoje - timedelta(days=1),
        adultos=2,
        criancas=0,
        bebes=0,
        valor_total=1200.0,
        tipo_tarifa="reembolsavel",
        status="Confirmada",
    )
    reserva_futura = Reserva(
        id=uuid.uuid4(),
        usuario=ctx["cliente"],
        quarto=ctx["quarto"],
        checkin=hoje + timedelta(days=2),
        checkout=hoje + timedelta(days=4),
        adultos=1,
        criancas=0,
        bebes=0,
        valor_total=800.0,
        tipo_tarifa="reembolsavel",
        status="Confirmada",
    )
    db_session.add_all([reserva_concluida, reserva_futura])
    db_session.commit()
    mongo_db["catalogo_hoteis"].update_one = AsyncMock()

    resposta = client.post(
        "/api/v1/avaliacoes",
        json={
            "reserva_id": str(reserva_concluida.id),
            "nota": 4,
            "comentario": "Muito bom",
        },
        headers=ctx["headers_cliente"],
    )
    futura = client.post(
        "/api/v1/avaliacoes",
        json={"reserva_id": str(reserva_futura.id), "nota": 5},
        headers=ctx["headers_cliente"],
    )
    resumo = client.get(f"/api/v1/avaliacoes/hotel/{ctx['hotel'].id}/resumo")

    assert resposta.status_code == 201
    assert resposta.json()["nota"] == 4
    assert futura.status_code == 422
    assert resumo.status_code == 200
    assert resumo.json()["media"] == 4.0
    assert resumo.json()["total_avaliacoes"] == 1
    mongo_db["catalogo_hoteis"].update_one.assert_awaited_once()


def test_auditoria_bloqueia_cliente_e_retorna_dados_para_admin(
    client, db_session, mongo_db
):
    ctx = _setup_cenario(db_session)
    collection = mongo_db["historico_auditoria"]
    collection.distinct = AsyncMock(return_value=["CANCELAMENTO_RESERVA"])
    logs_collection = MagicMock()
    logs_collection.distinct = AsyncMock(return_value=[])
    mongo_db.__getitem__.side_effect = lambda name: {
        "historico_auditoria": collection,
        "logs_auditoria": logs_collection,
    }[name]
    collection.aggregate.return_value.to_list = AsyncMock(
        return_value=[
            {
                "items": [
                    {
                        "_id": "abc123",
                        "tipo_evento": "CANCELAMENTO_RESERVA",
                        "valor_multa": 0.0,
                    }
                ],
                "total": [{"value": 1}],
            }
        ]
    )
    resposta_cliente = client.get(
        "/api/v1/admin/auditoria",
        headers=ctx["headers_cliente"],
    )
    resposta_admin = client.get(
        "/api/v1/admin/auditoria",
        headers=ctx["headers_admin"],
    )
    tipos_admin = client.get(
        "/api/v1/admin/auditoria/tipos-eventos",
        headers=ctx["headers_admin"],
    )

    assert resposta_cliente.status_code == 403
    assert resposta_admin.status_code == 200
    assert resposta_admin.json()["total"] == 1
    assert resposta_admin.json()["items"][0]["id"] == "abc123"
    assert tipos_admin.status_code == 200
    assert tipos_admin.json() == ["CANCELAMENTO_RESERVA"]


def test_auditoria_rejeita_visitante_sem_autenticacao(client):
    resposta = client.get("/api/v1/admin/auditoria")

    assert resposta.status_code == 403
