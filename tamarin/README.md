# Tamarin theories for F1–F11

These `.spthy` files are representative implementation-derived Tamarin theories for the 11 implementation-level findings. Each file contains both safety lemmas and `exists-trace` reachability witnesses, so a falsified safety lemma has a non-vacuous witness. The files are organized by protocol:

- `mqtt/`: MQTT theories
- `coap/`: CoAP proxy theories
- `dds/`: DDS security theories

## Finding-to-model map

| Finding | Target(s) | Theory | Falsified safety lemma | Reachability witness(es) |
|---|---|---|---|---|
| F1 | Fast-DDS | `dds/F01_FastDDS_PreAuthAllocation.spthy` | `failed_auth_removes_entry` | `exists_residual_entry`, `exists_authenticated_entry` |
| F2 | comqtt, VerneMQ | `mqtt/F02_Comqtt_Will_ACL.spthy`, `mqtt/F02_VerneMQ_Will_ACL.spthy` | `will_publish_authorized` | `exists_will_trace`, `exists_will_reg_authorized` |
| F3 | libcoap, aiocoap | `coap/F03_Libcoap_Proxy.spthy`, `coap/F03_Aiocoap_Proxy.spthy` | `proxy_requires_auth` | `proxy_auth_exists`, `proxy_exists`, `ssrf_exists`, `authorized_forward_exists` |
| F4 | Aedes | `mqtt/F04_Aedes_ClientID.spthy` | `id_knowledge_not_session_control`, `auto_id_not_predictable` | `exists_connect_and_publish`, `exists_will_lifecycle`, `exists_clean_will_cancel` |
| F5 | gmqtt, emqx | `mqtt/F05_Gmqtt_SessionExpiry.spthy`, `mqtt/F05_Emqx_SessionExpiry.spthy` | `expiry_bounded` | `exists_over_limit_session_present`, `exists_connect_clamped` |
| F6 | moquette | `mqtt/F06_Moquette_SecondConnect.spthy` | `second_connect_no_will` | `exists_attack`, `exists_normal_will_delivery` |
| F7 | MQTTnet | `mqtt/F07_MQTTnet_RPC.spthy` | `response_from_server` | `exists_attack`, `exists_normal_trace` |
| F8 | NanoMQ | `mqtt/F08_NanoMQ_SubscribeDeny.spthy` | `denied_subscribe_disconnects` | `exists_denied_subscribe`, `exists_normal_subscribe` |
| F9 | FlashMQ | `mqtt/F09_FlashMQ_QoS2PID.spthy` | `denied_qos2_releases_pid` | `exists_denied_qos2`, `exists_pid_reuse` |
| F10 | comqtt | `mqtt/F10_Comqtt_TopicAlias.spthy` | `alias_register_needs_acl` (also `alias_register_authorized`) | `exists_alias_trace` |
| F11 | CycloneDDS | `dds/F11_CycloneDDS_GUIDLocator.spthy` | `locator_update_effective` | `exists_update_ignored`, `exists_secure_update`, `exists_normal_resolution` |

`F02_Comqtt_Will_ACL.spthy` and `F10_Comqtt_TopicAlias.spthy` contain the same validated Comqtt theory. The theory checks both the Will-publish authorization lemma and the topic-alias registration lemmas, so the two F entries share one implementation-level model.

## Reproduce

Tamarin Prover 1.10.0 was used in the paper. Run one theory:

```bash
tamarin-prover --prove tamarin/mqtt/F04_Aedes_ClientID.spthy
```

Run every theory in this directory:

```bash
bash tamarin/check_all.sh
```

The `--prove` output reports each safety lemma as `falsified` (a counterexample trace exists) or `verified`, and each `exists-trace` lemma as `verified` when a witness exists. All files use the standard Dolev–Yao network model and explicit deployment assumptions stated in the theory comments.

## Scope note

These are representative theories for the 11 findings, not an exhaustive archive of every model used during analysis. F2 targets six brokers and F3/F5 target two implementations each; the public set includes representative variants for those findings. The E1 extraction pipeline does not generate `.spthy` files automatically; the theories are constructed from the recovered IR rule contracts.
