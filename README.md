<p align="center"><img src="docs/images/banner.svg" alt="google-tasks-mcp" width="100%"></p>

<p align="center">
  <a href="https://github.com/RicardovSantos/google-tasks-mcp/actions/workflows/ci.yml"><img src="https://github.com/RicardovSantos/google-tasks-mcp/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <img src="https://img.shields.io/badge/python-3.12-3776ab" alt="Python 3.12">
  <img src="https://img.shields.io/badge/licen%C3%A7a-MIT-green" alt="MIT">
</p>

Servidor [MCP](https://modelcontextprotocol.io) que dá ao Claude (ou a qualquer cliente MCP) acesso às suas tarefas do **Google Tasks**: listar, buscar, criar, editar, concluir, reordenar e excluir. O Google é a fonte única dos dados e a interface onde você consulta e edita as mesmas tarefas. **Não existe banco de dados próprio.**

<p align="center"><img src="docs/images/fluxo-tasks.svg" alt="Das tarefas do Google ao Claude" width="90%"></p>

## Por que eu fiz este MCP

| Problema | Solução |
|---|---|
| Minhas pendências ficavam espalhadas, e eu queria que a IA criasse e organizasse tarefas direto no Google Tasks, separadas da agenda. | OAuth, subtarefas e uma regra clara do que vai para o Tasks e do que vai para o Calendar, sem banco próprio. |

## Ferramentas

| Ferramenta | O que faz |
|---|---|
| `status_google_tasks` | Confere se o OAuth está configurado e autorizado |
| `listar_listas_de_tarefas` | Suas listas de tarefas |
| `listar_tarefas`, `buscar_tarefas`, `obter_tarefa` | Leitura com filtro por status e data, busca por texto e detalhe de uma tarefa |
| `criar_tarefa` | Cria tarefa, com data de vencimento, notas e subtarefas |
| `editar_tarefa`, `concluir_tarefa`, `reabrir_tarefa` | Altera, conclui e reabre |
| `mover_ordenar_tarefa` | Reordena, transforma em subtarefa ou move para outra lista |
| `excluir_tarefa` | Exclui (as instruções do servidor pedem fazer isso só a pedido explícito do usuário) |

## Limites da API do Google Tasks

- Não expõe a configuração de **recorrência** do aplicativo: configure recorrências no app Google Tasks.
- O campo `due` guarda **só a data**, não um horário reservado. Para horários, use o Google Calendar.
- Subtarefa tem só um nível.

## Configuração no Google (uma vez)

1. No [Google Cloud Console](https://console.cloud.google.com), crie ou escolha um projeto e ative a **Google Tasks API**.
2. Configure a tela de consentimento OAuth. Em modo de teste, o refresh token vence em 7 dias: para uso contínuo, publique o app (em *Público-alvo*).
3. Crie um cliente OAuth do tipo **Aplicativo da Web** com o redirecionamento `<PUBLIC_URL>/<MCP_SECRET>/oauth/callback`.
4. Guarde `GOOGLE_CLIENT_ID` e `GOOGLE_CLIENT_SECRET` no painel de segredos do seu host.

Escopo solicitado: `https://www.googleapis.com/auth/tasks`.

## Rodando

```bash
git clone https://github.com/RicardovSantos/google-tasks-mcp
cd google-tasks-mcp
cp .env.example .env        # preencha (tabela abaixo)
docker compose up --build   # ou: pip install -r requirements.txt && uvicorn server:app --port 8000
```

1. **Autorizar (uma vez):** abra `<PUBLIC_URL>/<MCP_SECRET>/oauth/start`, entre com a conta dona das tarefas e aceite. O token é salvo no volume `/data`.
2. **Conectar no Claude:** *Configurações → Conectores → Adicionar conector personalizado* com `<PUBLIC_URL>/<MCP_SECRET>/mcp`. **A URL é a senha.**
3. **Testar:** `status_google_tasks`.

Em produção, coloque um proxy reverso com HTTPS na frente (o Google exige HTTPS no redirecionamento, exceto `localhost`).

### Variáveis de ambiente

| Variável | Obrigatória | Onde obter / para quê |
|---|---|---|
| `MCP_SECRET` | **sim** | Segredo da URL, mínimo 24 caracteres (`A-Za-z0-9_-`). Gere com `python -c "import secrets;print(secrets.token_urlsafe(32))"`. Sem ele o servidor não sobe |
| `PUBLIC_URL` | **sim** | Endereço público do serviço. Também define o `Host` aceito pelo servidor (proteção contra DNS rebinding) |
| `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` | **sim** | Cliente OAuth do passo 3 acima. **Nunca** no repositório |
| `GOOGLE_TOKEN_FILE` | não | Padrão `/data/google-token.json` (monte `/data` como volume) |
| `PORT` | não | Padrão `8000` |

## Testes

```bash
pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -q
```

Os testes (20) cobrem o handshake MCP, validação de `Host`, fluxo OAuth e as ferramentas, com a API do Google simulada: não precisam de rede nem de credencial. O CI roda testes, build da imagem Docker e varredura de segredos (gitleaks).

## Segurança e limitações

Veja [SECURITY.md](SECURITY.md).

## Licença

[MIT](LICENSE) · Ricardo Santos
