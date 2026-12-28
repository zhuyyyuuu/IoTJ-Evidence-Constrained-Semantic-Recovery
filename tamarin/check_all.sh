#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
for theory in \
  tamarin/dds/F01_FastDDS_PreAuthAllocation.spthy \
  tamarin/mqtt/F02_Comqtt_Will_ACL.spthy \
  tamarin/mqtt/F02_VerneMQ_Will_ACL.spthy \
  tamarin/coap/F03_Aiocoap_Proxy.spthy \
  tamarin/coap/F03_Libcoap_Proxy.spthy \
  tamarin/mqtt/F04_Aedes_ClientID.spthy \
  tamarin/mqtt/F05_Gmqtt_SessionExpiry.spthy \
  tamarin/mqtt/F05_Emqx_SessionExpiry.spthy \
  tamarin/mqtt/F06_Moquette_SecondConnect.spthy \
  tamarin/mqtt/F07_MQTTnet_RPC.spthy \
  tamarin/mqtt/F08_NanoMQ_SubscribeDeny.spthy \
  tamarin/mqtt/F09_FlashMQ_QoS2PID.spthy \
  tamarin/mqtt/F10_Comqtt_TopicAlias.spthy \
  tamarin/dds/F11_CycloneDDS_GUIDLocator.spthy
do
  echo "== ${theory}"
  tamarin-prover --prove "${theory}"
done
