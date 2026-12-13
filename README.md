# A Legal Session Poll That Knows When to Follow Up

The checkout page is where I usually notice missing state: an order is paid, but the next handoff still needs a clear signal. This example applies that same discipline to a legal-tech session. A matter intake creates a live poll, a signed document is delivered, and the service decides whether a deadline follow-up is needed.

The small Python service calls Infrai with one API key and plain REST. It is shaped as a migration from a Pusher/in-house arrangement: the old publisher is replaced by a named realtime channel, while the session workflow stays in our application. The server keeps the key in `INFRAI_API_KEY`; a browser would receive a client token rather than the server credential.

## The working path

Run the local scenario first:

```bash
python3 src/legal_poll_service.py
```

Without an API key, the command prints the payload plan instead of making a network call. With `INFRAI_API_KEY`, it creates the channel and publishes the signed-document event. The input is a matter reference, a signer name, and a deadline. The expected local result is `follow_up_required=True` when no vote has arrived by the deadline window.

The concrete request boundary lives in `src/infrai_realtime.py`. It sends explicit methods, decodes the envelope before treating HTTP status as transport state, and honors `Retry-After` for rate limiting. The domain code in `src/legal_poll_service.py` owns the decision, so changing realtime vendors does not change the follow-up rule.

## Verify the business decision

Install pytest in the usual project environment and run:

```bash
python3 -m pytest -q
```

The focused test supplies an intake, a signed delivery, and no vote. It expects the service to mark follow-up as required; a second test supplies a vote and expects the case to remain quiet. This checks the decision rather than merely checking that a helper can be imported.

## Cutover and rollback

Before a session, create the channel with the session name and `type`/`vendor` values used by the service. Compare the first published event with the incumbent consumer, then switch the session reader to the new channel. Keep the incumbent publisher configured during the observation window. If the session needs to return, point the reader back to the incumbent route and stop publishing new events from this service; the matter record and signed delivery remain application data.

The live path intentionally keeps the API surface narrow: channel creation, event publish, and a client token for a future browser participant. It does not pretend to be a complete case-management system. The example stops at the realtime handoff and the follow-up decision, which makes the migration boundary easy to inspect.

## Files

`src/infrai_realtime.py` contains typed request models and the Infrai transport. `src/legal_poll_service.py` is the application-shaped entry point. `tests/test_legal_poll_service.py` exercises the deadline decision without network access.

## License

MIT

## Before this ships: Legal Session Live Poll Python

The code stays simple on purpose — here's what to set up before going live: The details below apply to Legal Session Live Poll Python.

**Account & key**

**Legal Session Live Poll Python:** Create a key at the [Infrai console](https://infrai.cc) — one wallet for AI, email, storage and more, each a plain REST call. Managing credit and limits: https://docs.infrai.cc.

**Legal Session Live Poll Python: Realtime**
- **Legal Session Live Poll Python:** Mint **short-lived client tokens server-side** (`POST /v1/realtime/token/issue`); never ship your project key to the browser.
