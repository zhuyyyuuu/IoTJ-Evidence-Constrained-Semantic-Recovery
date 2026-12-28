# Representative dynamic validation tests

These Node.js scripts are cleaned, representative runtime tests for four implementation-level findings. They are not the full 11-finding campaign: the CoAP and DDS implementations require larger target stacks and are not bundled as runnable tests here.

## Requirements

- Node.js 18 or newer
- `npm install` in this directory
- A target broker for the non-self-contained tests; set `MQTT_URL` if it is not `mqtt://localhost:1883`
- The target revision and security configuration stated for each test

No API keys, personal credentials, private addresses, or raw execution logs are included.

## Tests

| Finding | Target | Script | Preconditions | Runtime oracle `O_lambda` |
|---|---|---|---|---|
| F2 | comqtt | `F02_will_acl_bypass.cjs` | Anonymous mode with an active topic ACL that allows subscription to `admin/secret` but denies ordinary publish. | An independent subscriber receives the Will payload on the restricted topic after an abnormal disconnect. |
| F4 | Aedes | `F04_clientid_session_takeover.cjs` | Local Aedes broker started by the script; `clean=false` session. | The victim connection closes when the ClientID is reused, and the new connection inherits the subscription. |
| F7 | MQTTnet RPC | `F07_rpc_response_injection.cjs` | A caller accepts an RPC response by response topic; an RPC peer is active. | The caller resolves with the adversary payload before the legitimate server reply. |
| F8 | NanoMQ | `F08_denied_subscribe.cjs` | `deny_action=disconnect`, with `allow public/#` and `deny secret/#`. | The connection remains open after the denied SUBSCRIBE. |

## Run

```bash
cd validation_tests
npm install
MQTT_URL=mqtt://localhost:1883 node F02_will_acl_bypass.cjs
node F04_clientid_session_takeover.cjs
MQTT_URL=mqtt://localhost:1883 node F07_rpc_response_injection.cjs
MQTT_URL=mqtt://localhost:1883 node F08_denied_subscribe.cjs
```

Each script prints `CONFIRMED` when the expected runtime observation is observed and `NOT_REPRODUCED` otherwise. The exit status is 0 for a confirmed observation and 1 otherwise.

## Configuration notes

- **F2:** enable the ACL rule and run the broker in anonymous mode. A representative ACL has allow rules for `public/#`, deny rule for `admin/#`, and a subscribed observer on `admin/secret`.
- **F4:** no external broker is needed. The script starts an embedded Aedes instance on `PORT` (default 1884).
- **F7:** the script models the response-topic RPC wire interaction. Run it against the MQTTnet version under test with the caller's RPC response handler active.
- **F8:** enable `deny_action=disconnect`. The script tests that the denied SUBSCRIBE does not close the connection.

The table records the security property each runtime test is intended to distinguish; a failure to reproduce a candidate is a result to investigate and is not converted into a finding.
