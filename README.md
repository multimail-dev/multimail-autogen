> [!NOTE]
> **Archived — Legacy MultiMail v1 Repository**
>
> Hosted MultiMail v1 has been sunset. Active development has moved to the open-source post-quantum MultiMail v2 and Layr0 stack under [`ghstparticle`](https://github.com/ghstparticle):
>
> - **[`ghstparticle/multimail`](https://github.com/ghstparticle/multimail)** — Post-quantum verifiable email for AI agents on Cloudflare Workers (`X-MM-Proof` v4 ML-DSA-65, Lean 4 verified).
> - **[`ghstparticle/layr0-core`](https://github.com/ghstparticle/layr0-core)** — Shared post-quantum agent identity, local key custody (`layr0 agent`), MCP server (`layr0_*` + `email_*`), and offline verifier (`curl -fsSL https://layr0.dev/install.sh | sh`).
> - **AI agent setup:** [https://layr0.dev/skill.md](https://layr0.dev/skill.md)

# MultiMail + AutoGen Examples

Example agents that use [Microsoft AutoGen](https://microsoft.github.io/autogen/) with [MultiMail](https://multimail.dev) for AI-powered email workflows.

## Examples

### 1. Customer Support Agent (`examples/customer_support_agent.py`)

A single AutoGen `AssistantAgent` that monitors an inbox and auto-responds to customer emails. It reads each email, tags it by category and priority, and drafts a professional reply.

**What it demonstrates:**
- AutoGen tool calling with the MultiMail Python SDK
- `RoundRobinGroupChat` with a single agent
- Tagging emails for tracking
- Automated reply generation

### 2. Email Triage Agent (`examples/email_triage_agent.py`)

A two-agent team using `SelectorGroupChat`:
- **inbox_reader** — fetches and presents email content
- **triage_agent** — classifies emails by category, priority, and sentiment

**What it demonstrates:**
- Multi-agent coordination with `SelectorGroupChat`
- Separation of I/O (reading emails) from logic (classification)
- Contact management (auto-adding new senders)
- Structured output (summary table)

## Setup

1. **Install dependencies:**

```bash
uv sync                          # uses .python-version, pyproject.toml and uv.lock
# or: pip install -r requirements.txt
```

Your Python must be linked against OpenSSL 3.5.0 or newer. See [Post-quantum TLS](#post-quantum-tls-key-exchange).

2. **Configure environment:**

```bash
cp .env.example .env
```

Edit `.env` with your keys:
- `OPENAI_API_KEY` — your OpenAI API key ([platform.openai.com](https://platform.openai.com))
- `MULTIMAIL_API_KEY` — your MultiMail API key ([multimail.dev](https://multimail.dev))
- `MULTIMAIL_MAILBOX_ID` — your mailbox ID (find it in the MultiMail dashboard)

3. **Run an example:**

```bash
python examples/customer_support_agent.py
python examples/email_triage_agent.py
```

## How it works

AutoGen agents use **tool calling** to interact with MultiMail. Each tool is a plain Python function that calls the MultiMail SDK. AutoGen handles the LLM conversation loop, tool dispatch, and multi-agent coordination.

```
User Task
  |
  v
AutoGen Agent (GPT-4o)
  |-- decides which tool to call
  v
Tool Function (e.g., check_inbox)
  |-- calls MultiMail Python SDK
  v
MultiMail API (https://api.multimail.dev)
  |-- returns email data
  v
AutoGen Agent
  |-- processes result, calls next tool or responds
```

## Post-quantum TLS (key exchange)

`api.multimail.dev` and `api.openai.com` both accept the hybrid `X25519MLKEM768` key exchange over TLS 1.3. Python's `ssl` module, and `httpx` on top of it, uses that group by default when Python is linked against **OpenSSL 3.5.0 or newer**. No code changes are needed. On OpenSSL 3.0.x, or the LibreSSL in macOS system Python, the connection silently falls back to classical X25519.

Python 3.10+ is required. Check which OpenSSL your interpreter uses:

```bash
python3 scripts/check_pqc_tls.py           # exits 1 if OpenSSL < 3.5.0
python3 scripts/check_pqc_tls.py --probe   # also runs a TLS 1.3 handshake against both APIs
```

If the check fails, `uv python install 3.12` gives you a CPython build that bundles OpenSSL 3.5+, and `uv sync` uses it through `.python-version`. Python versions before 3.15 cannot report the negotiated group, so `--probe` prints a matching `openssl s_client` command to confirm it.

## Compliance

MultiMail handles regulatory compliance at the infrastructure layer — no SDK-side code changes needed:

- **EU AI Act Article 50**: Every AI-sent email includes a cryptographically signed `ai_generated` disclosure in the `X-MultiMail-Identity` header
- **US State Laws**: Maine, New York, California, Illinois — AI disclosure built into email delivery
- **CAN-SPAM**: Unsubscribe headers and physical address footers on all outbound email
- **Formally Verified**: Lean 4 proofs of identity header tamper evidence

These examples are current for MultiMail v0.5.4.

See [multimail.dev/use-cases/eu-ai-act-email-compliance](https://multimail.dev/use-cases/eu-ai-act-email-compliance) for details.

## MultiMail oversight modes

MultiMail supports graduated trust levels for agent email access:

| Mode | Behavior |
|------|----------|
| `gated_all` | Agent drafts, human approves everything |
| `gated_send` | Agent reads freely, human approves outbound (default) |
| `monitored` | Agent sends freely, human can review |
| `autonomous` | Full agent control |

Start with `gated_send` and increase autonomy as you build trust.

## Learn more

- [MultiMail documentation](https://multimail.dev)
- [MultiMail Python SDK](https://pypi.org/project/multimail/)
- [AutoGen documentation](https://microsoft.github.io/autogen/)
- [AutoGen AgentChat tutorial](https://microsoft.github.io/autogen/stable/user-guide/agentchat-user-guide/tutorial/agents.html)
