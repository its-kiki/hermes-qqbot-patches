# hermes-qqbot-patches

Local patches for the Hermes **QQ Bot** platform plugin (`adapter.py`), kept
separate so each fix can be applied, reviewed, or dropped independently —
for example if upstream fixes one of them first.

Target: `qqbot` plugin v2.0.2 from
[`NousResearch/hermes-official-plugins`](https://github.com/NousResearch/hermes-official-plugins)
(catalog pin `29d4315d151fed9cd4c8c4e196f3dc5007ad4167`), Hermes Agent 1.0.5.
The previous target was v2.0.1 (`a2cd37a6`); patch 02's context was refreshed
for the chat-type-persistence hunks (`613bb0cc`/`7ca53b05`) in `_ingest` —
semantics unchanged.

Apply in order, to **both** copies when running `gateway.multiplex_profiles`
— the multiplexer loads each profile's own plugin copy, so the default
profile's copy does not serve a secondary profile (e.g. `chino`):

| Patch | Issue |
| --- | --- |
| [`qqbot-01-sender-names.patch`](qqbot-01-sender-names.patch) | 1. Sender names |
| [`qqbot-02-quoted-channel-context.patch`](qqbot-02-quoted-channel-context.patch) | 2. Quoted context vs. slash commands |

## 1. `qqbot-01-sender-names.patch` — shared-session messages had no speaker

In a shared group session (`group_sessions_per_user: false`) the agent could
not tell who spoke: the QQ group/C2C/guild-DM handlers never forwarded a
display name, and core's `label_shared_sender` only attributes when
`source.user_name` is set.

The patch forwards `user_name` in all three handlers — group:
`author.member_nickname` (fallback `author.username`); C2C and guild DM:
`author.username` — empty values normalized to `None`. The guild-message
handler already forwarded a name; group/C2C/DM did not.

Test: [`tests/test_qqbot_sender_names.py`](tests/test_qqbot_sender_names.py)

## 2. `qqbot-02-quoted-channel-context.patch` — attached recent messages broke `/commands`

In QQ, @-mentioning the bot with “attach recent messages” (or quoting)
arrives as `message_type: 103` with the history pre-rendered into
`msg_elements[].content`
(`=== 消息 1 ===\n[消息内容] …`). The adapter prepended that block into
`text`, so a `/status` never started at offset 0, `is_command()` failed,
and the command was sent to the agent as plain text.

The patch moves the quoted block from `text` into
`MessageEvent.channel_context`. Core prepends `channel_context` only after
slash-command dispatch (`gateway/run_inbound.py`), so `/status` with
attached context parses as a command again. The now-dead
`_merge_quote_into` helper is removed.

Test: [`tests/test_qqbot_quoted_context.py`](tests/test_qqbot_quoted_context.py)

## Re-applying after a Hermes upgrade

Plugin installs are overwritten on upgrade/reinstall, so re-apply both
patches (in order) to each profile's copy, then restart the gateway:

```bash
for d in "$HERMES_HOME/plugins/qqbot" "$HERMES_HOME/profiles/chino/plugins/qqbot"; do
  (cd "$d" \
    && git apply /path/to/hermes-qqbot-patches/qqbot-01-sender-names.patch \
    && git apply /path/to/hermes-qqbot-patches/qqbot-02-quoted-channel-context.patch)
done
# restart the (multiplexed) gateway so the adapters reload
```

(`git apply` only needs the plugin root as cwd; the patch paths are
`a/adapter.py` → `b/adapter.py`.)

## Notes

- Neither patch touches Hermes core; both live entirely in the plugin's
  `adapter.py`. If upstream lands an equivalent fix, drop the corresponding
  patch with `git apply -R`.
- The `message_type=103` / `msg_elements` shape above was confirmed against
  a live QQ payload on 2026-12-17 with a temporary structure-only capture
  probe (since removed).
- Related upstream context (not patched here): multiplexed gateways read
  `group_sessions_per_user` from the launching profile, not each served
  profile's own config — see NousResearch/hermes-agent#163603.
