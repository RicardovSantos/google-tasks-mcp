# Segurança

## Modelo de ameaça (resumo)

O servidor age no Google Tasks **com a conta que o autorizou**: lê, cria, edita, conclui e **exclui** tarefas.

| Risco | Defesa |
|---|---|
| Acesso sem credencial | `MCP_SECRET` com no mínimo 24 caracteres (só `A-Za-z0-9_-`); sem ele o servidor **recusa subir**. O MCP só existe em `/<MCP_SECRET>/mcp` |
| Autorização OAuth sequestrada | O início e o retorno do OAuth ficam sob o segredo; o retorno só vale com um `state` criado pelo servidor, de uso único, que expira em 10 minutos |
| DNS rebinding / Host forjado | Proteção do SDK **ligada**, restrita ao domínio de `PUBLIC_URL` (e `localhost`) |
| Segredos no repositório | Credenciais só em variáveis de ambiente; o token do Google fica no volume `/data`, fora do código |
| Escopo excessivo | Só `auth/tasks`: não acessa Gmail, Drive nem Calendar |
| Texto de terceiros virar instrução | Títulos e notas de tarefas são tratados como dados; as instruções do servidor mandam excluir só a pedido explícito |
| Container com privilégio demais | A imagem roda como usuário sem privilégios (uid 10001) |

## O que **não** está coberto

- O segredo vai **na URL**; não há cabeçalho `Authorization`. Logs de proxy reverso podem registrá-la: trate-a como senha. A comparação do segredo é feita pelo roteador, não em tempo constante.
- A **exclusão não tem etapa de confirmação no servidor**: ela depende de o cliente respeitar a instrução. Um agente induzido por texto malicioso numa tarefa poderia excluir tarefas. Se isso importa para você, use uma conta Google separada.
- `/health` é público e informa apenas se o OAuth está configurado e autorizado.
- O refresh token em `/data/google-token.json` dá acesso às tarefas: proteja o volume.
- Não há TLS embutido nem limite de requisições: use proxy reverso.

## Reportar uma vulnerabilidade

Abra uma *security advisory* privada em **Security → Report a vulnerability** neste repositório. Não abra issue pública com detalhes de exploração.
