import json
import os

os.environ.setdefault("MCP_SECRET", "test-secret-value-that-is-long-enough-123456")
os.environ.setdefault("PUBLIC_URL", "https://mcp.exemplo.com")
os.environ.setdefault("GOOGLE_CLIENT_ID", "client-id")
os.environ.setdefault("GOOGLE_CLIENT_SECRET", "client-secret")

import pytest
from starlette.testclient import TestClient

import server

SECRET = server.MCP_SECRET
PUBLIC_HOST = "mcp.exemplo.com"
MCP_HEADERS = {
    "Accept": "application/json, text/event-stream",
    "Content-Type": "application/json",
}
INIT = {
    "jsonrpc": "2.0", "id": 1, "method": "initialize",
    "params": {"protocolVersion": "2025-03-26", "capabilities": {},
               "clientInfo": {"name": "pytest", "version": "1"}},
}


@pytest.fixture(scope="module")
def client():
    # O session manager do MCP só pode rodar uma vez por instância: um client para o módulo.
    with TestClient(server.app, base_url=f"https://{PUBLIC_HOST}") as c:
        yield c


def test_mcp_accepts_public_host(client):
    """Regressão: atrás do proxy o Host é o domínio público, não localhost."""
    r = client.post(f"/{SECRET}/mcp", json=INIT, headers=MCP_HEADERS)
    assert r.status_code == 200, r.text


def test_mcp_rejects_foreign_host(client):
    r = client.post(f"/{SECRET}/mcp", json=INIT, headers={**MCP_HEADERS, "host": "evil.example.com"})
    assert r.status_code == 421


def test_mcp_wrong_secret_is_not_found(client):
    r = client.post("/errado/mcp", json=INIT, headers=MCP_HEADERS)
    assert r.status_code == 404


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["status"] == "ok"


def test_oauth_start_redirects_to_google(client, monkeypatch):
    monkeypatch.setattr(server, "GOOGLE_CLIENT_ID", "client-id")
    monkeypatch.setattr(server, "GOOGLE_CLIENT_SECRET", "client-secret")
    r = client.get(f"/{SECRET}/oauth/start", follow_redirects=False)
    assert r.status_code == 302
    loc = r.headers["location"]
    assert loc.startswith("https://accounts.google.com/")
    assert "auth%2Ftasks" in loc and "access_type=offline" in loc


def test_oauth_callback_rejects_unknown_state(client):
    r = client.get(f"/{SECRET}/oauth/callback?state=nope&code=x")
    assert r.status_code == 400


@pytest.fixture
def fake_google(monkeypatch):
    """Substitui a chamada HTTP ao Google por um dicionário em memória."""
    calls = []
    lists = [{"id": "L1", "title": "Minhas tarefas"}]
    tasks = {
        "L1": [
            {"id": f"a{i}", "title": f"Aberta {i}", "status": "needsAction"}
            for i in range(5)
        ] + [
            {"id": "c1", "title": "Feita", "status": "completed",
             "due": "2026-12-01T00:00:00.000Z"},
            {"id": "s1", "title": "Sub", "status": "needsAction", "parent": "a0",
             "notes": "Comprar Pão", "due": "2026-12-03T00:00:00.000Z"},
        ]
    }

    async def fake(method, path, *, params=None, body=None):
        calls.append((method, path, params, body))
        if path == "users/@me/lists":
            return {"items": lists}
        if path.startswith("lists/L1/tasks") and method == "GET" and path.endswith("/tasks"):
            show_completed = (params or {}).get("showCompleted") == "true"
            items = [t for t in tasks["L1"] if show_completed or t["status"] != "completed"]
            return {"items": items}
        if method == "POST" and path == "lists/L1/tasks":
            tid = "new" if not params else f"sub{len(calls)}"
            return {"id": tid, **body, "status": "needsAction",
                    **({"parent": params["parent"]} if params and "parent" in params else {})}
        if method == "PATCH":
            return {"id": "a0", "title": "x", **body}
        return {}

    monkeypatch.setattr(server, "_google", fake)
    return calls


