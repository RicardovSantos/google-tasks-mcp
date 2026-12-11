"""Define o ambiente antes de qualquer teste importar o servidor."""
import os

os.environ.setdefault("MCP_SECRET", "test-secret-value-that-is-long-enough-123456")
os.environ.setdefault("PUBLIC_URL", "https://mcp.exemplo.com")
os.environ.setdefault("GOOGLE_CLIENT_ID", "client-id")
os.environ.setdefault("GOOGLE_CLIENT_SECRET", "client-secret")
