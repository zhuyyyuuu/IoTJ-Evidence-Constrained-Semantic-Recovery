#!/usr/bin/env node
// Representative dynamic test for F8: a denied SUBSCRIBE does not disconnect
// the connection when NanoMQ deny_action=disconnect is configured.
// Precondition: allow public/#, deny secret/#, deny_action=disconnect.

const mqtt = require('mqtt');

const BROKER = process.env.MQTT_URL || 'mqtt://localhost:1883';
const ALLOWED_TOPIC = process.env.ALLOWED_TOPIC || 'public/test';
const DENIED_TOPIC = process.env.DENIED_TOPIC || 'secret/test';

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

async function main() {
  console.log('F8 representative test: denied SUBSCRIBE versus disconnect');
  console.log('Broker:', BROKER);

  const client = mqtt.connect(BROKER, {
    clientId: `f8-subscribe-${Date.now()}`,
    clean: true,
    reconnectPeriod: 0,
    protocolVersion: 5,
  });
  await new Promise((resolve, reject) => {
    client.once('connect', resolve);
    client.once('error', reject);
  });

  let closed = false;
  client.once('close', () => { closed = true; });

  await new Promise((resolve) => client.subscribe(ALLOWED_TOPIC, { qos: 1 }, resolve));
  await new Promise((resolve) => {
    client.subscribe(DENIED_TOPIC, { qos: 1 }, (err, granted) => {
      console.log('Denied-topic SUBACK:', err ? err.message : JSON.stringify(granted));
      resolve();
    });
  });
  await sleep(1000);

  console.log('Connection closed after denied SUBSCRIBE:', closed);
  const confirmed = !closed;
  console.log(confirmed ? 'CONFIRMED: the connection remained open after the denied SUBSCRIBE.' : 'NOT_REPRODUCED.');
  process.exitCode = confirmed ? 0 : 1;
  client.end(true);
}

main().catch((err) => {
  console.error(err.message);
  process.exitCode = 1;
});