@pytest.mark.asyncio
async def test_listar_concluidas_nao_some_com_muitas_abertas(fake_google):
    out = json.loads(await server.listar_tarefas(status="concluidas", limite=3))
    assert [t["id"] for t in out] == ["c1"]


@pytest.mark.asyncio
async def test_listar_abertas_exclui_concluidas_e_expoe_parent(fake_google):
    out = json.loads(await server.listar_tarefas())
    ids = {t["id"] for t in out}
    assert "c1" not in ids and "s1" in ids
    assert next(t for t in out if t["id"] == "s1")["tarefa_pai_id"] == "a0"


@pytest.mark.asyncio
async def test_listar_filtra_por_data(fake_google):
    out = json.loads(await server.listar_tarefas(
        status="todas", data_de="2026-12-02", data_ate="2026-12-31"))
    assert [t["id"] for t in out] == ["s1"]


@pytest.mark.asyncio
async def test_buscar_ignora_maiusculas(fake_google):
    out = json.loads(await server.buscar_tarefas("pão"))
    assert [t["id"] for t in out] == ["s1"]


@pytest.mark.asyncio
async def test_criar_usa_lista_padrao_e_data(fake_google):
    out = json.loads(await server.criar_tarefa("Estudar", data_vencimento="2026-12-05"))
    assert out["criada"] is True
    method, path, _, body = fake_google[-1]
    assert (method, path) == ("POST", "lists/L1/tasks")
    assert body == {"title": "Estudar", "due": "2026-12-05T00:00:00.000Z"}


@pytest.mark.asyncio
async def test_criar_com_subtarefas_mantem_ordem_e_pai(fake_google):
    out = json.loads(await server.criar_tarefa(
        "Mudança", notas="⏳ PENDENTE\n• Caixas", subtarefas=["Caixas", " ", "Frete", "Internet"]))
    posts = [c for c in fake_google if c[0] == "POST"]
    assert len(posts) == 4  # pai + 3 subtarefas (a vazia é ignorada)
    assert posts[0][2] is None and posts[0][3]["notes"] == "⏳ PENDENTE\n• Caixas"
    assert posts[1][2] == {"parent": "new"} and posts[1][3] == {"title": "Caixas"}
    assert posts[2][2] == {"parent": "new", "previous": out["subtarefas"][0]["id"]}
    assert posts[3][2]["previous"] == out["subtarefas"][1]["id"]
    assert [s["titulo"] for s in out["subtarefas"]] == ["Caixas", "Frete", "Internet"]
    assert all(s["tarefa_pai_id"] == "new" for s in out["subtarefas"])


@pytest.mark.asyncio
async def test_criar_como_subtarefa_usa_parent_e_nao_aninha(fake_google):
    await server.criar_tarefa("Etapa", tarefa_pai_id="a0")
    assert fake_google[-1][2] == {"parent": "a0"}
    with pytest.raises(ValueError):
        await server.criar_tarefa("Etapa", tarefa_pai_id="a0", subtarefas=["x"])


def test_instrucoes_orientam_subtarefas_e_texto_puro():
    text = server.mcp.instructions
    assert "subtarefas" in text and "PENDENTE" in text and "DECISÃO PENDENTE" in text
    assert "texto puro" in text.lower() and "JÁ FEITO" in text


@pytest.mark.asyncio
async def test_editar_exige_algum_campo(fake_google):
    with pytest.raises(ValueError):
        await server.editar_tarefa("L1", "a0")


@pytest.mark.asyncio
async def test_concluir_e_reabrir(fake_google):
    await server.concluir_tarefa("L1", "a0")
    assert fake_google[-1][3] == {"status": "completed"}
    await server.reabrir_tarefa("L1", "a0")
    assert fake_google[-1][3] == {"status": "needsAction", "completed": None}


@pytest.mark.asyncio
async def test_status_sem_token_orienta_autorizacao(monkeypatch, tmp_path):
    monkeypatch.setattr(server, "GOOGLE_TOKEN_FILE", tmp_path / "nao-existe.json")
    out = json.loads(await server.status_google_tasks())
    assert out["conectado"] is False and "oauth/start" in out["url_autorizacao"]
