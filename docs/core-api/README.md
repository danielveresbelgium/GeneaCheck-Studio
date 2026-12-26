# GeneaCheck Core API v1

## Phase 2 additions

The [CLI adapter](../cli/README.md) is a Core v1 client. No subprocess dependency is needed for another host. See services.md for additions and ../cli/project-locking.md for the coordination protocol.


Use Python 3.14.11 from the source distribution. Run the [synthetic example](example.py) from the project root with `python -m docs.core-api.example`. It creates a temporary database and prints previews without applying them. The service works without a QApplication. The Windows application remains a desktop program.

Read the [audit and sequence](architecture.md), [service inventory](services.md), [wire types](data-contracts.md), [permissions and transactions](permissions.md) and [external research guide](research-submissions.md). The [verification report](../../REPORT_090.md) records remaining limits. GPL-3.0-only.

## 1.0.2 additions

app.agent.AgentService is the restricted MCP service. Core sessions from MCP are limited to DEFAULT and use the CLI lease and schema checks. Do not expose raw Core methods to a model. Submission adds optional model and stored client, channel, submitted, revision and submitted_claim fields. app.submission.Invalid carries an issues array. No database migration. See [MCP](../mcp/README.md) and [external input](../mcp/submission.schema.json).
