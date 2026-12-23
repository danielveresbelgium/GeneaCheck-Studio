# Troubleshooting

| Symptom | Action |
|---|---|
| Process waits without a banner | Normal stdio. Connect through a compatible host and send initialize, initialized and tools/list. |
| Cannot start | Check all extracted runtime files, absolute local paths, drive permissions, project format and timeout. Use the CLI integrity command on a designated copy. |
| project_locked | End the competing operation normally. Never break locks. Retry after reading the revision. Reopen a stale Studio window. |
| stale_revision | Review the new context and validate again. |
| denied or missing tool | Inspect startup switches and host policy. Do not attempt to override them through arguments. |
| not_found_or_private | Check the pointer and life-status policy with the owner. |
| invalid_submission | Inspect issues, correct every path, then validate. Do not put links in claim text. |
| duplicate_submission or timeout | Check discovery_list and project revision before any retry. |
| result_too_large | Reduce depth and limit. Review a large individual report in Studio. |
| Invalid or oversized message | Send one UTF-8 JSON-RPC object per line under 1 MiB. No batches. |
| Slow response | Each request processes a full project snapshot. Use focused context calls, a local disk and generous timeouts. |

For a support request use synthetic data, version, tool name and error code. Remove paths, credentials, names and research content from logs.
